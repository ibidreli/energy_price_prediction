"""Explainability of the final model (issue #65): groups, fold models, permutation pool, no test period."""

import json
from functools import partial

import numpy as np
import pandas as pd
import pytest

from energy_price.evaluation import experiment, explain
from energy_price.evaluation.backtest import training_rows
from energy_price.evaluation.diagnostics import backtest_importance
from energy_price.features.design import FEATURE_SETS
from energy_price.models.shared import calibration
from energy_price.models.shared.boosting import GradientBoostingQuantileModel
from energy_price.models.shared.calibration import CalibratedQuantileModel
from energy_price.models.shared.importance import grouped_permutation_importance
from energy_price.models.shared.window_mean import WindowMeanModel
from test_evaluation_backtest import MeanModel, synthetic_inputs, synthetic_table

TEST_START = pd.Timestamp("2026-09-01")


# --- Groups ---------------------------------------------------------------------------------------


def test_b2_groups_split_the_position_from_the_hour():
    assert explain.source_groups("B2") == {"hour": ["hour"], "position": ["position"],
                                           "day_type": ["weekend", "holiday_pv_share"],
                                           "radiation": ["radiation", "radiation_change"]}


@pytest.mark.parametrize("feature_set", list(FEATURE_SETS))
def test_every_feature_set_has_one_group_per_block_and_no_target(feature_set):
    groups = explain.source_groups(feature_set)

    assert len(groups) == len(FEATURE_SETS[feature_set])
    assert all(columns and "aep_ct_kwh" not in columns for columns in groups.values())


def test_unknown_feature_set_is_rejected():
    with pytest.raises(ValueError, match="unknown feature set"):
        explain.source_groups("B9")


def test_the_final_model_resolves_to_the_calibrated_fold_model():
    spec = explain.resolve(explain.FINAL)

    assert spec.feature_set == "B2" and spec.refit_every == 1
    assert spec.make_model.func is explain.FoldModel
    assert spec.make_model.args[0].windows == ("expanding", "rolling_56d", "rolling_90d")


# --- Fold model and router ------------------------------------------------------------------------


@pytest.mark.parametrize("grouping", ["global", "6h", "hour"])
def test_fold_model_forecasts_exactly_like_the_calibrated_final_model(monkeypatch, grouping):
    table = synthetic_table(first="2026-01-01", days=110)
    base = calibration.Base(model=partial(GradientBoostingQuantileModel, feature_set="B2", max_iter=5),
                            settings={}, window="window_mean", windows=("expanding", "rolling_56d"), refit_every=1)
    monkeypatch.setattr(calibration, "_base", lambda name: base)
    monkeypatch.setattr(calibration, "_cached_forecast", calibration._fit_predict)  # no disk cache in tests
    settings = {"base": "stub:stub", "calibration_days": 28, "grouping": grouping}
    fit_day = pd.Timestamp("2026-04-15")
    train, target = training_rows(table, fit_day, None), table[table["delivery_day"] == fit_day]

    fold = explain.FoldModel(base, settings).fit(train)
    final = CalibratedQuantileModel(**settings).fit(train)

    pd.testing.assert_frame_equal(fold.predict(target), final.predict(target), check_exact=True)
    assert not hasattr(fold.calibration_, "train_")  # the rows of the fold are not kept


class ConstantModel:
    def __init__(self, value):
        self.value = value

    def predict(self, table):
        return pd.DataFrame({"q10": self.value - 1.0, "q50": self.value, "q90": self.value + 1.0}, index=table.index)


def test_router_forecasts_every_day_with_the_model_of_its_fold():
    table = synthetic_table(first="2026-04-01", days=4)
    days = list(pd.date_range("2026-04-01", periods=4))
    router = explain.FoldRouter({days[0]: ConstantModel(1.0), days[2]: ConstantModel(3.0)},
                                {days[0]: days[0], days[1]: days[0], days[2]: days[2], days[3]: days[2]})

    forecast = router.predict(table.sample(frac=1, random_state=0))

    expected = table["delivery_day"].map({days[0]: 1.0, days[1]: 1.0, days[2]: 3.0, days[3]: 3.0})
    pd.testing.assert_series_equal(forecast["q50"].sort_index(), expected.rename("q50"), check_index_type=False)
    with pytest.raises(ValueError, match="outside"):
        router.predict(synthetic_table(first="2026-04-05", days=1))


