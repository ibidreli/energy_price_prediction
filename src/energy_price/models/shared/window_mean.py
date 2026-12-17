"""One fitted object for a ``window_mean`` setting: the mean of the window models of one fit.

``backtest.window_mean`` averages the forecasts of separate backtest runs, so there is no single
model to permute or to probe. ``WindowMeanModel`` fits the same window models inside one ``fit`` and
averages their quantiles in ``predict``, which makes grouped permutation importance and partial
dependence possible (issue #65).

``fit`` receives the rows known at the issue time (up to D-2, all since ``first_train_day``) and
cuts each window as the backtest does, with fit day = last training day + 2. This is the same
convention as ``CalibratedQuantileModel.predict`` (``models/shared/calibration.py``), so the base
of the final model is reproduced exactly.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence

import numpy as np
import pandas as pd

from energy_price.evaluation.backtest import QUANTILE_COLUMNS, training_rows
from energy_price.evaluation.design import window_days
from energy_price.models.shared.base import QuantileModel


class WindowMeanModel:
    """Mean of P10, P50 and P90 over one model per training window, all fitted at the same fit day."""

    def __init__(self, make_model: Callable[[], QuantileModel], windows: Sequence[str]):
        windows = tuple(windows)
        if not windows:
            raise ValueError("windows must not be empty")
        for window in windows:
            window_days(window)  # rejects unknown names
        self.make_model = make_model
        self.windows = windows

    def fit(self, table: pd.DataFrame) -> WindowMeanModel:
        if table.empty:
            raise ValueError("no training rows")
        self.fit_day_ = table["delivery_day"].max() + pd.Timedelta(days=2)
        self.models_ = {window: self.make_model().fit(training_rows(table, self.fit_day_, window_days(window)))
                        for window in self.windows}
        self.n_train_ = len(table)
        return self

    def predict(self, table: pd.DataFrame) -> pd.DataFrame:
        """Per-row mean over the windows, NaN as soon as one window has no forecast (as ``backtest.window_mean``)."""
        if not hasattr(self, "models_"):
            raise RuntimeError("fit the model first")
        forecasts = [self.models_[window].predict(table)[QUANTILE_COLUMNS] for window in self.windows]
        values = np.stack([forecast.to_numpy(dtype=float) for forecast in forecasts])
        out = pd.DataFrame(values.mean(axis=0), index=table.index, columns=QUANTILE_COLUMNS)
        q = out.dropna()
        if ((q["q10"] > q["q50"]) | (q["q50"] > q["q90"])).any():
            raise AssertionError("the mean over the windows has crossing quantiles")
        return out
