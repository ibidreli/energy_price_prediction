"""Explainability of the final model (issue #65): what its P10, P50 and P90 rely on, validation days only.

Usage (from the repository root; ``make explain`` does the same)::

    python -m energy_price.evaluation.explain [--model calibrated_bands:calibrated_gbm_quantile]
                                              [--jobs N] [--repeats 5] [--days START END]

Steps, all on the development table (raw data before the test period, ``experiment.development_table``):

1. One model per fold of the validation days, fitted on the rows known at D-2 as in the backtest. A
   ``window_mean`` setting is fitted as ``WindowMeanModel``; the calibrated final model is the window
   mean of its base plus the tail corrections of the same fold (``FoldModel``), identical to
   ``CalibratedQuantileModel.predict``.
2. Grouped permutation importance per quantile (``models.shared.importance``). The raw columns of a
   feature block are shuffled together over ALL validation days, while every row is still forecast by
   the model of its own fold (``FoldRouter``). With daily refits a fold is one day, and shuffling inside
   a day would never move day-level inputs such as weekend or holidays.
3. Partial dependence on the raw radiation forecast: every daylight row (radiation > 0) set to one value
   of a grid from the 5th to the 95th percentile, mean forecast per quantile. Night rows are left out so
   no row gets midday sun at midnight; ``radiation_change`` is kept.

Results measure model reliance, not causality. ``hour`` and ``position`` also enter the interaction
columns of other blocks (``trend_*``, radiation change x position), so their groups include those
interactions. Output: ``reports/explain/explain_*`` (not versioned) and two figures in
``docs/figures/<model folder>/``. The test period is never read.
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd
from joblib import Parallel, delayed, parallel_config

from energy_price.evaluation import experiment
from energy_price.evaluation.backtest import QUANTILE_COLUMNS, folds, run_info, training_rows
from energy_price.evaluation.design import DESIGN, WINDOW_MEAN, Design
from energy_price.evaluation.diagnostics import importance_summary
from energy_price.features.design import BLOCKS, FEATURE_SETS
from energy_price.models.shared.base import QuantileModel
from energy_price.models.shared.calibration import Base, CalibratedQuantileModel, _base
from energy_price.models.shared.importance import complete_rows, grouped_permutation_importance
from energy_price.models.shared.window_mean import WindowMeanModel
from energy_price.paths import FIGURES_DIR, REPORTS_DIR, ROOT

FINAL = "calibrated_bands:calibrated_gbm_quantile"
OUT_DIR = REPORTS_DIR / "explain"
N_REPEATS = 5
PDP_POINTS = 25
PDP_SPAN = (0.05, 0.95)

# Raw table columns behind every feature block (features.design), shuffled together as one group.
BLOCK_GROUPS: dict[str, tuple[str, list[str]]] = {
    "hour": ("hour", ["hour"]),
    "trend": ("position", ["position"]),
    "day_type": ("day_type", ["weekend", "holiday_pv_share"]),
    "radiation": ("radiation", ["radiation", "radiation_change"]),
    "price_level": ("price_level", ["price_mean_d2", "price_mean_7d", "price_q10_56d", "price_q50_56d",
                                    "price_q90_56d"]),
    "system_balance": ("system_balance", ["tsi_mean_d2", "short_share_d2", "direction_d2", "direction_d7"]),
    "cloud_cover": ("cloud_cover", ["cloud_cover"]),
    "day_ahead_prices": ("day_ahead_prices", ["da_price_ch_d1", "da_price_ch_mean_d1", "da_spread_de_lu_d1",
                                              "da_spread_fr_d1", "da_spread_it_north_d1", "da_spread_at_d1"]),
    "load_forecast": ("load", ["load_forecast_mw", "load_forecast_change_mw", "load_actual_mean_d2_mw"]),
    "residual_load": ("residual_load", ["residual_load_mw", "residual_load_change_mw"]),
}
assert set(BLOCK_GROUPS) == set(BLOCKS), "every feature block needs its raw columns in BLOCK_GROUPS"


def source_groups(feature_set: str) -> dict[str, list[str]]:
    """Importance groups of a feature set: one group of raw columns per feature block."""
    if feature_set not in FEATURE_SETS:
        raise ValueError(f"unknown feature set {feature_set!r}, expected one of {tuple(FEATURE_SETS)}")
    return dict(BLOCK_GROUPS[block] for block in FEATURE_SETS[feature_set])


class FoldModel:
    """The calibrated final model of one fold: window-mean base plus the tail corrections of that fold.

    ``fit`` fits the base windows once (``WindowMeanModel``, same fit day as ``CalibratedQuantileModel``)
    and the corrections with ``CalibratedQuantileModel.fit``. ``predict`` forecasts any (also permuted)
    rows with these fixed models, so no input of a validation day ever changes a fit.
    """

    def __init__(self, base: Base, settings: dict):
        self.base = base
        self.settings = settings

    def fit(self, table: pd.DataFrame) -> FoldModel:
        self.base_ = WindowMeanModel(partial(self.base.model, **self.base.settings), self.base.windows).fit(table)
        calibration = CalibratedQuantileModel(**self.settings).fit(table)
        for attribute in ("train_", "calibration_"):
            vars(calibration).pop(attribute, None)  # keep the corrections only, not a copy of the rows per fold
        self.calibration_ = calibration
        self.n_train_ = len(table)
        return self

    def predict(self, table: pd.DataFrame) -> pd.DataFrame:
        return self.calibration_.apply_corrections(self.base_.predict(table), table)


class FoldRouter:
    """Forecasts every delivery day with the model fitted for its fold, as in the walk-forward backtest."""

    def __init__(self, models: dict[pd.Timestamp, QuantileModel], fold_of: dict[pd.Timestamp, pd.Timestamp]):
        self.models = models
        self.fold_of = fold_of

    def predict(self, table: pd.DataFrame) -> pd.DataFrame:
        if not table.index.is_unique:
            raise ValueError("the rows need a unique index to be routed back to their place")
        fold = table["delivery_day"].map(self.fold_of)
        if fold.isna().any():
            raise ValueError("rows outside the explained validation days")
        out = pd.DataFrame(np.nan, index=table.index, columns=QUANTILE_COLUMNS)
        for fit_day, rows in table.groupby(fold, sort=False):
            out.loc[rows.index] = self.models[fit_day].predict(rows)[QUANTILE_COLUMNS].to_numpy(dtype=float)
        return out


@dataclass(frozen=True)
class Explained:
    """The CHOSEN variant to explain: how to build one fold's model, its features and refit frequency."""

    name: str
    make_model: Callable[[], QuantileModel]
    feature_set: str
    refit_every: int
    settings: dict


