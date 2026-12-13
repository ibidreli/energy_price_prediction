"""WindowMeanModel: one fitted object whose forecast is exactly the mean of the window models (issue #65)."""

from functools import partial

import numpy as np
import pandas as pd
import pytest

from energy_price.evaluation.backtest import QUANTILE_COLUMNS, run_model, training_rows, window_mean
from energy_price.evaluation.design import WINDOW_DAYS
from energy_price.models.shared.boosting import GradientBoostingQuantileModel
from energy_price.models.shared.window_mean import WindowMeanModel
from test_evaluation_backtest import MeanModel, synthetic_table

WINDOWS = ("expanding", "rolling_56d", "rolling_90d")
GBM = partial(GradientBoostingQuantileModel, feature_set="B2", max_iter=5)


@pytest.fixture(scope="module")
def table():
    return synthetic_table(first="2026-01-01", days=130)


def test_predict_is_exactly_the_mean_of_the_window_models(table):
    fit_day = pd.Timestamp("2026-04-20")
    target = table[table["delivery_day"] == fit_day]

    model = WindowMeanModel(GBM, WINDOWS).fit(training_rows(table, fit_day, None))

    separate = [GBM().fit(training_rows(table, fit_day, WINDOW_DAYS[w])).predict(target)[QUANTILE_COLUMNS]
                for w in WINDOWS]
    expected = np.stack([f.to_numpy() for f in separate]).mean(axis=0)
    np.testing.assert_array_equal(model.predict(target).to_numpy(), expected)
    assert model.fit_day_ == fit_day
    assert {w: m.n_train_ for w, m in model.models_.items()} == {
        w: len(training_rows(table, fit_day, WINDOW_DAYS[w])) for w in WINDOWS}


def test_backtest_of_the_model_equals_the_window_mean_of_select(table):
    days = list(pd.date_range("2026-04-27", "2026-05-03"))

    own, _, _ = run_model(table, days, partial(WindowMeanModel, GBM, WINDOWS), "mean", None, jobs=1)
    per_window = [run_model(table, days, GBM, w, WINDOW_DAYS[w], jobs=1)[0] for w in WINDOWS]
    select = window_mean(per_window, "mean")

    keys = ["delivery_day", "timestamp_utc"]
    pd.testing.assert_frame_equal(own.set_index(keys)[QUANTILE_COLUMNS],
                                  select.set_index(keys).loc[own.set_index(keys).index, QUANTILE_COLUMNS],
                                  check_exact=True)


def test_a_missing_forecast_of_one_window_makes_the_row_missing(table):
    class MissingWhenLong(MeanModel):
        def fit(self, frame):
            self.long_ = frame["delivery_day"].nunique() > 60
            return super().fit(frame)

        def predict(self, frame):
            out = super().predict(frame)
            if self.long_:
                out.iloc[0] = np.nan
            return out

    fit_day = pd.Timestamp("2026-04-20")
    target = table[table["delivery_day"] == fit_day]
    forecast = WindowMeanModel(MissingWhenLong, ("expanding", "rolling_56d")).fit(
        training_rows(table, fit_day, None)).predict(target)

    assert forecast.iloc[0].isna().all()
    assert forecast.iloc[1:].notna().all().all()


def test_invalid_windows_and_predict_before_fit_are_rejected():
    with pytest.raises(ValueError):
        WindowMeanModel(MeanModel, ())
    with pytest.raises(ValueError):
        WindowMeanModel(MeanModel, ("rolling_7d",))
    with pytest.raises(RuntimeError):
        WindowMeanModel(MeanModel, WINDOWS).predict(synthetic_table(days=1))
