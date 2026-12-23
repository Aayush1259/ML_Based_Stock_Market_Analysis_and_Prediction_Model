"""The forecast shown on the Predict page: the linear model, plus how wrong it usually is."""

from __future__ import annotations

import numpy as np
import pandas as pd

from leakagelab.evaluate import walk_forward_forecasts
from leakagelab.features import FEATURES, feature_frame, make_features
from leakagelab.models import LinearLagged

RECENT_YEAR = 250


def next_day_forecast(prices: pd.DataFrame, history: int = 60) -> dict:
    """Forecast the session after the last row of ``prices``. Returns are simple percentages."""
    train = make_features(prices)
    latest = feature_frame(prices)[FEATURES].iloc[[-1]]
    model = LinearLagged().fit(train[FEATURES].to_numpy(), train["target"].to_numpy())
    forecast = float(model.predict(latest.to_numpy())[0])

    past = walk_forward_forecasts(prices, models=[LinearLagged()])[0]
    actual, predicted = past.actual[-RECENT_YEAR:], past.predicted[-RECENT_YEAR:]
    miss = np.abs(actual - predicted)

    def pct(x):
        return np.round(np.expm1(x) * 100, 3)

    return {
        "as_of": prices.index[-1].strftime("%Y-%m-%d"),
        "forecast_pct": float(pct(forecast)),
        # 8 of 10 misses over the last year were smaller than this.
        "usual_miss_pct": float(pct(np.quantile(miss, 0.8))),
        "direction_right_pct": round(float(np.mean(np.sign(actual) == np.sign(predicted)) * 100), 1),
        "days_checked": len(actual),
        "dates": [d.strftime("%Y-%m-%d") for d in past.dates[-history:]],
        "predicted_pct": pct(past.predicted[-history:]).tolist(),
        "actual_pct": pct(past.actual[-history:]).tolist(),
    }
