"""Upper bound of the issue #37 data (issue #64): what would all of it add if it were known at D-1, 11:00?

NOT a model candidate. The load, solar and wind forecasts for D are not confirmed at the issue time
(docs/archive/data_eda_detail.md, section 7), so this run assumes their availability by allowing every series of the
history, for this process only. ``entsoe.HISTORY_RULES`` in the repository stays unchanged. The history
also holds today's version of each value, not the one of D-1, 11:00.

Three runs of gbm_quantile with its CHOSEN settings, unchanged, so nothing is selected here: B2, B2_DA
(prices of D-1, known) and B2_ENTSOE (everything). Validation days only, the table comes from
``development_table`` and cannot reach the test period.

Usage: ``python -m energy_price.exploration.entsoe_upper_bound``
"""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from energy_price.data import entsoe
from energy_price.evaluation.backtest import evaluate, run_reference
from energy_price.evaluation.design import validation_days
from energy_price.evaluation.experiment import block_scores, development_table, load, run_chosen
from energy_price.evaluation.scores import block_bootstrap
from energy_price.features.dataset import ENTSOE_PROVIDER
from energy_price.paths import REPORTS_DIR

SETS = ("B2", "B2_DA", "B2_ENTSOE")


def allow_all_history() -> None:
    """Assume that every series was known in time, in this process only."""
    rules = entsoe.HISTORY_RULES[ENTSOE_PROVIDER]
    rules.update(dict.fromkeys(rules, True))


def differences(daily: pd.DataFrame, pairs: list[tuple[str, str]]) -> pd.DataFrame:
    """Mean daily pinball difference of each pair (first minus second) with the 95 % block bootstrap interval."""
    rows = []
    for model, base in pairs:
        diff = daily[model] - daily[base]
        low, high = block_bootstrap(diff.to_numpy())
        rows.append({"model": model, "minus": base, "difference": diff.mean(), "low": low, "high": high,
                     "share_days_better": (diff < 0).mean(), "n_days": len(diff)})
    return pd.DataFrame(rows)


def run(days: list[pd.Timestamp], jobs: int, out: Path) -> None:
    allow_all_history()
    table = development_table()
    gbm = load("gbm_quantile")
    frames = [run_reference(table, days)]
    for feature_set in SETS:
        print(f"upper bound: {feature_set}", flush=True)
        settings = {**gbm.CHOSEN["gbm_quantile"], "feature_set": feature_set}
        frames.append(run_chosen(gbm, table, days, feature_set, settings, jobs)[0])
    forecasts = pd.concat(frames, ignore_index=True)
    scores, daily = evaluate(forecasts)
    diff = differences(daily, [("B2_DA", "B2"), ("B2_ENTSOE", "B2"), ("B2_ENTSOE", "B2_DA")])
    out.mkdir(parents=True, exist_ok=True)
    block_scores(forecasts, list(SETS)).to_csv(out / "scores.csv", index=False)
    daily.to_csv(out / "daily_pinball.csv")
    diff.to_csv(out / "differences.csv", index=False)
    print(scores.round(4).to_string())
    print(diff.round(4).to_string(index=False))


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--jobs", type=int, default=-1)
    parser.add_argument("--days", nargs=2, metavar=("START", "END"), help="only these validation days, for a smoke run")
    parser.add_argument("--out", type=Path, default=REPORTS_DIR / "entsoe_upper_bound")
    args = parser.parse_args(argv)
    days = validation_days()
    if args.days:
        start, end = map(pd.Timestamp, args.days)
        days = [day for day in days if start <= day <= end]
    run(days, args.jobs, args.out)


if __name__ == "__main__":
    main()
