"""Every formula shown on the 2024 mistake page, worked out by hand and compared with the project's code."""

import numpy as np
import pandas as pd

from leakagelab.evaluate import Forecast, beats_no_change, score, summarise, walk_forward_forecasts
from leakagelab.features import FEATURES, make_features
from leakagelab.leaky import price_level_naive, run_leaky
from leakagelab.models import LinearLagged
from leakagelab.predict import recent_moves, usual_miss
from leakagelab.splits import walk_forward


def r_squared(y, guess):
    return 1 - np.sum((y - guess) ** 2) / np.sum((y - y.mean()) ** 2)


def test_1_2_leaky_model_is_least_squares_on_open_high_low(prices):
    leak = run_leaky(prices)
    test = prices.index.isin(leak.test_dates)

    def table(rows):
        return np.column_stack([np.ones(len(rows)), rows[["Open", "High", "Low"]].to_numpy()])

    b, *_ = np.linalg.lstsq(table(prices[~test]), prices["Close"][~test].to_numpy(), rcond=None)
    guess = table(prices[test]) @ b
    assert np.allclose(guess, leak.predicted)
    assert np.isclose(r_squared(prices["Close"][test].to_numpy(), guess), leak.r2)
    assert ((prices["Low"] <= prices["Close"]) & (prices["Close"] <= prices["High"])).all()


def test_3_same_as_yesterday_score(prices):
    close = prices["Close"].to_numpy()
    assert np.isclose(r_squared(close[1:], close[:-1]), price_level_naive(prices)[0])


def test_4_5_returns_and_inputs(prices):
    close = prices["Close"].to_numpy()
    r = np.concatenate([[np.nan], np.log(close[1:] / close[:-1])])
    t = 500
    row = make_features(prices).loc[prices.index[t]]
    by_hand = [r[t], r[t - 1], r[t - 2], r[t - 4], r[t - 9], r[t - 19 : t + 1].std(ddof=1), r[t - 19 : t + 1].sum()]
    assert np.allclose(row[FEATURES].to_numpy(dtype=float), by_hand)
    assert np.isclose(row["target"], r[t + 1])


def test_6_ridge_matches_its_exact_solution(prices):
    frame = make_features(prices)
    X, y = frame[FEATURES].to_numpy(), frame["target"].to_numpy()
    train, new = X[:750], X[750:771]
    z = (train - train.mean(0)) / train.std(0)
    b = np.linalg.solve(z.T @ z + 1.0 * np.eye(z.shape[1]), z.T @ (y[:750] - y[:750].mean()))
    by_hand = y[:750].mean() + (new - train.mean(0)) / train.std(0) @ b
    assert np.allclose(by_hand, LinearLagged().fit(train, y[:750]).predict(new))


def test_7_walk_forward_steps():
    folds = list(walk_forward(1000))
    assert len(folds[0][0]) == 750 and len(folds[0][1]) == 21
    assert all(len(b[0]) - len(a[0]) == 21 for a, b in zip(folds, folds[1:], strict=False))
    assert all(train.max() < test.min() for train, test in folds)


def test_8_error_against_no_change(prices):
    f: Forecast = walk_forward_forecasts(prices, models=[LinearLagged()])[0]
    rmse = np.sqrt(np.mean((f.actual - f.predicted) ** 2))
    nothing = np.sqrt(np.mean(f.actual**2))
    assert np.isclose(score(f)["rmse_bp"], rmse * 1e4)
    shown = summarise(prices).set_index("model").loc[LinearLagged.name, "rmse_vs_no_change"]
    assert np.isclose(shown, rmse / nothing)


def test_9_range_uses_earlier_misses_and_widens_in_rough_markets(prices):
    moves = recent_moves(prices["Close"])
    miss = pd.Series(np.abs(np.random.default_rng(1).normal(0, 0.01, 400)), index=prices.index[-400:])
    day = miss.index[300]
    scale = moves[miss.index] ** 0.75
    by_hand = np.quantile((miss / scale)[50:300], 0.8) * scale[day]
    assert np.isclose(usual_miss(miss, moves)[day], by_hand)

    # The same misses give a wider range when recent moves are larger.
    rough = moves.copy()
    rough[day] *= 2
    assert np.isclose(usual_miss(miss, rough)[day], by_hand * 2**0.75)


def test_10_significance_test_finds_real_skill_and_ignores_luck():
    rng = np.random.default_rng(0)
    actual = rng.normal(0, 0.01, 2000)
    dates = pd.bdate_range("2015-01-01", periods=2000)
    real = Forecast("sees part of the move", dates, actual, actual * 0.3)
    assert beats_no_change(real) < 0.001
    assert beats_no_change(Forecast("no change", dates, actual, np.zeros(2000))) == 1.0
    # Useless forecasts should pass at the 5% level about 5% of the time, or less.
    lucky = [beats_no_change(Forecast("noise", dates, actual, rng.normal(0, 0.001, 2000))) < 0.05 for _ in range(200)]
    assert np.mean(lucky) <= 0.08
