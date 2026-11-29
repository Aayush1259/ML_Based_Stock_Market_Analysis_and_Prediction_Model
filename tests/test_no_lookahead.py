"""The leakage guard.

To predict day d, a model may only use what was known before day d started.
We overwrite day d and everything after it with nonsense and check whether the
inputs used for that prediction change. The honest features must not change;
the 2024 setup's inputs do, which is exactly the leak.
"""

import numpy as np
import pandas as pd

from leakagelab.features import FEATURES, make_features
from leakagelab.leaky import leaky_features_for


def scramble_from(prices: pd.DataFrame, day: pd.Timestamp, seed: int = 1) -> pd.DataFrame:
    out = prices.copy()
    mask = out.index >= day
    out.loc[mask, :] = np.random.default_rng(seed).uniform(1, 1000, size=(mask.sum(), out.shape[1]))
    return out


def honest_inputs_for(prices: pd.DataFrame, day: pd.Timestamp) -> pd.Series:
    """Features used to forecast ``day``: the feature row of the previous trading day."""
    prev = prices.index[prices.index.get_loc(day) - 1]
    return make_features(prices).loc[prev, FEATURES]


def test_honest_features_ignore_the_future(prices):
    for day in prices.index[[300, 600, 900]]:
        before = honest_inputs_for(prices, day)
        after = honest_inputs_for(scramble_from(prices, day), day)
        pd.testing.assert_series_equal(before, after)


def test_the_2024_setup_uses_the_day_it_predicts(prices):
    day = prices.index[600]
    before = leaky_features_for(prices, day)
    after = leaky_features_for(scramble_from(prices, day), day)
    assert not before.equals(after), "same-day open/high/low should change when that day changes"


def test_target_is_next_day_return(prices):
    frame = make_features(prices)
    day = frame.index[50]
    nxt = prices.index[prices.index.get_loc(day) + 1]
    expected = np.log(prices.loc[nxt, "Close"] / prices.loc[day, "Close"])
    assert np.isclose(frame.loc[day, "target"], expected)
