"""Boosting with the day-ahead prices of D-1 (#64): same candidates as gbm_quantile, only the prices added."""

from energy_price.evaluation.experiment import load
from energy_price.features.dataset import ENTSOE_COLUMNS
from energy_price.features.design import FEATURE_SETS, design_matrix
from test_evaluation_backtest import synthetic_table


def without_features(settings):
    return {key: value for key, value in settings.items() if key != "feature_set"}


def test_the_grid_differs_from_gbm_quantile_only_in_the_feature_set():
    gbm, day_ahead = load("gbm_quantile"), load("gbm_day_ahead")

    assert [without_features(s) for s in day_ahead.GRID] == [without_features(s) for s in gbm.GRID]
    assert {s["feature_set"] for s in day_ahead.GRID} == {"B2_DA"}
    assert all(s["feature_set"] == "B2_DA" for s in day_ahead.CHOSEN.values())


def test_b2_da_adds_only_the_day_ahead_prices_to_b2():
    table = synthetic_table(days=2).assign(**{column: 1.0 for column in ENTSOE_COLUMNS})

    b2, b2_da = design_matrix(table, "B2"), design_matrix(table, "B2_DA")

    assert FEATURE_SETS["B2_DA"] == [*FEATURE_SETS["B2"], "day_ahead_prices"]
    added = [column for column in b2_da.columns if column not in b2.columns]
    assert len(added) == 6 and all(column.startswith("da_") and column.endswith("_d1_100") for column in added)


def test_a_missing_day_ahead_price_gives_no_forecast():
    table = synthetic_table(days=12).assign(**{column: 50.0 for column in ENTSOE_COLUMNS})
    model = load("gbm_day_ahead").MODEL(feature_set="B2_DA", max_iter=10).fit(table.iloc[:800])
    rows = table.iloc[800:].copy()
    rows.iloc[0, rows.columns.get_loc("da_price_ch_d1")] = float("nan")

    forecast = model.predict(rows)

    assert forecast.iloc[0].isna().all()
    assert forecast.iloc[1:].notna().all().all()
