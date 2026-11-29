"""The static Netlify page is generated from results/summary.csv and is up to date."""

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_builder():
    spec = importlib.util.spec_from_file_location("build_site", ROOT / "scripts" / "build_site.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_page_lists_every_stock_from_the_results():
    page = load_builder().build()
    for ticker in ["AAPL", "MSFT", "TSLA", "RELIANCE.NS", "HDFCBANK.NS"]:
        assert ticker in page
    assert "<script" not in page  # static page, no scripts


def test_committed_page_matches_the_results():
    committed = (ROOT / "site" / "index.html").read_text(encoding="utf-8").replace("\r\n", "\n")
    assert committed == load_builder().build(), "run: python scripts/build_site.py"
