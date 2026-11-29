"""Forecasters of next-day log return. Every model has fit(X, y) and predict(X)."""

from __future__ import annotations

import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


class NoChange:
    """Predicts a return of zero: tomorrow's price equals today's."""

    name = "No change (tomorrow = today)"

    def fit(self, X, y):
        return self

    def predict(self, X):
        return np.zeros(len(X))


class HistoricalMean:
    """Predicts the average daily return seen in training."""

    name = "Historical mean return"

    def fit(self, X, y):
        self.mean_ = float(np.mean(y))
        return self

    def predict(self, X):
        return np.full(len(X), self.mean_)


class LinearLagged:
    """Ridge regression on lagged returns, volatility and momentum."""

    name = "Linear model on past returns"

    def __init__(self, alpha: float = 1.0):
        self.model = make_pipeline(StandardScaler(), Ridge(alpha=alpha))

    def fit(self, X, y):
        self.model.fit(X, y)
        return self

    def predict(self, X):
        return self.model.predict(X)


class BoostedLagged:
    """Gradient-boosted trees on the same features (to show complexity is not the fix)."""

    name = "Gradient boosting on past returns"

    def __init__(self, seed: int = 0):
        self.model = HistGradientBoostingRegressor(max_iter=150, learning_rate=0.05, max_depth=3, random_state=seed)

    def fit(self, X, y):
        self.model.fit(X, y)
        return self

    def predict(self, X):
        return self.model.predict(X)


def all_models():
    return [NoChange(), HistoricalMean(), LinearLagged(), BoostedLagged()]
