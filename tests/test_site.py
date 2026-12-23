"""The website reads only site/data.json. These checks run offline."""

import importlib.util
import json
import re
from pathlib import Path

from leakagelab.data import TICKERS
from leakagelab.predict import next_day_forecast

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
DATA = json.loads((SITE / "data.json").read_text(encoding="utf-8"))


def load_builder():
    spec = importlib.util.spec_from_file_location("build_site", ROOT / "scripts" / "build_site.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_data_matches_the_results_file():
    builder = load_builder()
    assert builder.build(builder.stored_forecasts()) == DATA, "run: python scripts/build_site.py"


def test_every_stock_has_a_logo_and_a_forecast_with_its_error():
    assert {s["ticker"] for s in DATA["stocks"]} == set(TICKERS)
    for s in DATA["stocks"]:
        assert (SITE / "img" / f"{s['ticker']}.png").exists()
        f = s["forecast"]
        assert f["usual_miss_pct"] > 0
        assert len(f["dates"]) == len(f["predicted_pct"]) == len(f["actual_pct"]) == 60


def test_site_has_no_keys_localhost_links_or_unsafe_html():
    for name in ["index.html", "app.js", "data.json"]:
        text = (SITE / name).read_text(encoding="utf-8")
        assert not re.search(r"localhost|api_?key\s*[=:]|innerHTML|\bon\w+=\"", text, re.I), name


def test_forecast_uses_only_the_past(prices):
    """Adding a wild extra day must not change the forecasts already made for earlier days."""
    before = next_day_forecast(prices)
    longer = prices.copy()
    longer.loc[longer.index[-1] + (longer.index[-1] - longer.index[-2])] = 5000.0
    after = next_day_forecast(longer)
    assert after["predicted_pct"][:-1] == before["predicted_pct"][1:]
