"""The 2024 setup, kept on purpose so the app can show why it misleads.

Version 1 predicted a day's closing price from the same day's open, high and
low, with a shuffled 80/20 split. The high and low are only known once the day
is over and they bracket the close, so the score looks excellent while nothing
is being forecast.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split

LEAKY_FEATURES = ["Open", "High", "Low"]


@dataclass
class LeakyResult:
    r2: float
    mae: float
    mae_pct: float
    n_test: int
    test_dates: pd.DatetimeIndex
    actual: np.ndarray
    predicted: np.ndarray


def leaky_features_for(prices: pd.DataFrame, day: pd.Timestamp) -> pd.Series:
    """Inputs the 2024 model used to "predict" the close of ``day``."""
    return prices.loc[day, LEAKY_FEATURES]


def run_leaky(prices: pd.DataFrame, seed: int = 42) -> LeakyResult:
    X = prices[LEAKY_FEATURES].to_numpy()
    y = prices["Close"].to_numpy()
    idx = np.arange(len(prices))
    tr, te = train_test_split(idx, test_size=0.2, random_state=seed)  # shuffled, as in v1
    model = LinearRegression().fit(X[tr], y[tr])
    pred = model.predict(X[te])
    order = np.argsort(te)
    te, pred = te[order], pred[order]
    actual = y[te]
    return LeakyResult(
        r2=float(r2_score(actual, pred)),
        mae=float(mean_absolute_error(actual, pred)),
        mae_pct=float(np.mean(np.abs(pred - actual) / actual) * 100),
        n_test=len(te),
        test_dates=prices.index[te],
        actual=actual,
        predicted=pred,
    )


def price_level_naive(prices: pd.DataFrame) -> tuple[float, float]:
    """R² and mean absolute % error of "today's close = yesterday's close" on price levels.

    Even this zero-skill rule scores an R² near 1 on prices, which is why a high R²
    on price levels says almost nothing about forecasting skill.
    """
    close = prices["Close"]
    prev = close.shift(1)
    mask = prev.notna()
    a, p = close[mask].to_numpy(), prev[mask].to_numpy()
    return float(r2_score(a, p)), float(np.mean(np.abs(p - a) / a) * 100)
