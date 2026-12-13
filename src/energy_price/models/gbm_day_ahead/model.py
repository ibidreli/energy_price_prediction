"""Issue #64: the quantile boosting of #17 with the day-ahead prices of D-1 from Energy-Charts (#37)."""

from energy_price.models.gbm_quantile.model import GRID as GBM_GRID
from energy_price.models.shared.boosting import GradientBoostingQuantileModel

MODEL = GradientBoostingQuantileModel
ISSUE = 64

# The same four configurations and windows as gbm_quantile, so both models had the same number of
# candidates in their selection and differ only in the block ``day_ahead_prices``.
GRID = [{**settings, "feature_set": "B2_DA"} for settings in GBM_GRID]

# Placeholder until `select` has run: the configuration chosen for gbm_quantile.
CHOSEN = {
    "gbm_day_ahead": {
        "feature_set": "B2_DA", "window": "window_mean", "learning_rate": 0.05, "max_iter": 150,
        "max_leaf_nodes": 7, "min_samples_leaf": 50, "l2_regularization": 1.0, "random_state": 0,
    },
}

RUN_INFO = {
    "availability": "day-ahead prices of D-1: auction on D-2, selected by known_at_issue_entsoe (docs/data.md, section 7)",
    "early_stopping": False,
    "random_state": 0,
    "feature_comparison": "B2 features of gbm_quantile plus the day-ahead prices of D-1",
}