def resolve(name: str = FINAL) -> Explained:
    """``"<model folder>:<variant>"`` of CHOSEN as a fold model factory.

    A ``CalibratedQuantileModel`` becomes ``FoldModel`` around its frozen base; any other model becomes a
    ``WindowMeanModel`` over its window(s), so ``window_mean`` and single windows are handled alike.
    """
    folder, variant = name.split(":")
    module = experiment.load(folder)
    chosen = dict(module.CHOSEN[variant])
    settings = dict(chosen)
    window = settings.pop("window", None)
    if window is None:
        raise ValueError(f"CHOSEN {name} has no 'window'")
    if module.MODEL is CalibratedQuantileModel:
        if window != "expanding":
            raise ValueError("the calibration wrapper gets all known rows; its base keeps its own windows")
        base = _base(settings["base"])
        make_model, feature_set = partial(FoldModel, base, settings), base.settings.get("feature_set")
    else:
        windows = experiment.windows_of(module) if window == WINDOW_MEAN else (window,)
        make_model = partial(WindowMeanModel, partial(module.MODEL, **settings), windows)
        feature_set = settings.get("feature_set")
    if feature_set is None:
        raise ValueError(f"CHOSEN {name} names no feature_set, the importance groups come from it")
    return Explained(name, make_model, feature_set, experiment.refit_every_of(module), chosen)


def _fit_fold(table: pd.DataFrame, block: list[pd.Timestamp],
              make_model: Callable[[], QuantileModel]) -> tuple[pd.Timestamp, QuantileModel]:
    return block[0], make_model().fit(training_rows(table, block[0], None))


