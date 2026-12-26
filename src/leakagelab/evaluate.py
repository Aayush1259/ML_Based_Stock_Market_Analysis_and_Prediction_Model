"""Walk-forward evaluation of every model against the baselines.

Run ``python -m leakagelab.evaluate`` to download prices for every ticker and
write ``results/summary.csv``. The README table comes from that file.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from math import erfc, sqrt
from pathlib import Path

import numpy as np
import pandas as pd

from leakagelab.data import END, START, TICKERS, DataUnavailable, load_prices
from leakagelab.features import FEATURES, make_features
from leakagelab.leaky import price_level_naive, run_leaky
from leakagelab.models import all_models
from leakagelab.splits import walk_forward


@dataclass
class Forecast:
    model: str
    dates: pd.DatetimeIndex
    actual: np.ndarray
    predicted: np.ndarray


def walk_forward_forecasts(prices: pd.DataFrame, initial: int = 750, step: int = 21, models=None) -> list[Forecast]:
    frame = make_features(prices)
    X, y = frame[FEATURES].to_numpy(), frame["target"].to_numpy()
    results = []
    for model in models or all_models():
        preds = np.empty(0)
        test_rows = np.empty(0, dtype=int)
        for tr, te in walk_forward(len(frame), initial=initial, step=step):
            model.fit(X[tr], y[tr])
            preds = np.concatenate([preds, model.predict(X[te])])
            test_rows = np.concatenate([test_rows, te])
        results.append(Forecast(model.name, frame.index[test_rows], y[test_rows], preds))
    return results


def score(f: Forecast) -> dict[str, float]:
    err = f.predicted - f.actual
    nonzero = f.actual != 0
    hits = np.sign(f.predicted[nonzero]) == np.sign(f.actual[nonzero])
    return {
        "mae_bp": float(np.mean(np.abs(err)) * 1e4),  # basis points of log return
        "rmse_bp": float(np.sqrt(np.mean(err**2)) * 1e4),
        "direction_acc": float(np.mean(hits)) if (f.predicted[nonzero] != 0).any() else float("nan"),
    }


def beats_no_change(f: Forecast, lags: int = 5) -> float:
    """Diebold-Mariano test, one-sided. A small p-value means the errors are really smaller.

    Compares squared errors day by day. The variance allows for nearby days being alike.
    """
    gain = f.actual**2 - (f.actual - f.predicted) ** 2  # positive on days the model is closer
    n, x = len(gain), gain - gain.mean()
    var = np.mean(x * x) + 2 * sum((1 - k / (lags + 1)) * np.sum(x[k:] * x[:-k]) / n for k in range(1, lags + 1))
    if var <= 0:
        return 1.0
    return 0.5 * erfc(gain.mean() / sqrt(var / n) / sqrt(2))


def summarise(prices: pd.DataFrame) -> pd.DataFrame:
    rows = []
    forecasts = walk_forward_forecasts(prices)
    base_rmse = score(forecasts[0])["rmse_bp"]
    for f in forecasts:
        s = score(f)
        s["rmse_vs_no_change"] = s["rmse_bp"] / base_rmse
        s["p_beats_no_change"] = beats_no_change(f)
        rows.append({"model": f.model, **s, "n_days": len(f.actual)})
    return pd.DataFrame(rows)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="results/summary.csv")
    args = parser.parse_args(argv)

    rows = []
    for ticker in TICKERS:
        try:
            prices = load_prices(ticker)
        except DataUnavailable as exc:
            print(f"skip {ticker}: {exc}")
            continue
        leak = run_leaky(prices)
        naive_r2, naive_pct = price_level_naive(prices)
        for _, r in summarise(prices).iterrows():
            rows.append({"ticker": ticker, **r.to_dict()})
        rows.append(
            {
                "ticker": ticker,
                "model": "2024 setup (same-day high/low, shuffled split)",
                "leaky_r2": leak.r2,
                "leaky_mae_pct": leak.mae_pct,
                "naive_price_r2": naive_r2,
                "naive_price_mae_pct": naive_pct,
            }
        )
        print(f"done {ticker}")

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    table = pd.DataFrame(rows)
    table.insert(0, "window", f"{START} to {END}")
    table.to_csv(out, index=False, float_format="%.4f")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