class WeekendModel(MeanModel):
    """P50 jumps on weekends: relies only on a day-level input."""

    def fit(self, table):
        self.n_train_ = len(table)
        return self

    def predict(self, table):
        q50 = 10.0 * table["weekend"].to_numpy(dtype=float)
        return pd.DataFrame({"q10": q50 - 1, "q50": q50, "q90": q50 + 1}, index=table.index)


def test_pooled_permutation_moves_day_level_inputs_that_a_daily_fold_never_moves():
    table = synthetic_table(first="2026-04-01", days=21)
    table["aep_ct_kwh"] = 10.0 * table["weekend"]
    days = list(pd.date_range("2026-04-08", "2026-04-21"))
    groups = {"day_type": ["weekend"]}

    per_fold = backtest_importance(table, days, WeekendModel, groups, n_repeats=2, jobs=1, refit_every=1)
    router = explain.fit_folds(table, days, WeekendModel, refit_every=1, jobs=1)
    pooled = grouped_permutation_importance(router, table[table["delivery_day"].isin(days)], groups, n_repeats=2)

    assert (per_fold["importance"] == 0).all()
    assert (pooled["importance"] > 1).all()


# --- The test period is never read ----------------------------------------------------------------


class RadiationRecorder(MeanModel):
    """Records the delivery days of every fit and predict; P50 follows the radiation."""

    seen: list[tuple[str, pd.Timestamp]] = []

    def fit(self, table):
        RadiationRecorder.seen.append(("fit", table["delivery_day"].max()))
        return super().fit(table)

    def predict(self, table):
        RadiationRecorder.seen.append(("predict", table["delivery_day"].max()))
        q50 = self.q_[1] + table["radiation"].to_numpy(dtype=float) / 100
        return pd.DataFrame({"q10": q50 - 1, "q50": q50, "q90": q50 + 1}, index=table.index)


def test_explain_never_reads_a_row_from_the_test_period(tmp_path, monkeypatch):
    RadiationRecorder.seen = []
    monkeypatch.setattr(experiment, "load_inputs", lambda: synthetic_inputs("2026-10-31", lambda s: float(s.day)))
    spec = explain.Explained("stub:stub", partial(WindowMeanModel, RadiationRecorder, ("expanding", "rolling_56d")),
                             "B2", 1, {"window": "window_mean"})
    monkeypatch.setattr(explain, "resolve", lambda name: spec)
    monkeypatch.setattr(explain, "run_info", lambda extra: extra)
    tables = []  # every table handed to the fold fits, i.e. everything the run reads
    fit_folds = explain.fit_folds
    monkeypatch.setattr(explain, "fit_folds", lambda table, *args, **kwargs: tables.append(table)
                        or fit_folds(table, *args, **kwargs))

    summary = explain.explain("stub:stub", jobs=1, out_dir=tmp_path, fig_dir=tmp_path / "figures",
                              days=("2026-08-25", "2026-08-31"), n_repeats=2)

    raw = experiment.load_inputs()
    assert raw.prices["timestamp_local"].max().tz_localize(None) >= pd.Timestamp("2026-10-31")  # a leak was possible
    assert len(tables) == 1 and tables[0]["delivery_day"].max() == pd.Timestamp("2026-08-31")
    assert RadiationRecorder.seen and max(day for _, day in RadiationRecorder.seen) < TEST_START
    assert max(day for step, day in RadiationRecorder.seen if step == "fit") <= pd.Timestamp("2026-08-29")
    assert set(summary["group"]) == {"hour", "position", "day_type", "radiation"}
    assert {f"importance_{q}_mean" for q in ("q10", "q50", "q90")} <= set(summary.columns)
    pdp = pd.read_csv(tmp_path / "explain_radiation_pdp.csv")
    assert len(pdp) == explain.PDP_POINTS and np.all(np.diff(pdp["q50"]) > 0)
    info = json.loads((tmp_path / "explain_run_info.json").read_text())
    assert info["period"] == ["2026-08-25", "2026-08-31"] and info["n_folds"] == 7
    assert all((tmp_path / "figures" / name).stat().st_size > 0
               for name in ("explain_importance.png", "explain_radiation_pdp.png"))
