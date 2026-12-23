"""Features for an honest next-day forecast.

Row t holds what is known at the close of day t (returns up to and including
day t) and the target is the return from close t to close t+1. Nothing in the
features of row t depends on day t+1 or later.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

LAGS = (1, 2, 3, 5, 10)


def log_returns(close: pd.Series) -> pd.Series:
    return np.log(close).diff()


def feature_frame(prices: pd.DataFrame) -> pd.DataFrame:
    """Features and target for every day. The last day has features but no target yet."""
    r = log_returns(prices["Close"])
    out = pd.DataFrame(index=prices.index)
    for lag in LAGS:
        out[f"ret_lag{lag}"] = r.shift(lag - 1)  # lag1 = today's return, known at today's close
    out["vol_20"] = r.rolling(20).std()
    out["mom_20"] = r.rolling(20).sum()
    out["target"] = r.shift(-1)
    return out


def make_features(prices: pd.DataFrame) -> pd.DataFrame:
    """Return a frame of features plus ``target`` (next-day log return), complete rows only."""
    return feature_frame(prices).dropna()


FEATURES = [f"ret_lag{lag}" for lag in LAGS] + ["vol_20", "mom_20"]
