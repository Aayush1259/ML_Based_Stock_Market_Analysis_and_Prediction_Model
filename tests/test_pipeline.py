import numpy as np
import pandas as pd
import pytest

from leakagelab.data import DataUnavailable, tidy
from leakagelab.evaluate import score, summarise, walk_forward_forecasts
from leakagelab.leaky import price_level_naive, run_leaky
from leakagelab.splits import walk_forward


def test_walk_forward_never_trains_on_the_future():
    folds = list(walk_forward(1000, initial=300, step=50))
    assert folds, "expected at least one fold"
    for train, test in folds:
        assert train.max() < test.min()
    tested = np.concatenate([t for _, t in folds])
    assert tested.tolist() == list(range(300, 1000))


def test_walk_forward_rejects_bad_settings():
    with pytest.raises(ValueError):
        list(walk_forward(100, initial=0))


def test_forecasts_cover_the_same_days_for_every_model(prices):
    forecasts = walk_forward_forecasts(prices, initial=500, step=50)
    assert {len(f.actual) for f in forecasts} == {len(forecasts[0].actual)}
    assert forecasts[0].model.startswith("No change")
    assert np.all(forecasts[0].predicted == 0)


def test_summary_compares_against_no_change(prices):
    table = summarise(prices)
    assert table.loc[0, "rmse_vs_no_change"] == pytest.approx(1.0)
    assert (table["rmse_bp"] > 0).all()


def test_on_a_random_walk_no_model_meaningfully_beats_no_change(prices):
    # Synthetic prices are a random walk: there is nothing to predict.
    table = summarise(prices)
    assert table["rmse_vs_no_change"].min() > 0.97


def test_leaky_setup_looks_excellent_on_a_random_walk(prices):
    # The point of the demo: a near-perfect score where no forecast is possible.
    result = run_leaky(prices)
    assert result.r2 > 0.99
    r2_naive, _ = price_level_naive(prices)
    assert r2_naive > 0.98


def test_score_direction_accuracy_is_nan_for_constant_zero():
    from leakagelab.evaluate import Forecast

    f = Forecast("zero", pd.DatetimeIndex([]), np.array([0.01, -0.02]), np.array([0.0, 0.0]))
    assert np.isnan(score(f)["direction_acc"])


def test_tidy_flattens_yfinance_columns(prices):
    raw = prices.copy()
    raw.columns = pd.MultiIndex.from_product([raw.columns, ["AAPL"]])
    assert list(tidy(raw).columns) == ["Open", "High", "Low", "Close"]


def test_tidy_reports_missing_columns(prices):
    with pytest.raises(DataUnavailable):
        tidy(prices.drop(columns=["High"]))
