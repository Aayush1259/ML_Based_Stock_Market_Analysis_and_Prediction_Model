import numpy as np
import pandas as pd
import pytest


def synthetic_prices(n: int = 1200, seed: int = 0) -> pd.DataFrame:
    """A random-walk price series with realistic open/high/low around the close."""
    rng = np.random.default_rng(seed)
    close = 100 * np.exp(np.cumsum(rng.normal(0.0003, 0.015, n)))
    open_ = close * np.exp(rng.normal(0, 0.005, n))
    high = np.maximum(open_, close) * np.exp(np.abs(rng.normal(0, 0.006, n)))
    low = np.minimum(open_, close) * np.exp(-np.abs(rng.normal(0, 0.006, n)))
    idx = pd.bdate_range("2015-01-01", periods=n, name="Date")
    return pd.DataFrame({"Open": open_, "High": high, "Low": low, "Close": close}, index=idx)


@pytest.fixture
def prices() -> pd.DataFrame:
    return synthetic_prices()
