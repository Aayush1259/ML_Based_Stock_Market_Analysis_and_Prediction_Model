"""Write site/data.json, the only data file the website reads.

    python scripts/build_site.py               # refresh the test results from results/summary.csv
    python scripts/build_site.py --forecasts   # also download prices and refresh every forecast

No API key is needed. Only results are stored (percentages), never Yahoo's prices.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from leakagelab.data import TICKERS, load_prices  # noqa: E402
from leakagelab.predict import next_day_forecast  # noqa: E402

RESULTS = ROOT / "results" / "summary.csv"
OUT = ROOT / "site" / "data.json"

# TradingView's free charts do not include NSE, so Indian stocks use their BSE listing.
CHARTS = {
    "AAPL": "NASDAQ:AAPL",
    "GOOGL": "NASDAQ:GOOGL",
    "MSFT": "NASDAQ:MSFT",
    "TSLA": "NASDAQ:TSLA",
    "AMZN": "NASDAQ:AMZN",
    "RELIANCE.NS": "BSE:RELIANCE",
    "TCS.NS": "BSE:TCS",
    "INFY.NS": "BSE:INFY",
    "SBIN.NS": "BSE:SBIN",
    "HDFCBANK.NS": "BSE:HDFCBANK",
}
MODELS = {
    "Historical mean return": "mean",
    "Linear model on past returns": "linear",
    "Gradient boosting on past returns": "boosting",
}


def tested_results() -> tuple[str, dict[str, dict]]:
    with RESULTS.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    out: dict[str, dict] = {}
    for r in rows:
        t = out.setdefault(r["ticker"], {})
        if r["model"].startswith("2024 setup"):
            t["leaky_r2"] = float(r["leaky_r2"])
            t["naive_r2"] = float(r["naive_price_r2"])
        elif r["model"] in MODELS:
            t[MODELS[r["model"]]] = round((float(r["rmse_vs_no_change"]) - 1) * 100, 2)
    return rows[0]["window"], out


def build(forecasts: dict[str, dict]) -> dict:
    window, results = tested_results()
    return {
        "window": window,
        "stocks": [
            {
                "ticker": t,
                "name": TICKERS[t],
                "chart": chart,
                "results": results[t],
                "forecast": forecasts[t],
            }
            for t, chart in CHARTS.items()
        ],
    }


def stored_forecasts() -> dict[str, dict]:
    return {s["ticker"]: s["forecast"] for s in json.loads(OUT.read_text(encoding="utf-8"))["stocks"]}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--forecasts", action="store_true")
    if parser.parse_args().forecasts:
        # Today is left out because its price bar may still be changing.
        end = date.today().isoformat()
        forecasts = {t: next_day_forecast(load_prices(t, end=end)) for t in CHARTS}
    else:
        forecasts = stored_forecasts()
    OUT.write_text(json.dumps(build(forecasts), indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
