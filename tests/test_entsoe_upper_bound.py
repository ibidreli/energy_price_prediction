"""The upper bound run assumes availability only for itself and never reaches a model or the test period."""

import copy

import pandas as pd

from energy_price.data import entsoe
from energy_price.evaluation.experiment import load, model_names
from energy_price.exploration import entsoe_upper_bound as upper_bound
from energy_price.features.design import FEATURE_SETS


def test_the_repository_rules_still_keep_the_unconfirmed_forecasts_out(monkeypatch):
    for series in ("load_day_ahead", "solar_day_ahead", "wind_day_ahead"):
        assert entsoe.HISTORY_RULES["energy_charts"][series] is False

    rules = copy.deepcopy(entsoe.HISTORY_RULES)
    monkeypatch.setattr(entsoe, "HISTORY_RULES", rules)
    upper_bound.allow_all_history()

    assert all(rules["energy_charts"].values())
    assert not rules["entsoe_api"]["load_day_ahead"]


def test_no_model_uses_the_unconfirmed_forecasts():
    unconfirmed = {"load_forecast", "residual_load"}
    for name in model_names():
        module = load(name)
        for settings in [*module.GRID, *module.CHOSEN.values()]:
            if "feature_set" in settings:
                assert not unconfirmed & set(FEATURE_SETS[settings["feature_set"]]), (name, settings)


def test_differences_are_model_minus_base():
    daily = pd.DataFrame({"a": [1.0] * 10, "b": [3.0] * 10})

    row = upper_bound.differences(daily, [("a", "b")]).iloc[0]

    assert (row["difference"], row["low"], row["high"], row["share_days_better"]) == (-2.0, -2.0, -2.0, 1.0)
