"""The forecast shown on the Predict page: the linear model, plus how wrong it usually is."""

from __future__ import annotations

import numpy as np
import pandas as pd

from leakagelab.evaluate import walk_forward_forecasts
from leakagelab.features import FEATURES, feature_frame, log_returns, make_features
from leakagelab.models import LinearLagged

RECENT_YEAR = 250
# How strongly the range follows the market's recent moves: 0 ignores them, 1 follows them fully.
# Chosen on 2018 to 2021 and checked on 2022 to 2025 by scripts/check_range.py.
RANGE_POWER = 0.75


def recent_moves(close: pd.Series) -> pd.Series:
    """Typical size of a daily move, known at each day's close. Recent days count most."""
    return np.sqrt((log_returns(close) ** 2).ewm(alpha=0.06).mean())


def usual_miss(miss: pd.Series, moves: pd.Series, power: float = RANGE_POWER) -> pd.Series:
    """The size that 8 of 10 misses stay under, for each day, from earlier misses only."""
    scale = moves.reindex(miss.index) ** power
    return (miss / scale).rolling(RECENT_YEAR).quantile(0.8).shift(1) * scale


def next_day_forecast(prices: pd.DataFrame, history: int = 60) -> dict:
    """Forecast the session after the last row of ``prices``. Returns are simple percentages."""
    train = make_features(prices)
    latest = feature_frame(prices)[FEATURES].iloc[[-1]]
    model = LinearLagged().fit(train[FEATURES].to_numpy(), train["target"].to_numpy())
    forecast = float(model.predict(latest.to_numpy())[0])

    past = walk_forward_forecasts(prices, models=[LinearLagged()])[0]
    actual, predicted = past.actual[-RECENT_YEAR:], past.predicted[-RECENT_YEAR:]
    miss = pd.Series(np.abs(past.actual - past.predicted), index=past.dates)
    moves = recent_moves(prices["Close"])
    scaled = (miss / moves.reindex(miss.index) ** RANGE_POWER)[-RECENT_YEAR:]
    next_miss = scaled.quantile(0.8) * moves.iloc[-1] ** RANGE_POWER
    ranges = usual_miss(miss, moves).dropna()[-RECENT_YEAR:]

    def pct(x):
        return np.round(np.expm1(x) * 100, 3)

    return {
        "as_of": prices.index[-1].strftime("%Y-%m-%d"),
        "forecast_pct": float(pct(forecast)),
        # 8 of 10 misses should be smaller than this. It is wider when the market is rough.
        "usual_miss_pct": float(pct(next_miss)),
        # How often that was true, using only what was known on each day.
        "range_held_pct": round(float(np.mean(miss[ranges.index] <= ranges) * 100), 1),
        "direction_right_pct": round(float(np.mean(np.sign(actual) == np.sign(predicted)) * 100), 1),
        "days_checked": len(actual),
        "dates": [d.strftime("%Y-%m-%d") for d in past.dates[-history:]],
        "predicted_pct": pct(past.predicted[-history:]).tolist(),
        "actual_pct": pct(past.actual[-history:]).tolist(),
    }