def fit_folds(table: pd.DataFrame, days: list[pd.Timestamp], make_model: Callable[[], QuantileModel],
              refit_every: int, jobs: int = -1) -> FoldRouter:
    """One model per fold of ``days``, each fitted on the rows known at its fit day (up to D-2)."""
    blocks = folds(days, refit_every)
    with parallel_config(backend="loky", inner_max_num_threads=1):
        fitted = Parallel(n_jobs=jobs)(delayed(_fit_fold)(table, block, make_model) for block in blocks)
    return FoldRouter(dict(fitted), {day: block[0] for block in blocks for day in block})


def radiation_pdp(model: QuantileModel, rows: pd.DataFrame, points: int = PDP_POINTS,
                  span: tuple[float, float] = PDP_SPAN) -> pd.DataFrame:
    """Mean P10, P50 and P90 when the raw radiation of every daylight row is set to one grid value."""
    daylight = rows[rows["radiation"] > 0]
    if daylight.empty:
        raise ValueError("no daylight rows for the partial dependence on radiation")
    grid = np.linspace(*daylight["radiation"].quantile(list(span)).to_numpy(), points)
    records = []
    for value in grid:
        forecast = model.predict(daylight.assign(radiation=value))
        if forecast.isna().any().any():
            raise ValueError(f"incomplete forecast at radiation {value:.0f} W/m²")
        records.append({"radiation": float(value), **forecast.mean().to_dict(), "n_quarter_hours": len(daylight)})
    return pd.DataFrame(records)


def importance_figure(summary: pd.DataFrame, period: str, path: Path) -> Path:
    """Increase of each quantile's pinball loss when a group is shuffled, one row of bars per group."""
    import matplotlib.pyplot as plt

    from energy_price.evaluation.figures import GRID, INK_SECONDARY, QUANTILE_SHADES, RC, style_axes

    order = summary.sort_values("importance_mean")["group"].tolist()
    data = summary.set_index("group").loc[order]
    height = 0.26
    with plt.rc_context(RC):
        fig, ax = plt.subplots(figsize=(8, 1.2 + 0.75 * len(order)))
        y = np.arange(len(order))
        for i, column in enumerate(QUANTILE_COLUMNS):
            ax.barh(y + (1 - i) * height, data[f"importance_{column}_mean"], height=height,
                    xerr=data[f"importance_{column}_std"], color=QUANTILE_SHADES[column],
                    error_kw={"ecolor": INK_SECONDARY, "elinewidth": 0.8, "capsize": 2},
                    label=column.upper().replace("Q", "P"))
        ax.set_yticks(y, [g.replace("_", " ") for g in order])
        ax.axvline(0, color=INK_SECONDARY, linewidth=0.8)
        style_axes(ax, f"Permutation importance per quantile, {period}", "")
        ax.grid(axis="y", visible=False)
        ax.grid(axis="x", color=GRID, linewidth=0.8)
        ax.set_xlabel("Increase of the pinball loss when the group is shuffled (ct/kWh, higher: model relies more)",
                      color=INK_SECONDARY, fontsize=9)
        ax.legend(frameon=False, fontsize=8, loc="lower right")
        fig.tight_layout()
        fig.savefig(path, dpi=150)
        plt.close(fig)
    return path


def pdp_figure(pdp: pd.DataFrame, observed: pd.Series, period: str, path: Path) -> Path:
    """Partial dependence of P10, P50 and P90 on the radiation; ticks mark deciles of the observed values."""
    import matplotlib.pyplot as plt

    from energy_price.evaluation.figures import INK_SECONDARY, QUANTILE_SHADES, RC, style_axes

    with plt.rc_context(RC):
        fig, ax = plt.subplots(figsize=(8, 3.6))
        for column in reversed(QUANTILE_COLUMNS):
            ax.plot(pdp["radiation"], pdp[column], color=QUANTILE_SHADES[column], linewidth=2,
                    label=column.upper().replace("Q", "P"))
        ax.plot(observed.quantile(np.arange(0.1, 1.0, 0.1)), np.zeros(9), "|", color=INK_SECONDARY,
                markersize=10, transform=ax.get_xaxis_transform(), clip_on=False)
        ax.axhline(0, color=INK_SECONDARY, linewidth=0.6)
        style_axes(ax, f"Radiation partial dependence, daylight quarter hours, {period}", "Mean forecast (ct/kWh)")
        ax.set_xlabel("PV-weighted radiation forecast (W/m²); ticks: deciles of the observed values",
                      color=INK_SECONDARY, fontsize=9)
        ax.legend(frameon=False, fontsize=8, loc="upper right")
        fig.tight_layout()
        fig.savefig(path, dpi=150)
        plt.close(fig)
    return path


def explain(name: str = FINAL, jobs: int = -1, out_dir: Path = OUT_DIR, fig_dir: Path | None = None,
            days: tuple[str, str] | None = None, n_repeats: int = N_REPEATS,
            design: Design = DESIGN) -> pd.DataFrame:
    """Importance per quantile and radiation PDP of ``name`` on the validation days; returns the summary."""
    spec = resolve(name)
    groups = source_groups(spec.feature_set)
    days = experiment.check_days(days, design)
    table = experiment.development_table(design)
    print(f"explain {spec.name}: fitting {len(folds(days, spec.refit_every))} folds", flush=True)
    router = fit_folds(table, days, spec.make_model, spec.refit_every, jobs)
    validation = table[table["delivery_day"].isin(days)]
    rows, _ = complete_rows(router, validation)
    print(f"explain: permutation importance of {len(groups)} groups x {n_repeats} repeats", flush=True)
    details = grouped_permutation_importance(router, validation, groups, n_repeats)
    summary = importance_summary(details)
    pdp = radiation_pdp(router, rows)

    out_dir.mkdir(parents=True, exist_ok=True)
    details.to_csv(out_dir / "explain_importance_repeats.csv", index=False)
    summary.to_csv(out_dir / "explain_importance.csv", index=False)
    pdp.to_csv(out_dir / "explain_radiation_pdp.csv", index=False)
    period = (str(days[0].date()), str(days[-1].date()))
    info = run_info({"step": "explain", "model": spec.name, "settings": spec.settings,
                     "feature_set": spec.feature_set, "groups": groups, "refit_every": spec.refit_every,
                     "period": list(period), "n_days": int(rows["delivery_day"].nunique()),
                     "n_quarter_hours": len(rows), "n_folds": len(router.models), "n_repeats": n_repeats,
                     "permutation_pool": "all validation days; every row forecast by the model of its own fold",
                     "pdp": {"rows": "radiation > 0", "span": list(PDP_SPAN), "points": PDP_POINTS},
                     "design": design.as_config()})
    (out_dir / "explain_run_info.json").write_text(json.dumps(info, indent=2, default=str), encoding="utf-8")
    if fig_dir is not None:
        fig_dir.mkdir(parents=True, exist_ok=True)
        label = f"{period[0]} to {period[1]}"
        for path in (importance_figure(summary, label, fig_dir / "explain_importance.png"),
                     pdp_figure(pdp, rows.loc[rows["radiation"] > 0, "radiation"], label,
                                fig_dir / "explain_radiation_pdp.png")):
            print(f"figure {path.relative_to(ROOT) if path.is_relative_to(ROOT) else path}", flush=True)
    return summary


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--model", default=FINAL, help=f"<model folder>:<CHOSEN variant>, default {FINAL}")
    parser.add_argument("--jobs", type=int, default=-1, help="parallel folds, -1 uses all cores")
    parser.add_argument("--repeats", type=int, default=N_REPEATS, help="permutations per group")
    parser.add_argument("--days", nargs=2, metavar=("START", "END"), default=None,
                        help="only these validation days, for smoke tests (figures go to --out)")
    parser.add_argument("--out", type=Path, default=OUT_DIR, help="default reports/explain/")
    args = parser.parse_args(argv)
    fig_dir = args.out / "figures" if args.days else FIGURES_DIR / args.model.split(":")[0]
    summary = explain(args.model, args.jobs, args.out, fig_dir, tuple(args.days) if args.days else None,
                      args.repeats)
    pd.set_option("display.width", 200, "display.max_columns", None)
    print(summary.round(4).to_string(index=False))
    print(f"written to {args.out}")


if __name__ == "__main__":
    main()
