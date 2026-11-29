"""Runs the Streamlit app end to end on synthetic prices (no network).

The error case runs first: Streamlit caches successful results by ticker for the
whole test process, but never caches an exception.
"""

from pathlib import Path

from conftest import synthetic_prices
from streamlit.testing.v1 import AppTest

import leakagelab.data as data

APP = str(Path(__file__).parents[1] / "streamlit_app.py")


def test_app_shows_a_clear_error_when_data_is_unavailable(monkeypatch):
    def fail(ticker):
        raise data.DataUnavailable("No prices returned for AAPL.")

    monkeypatch.setattr(data, "load_prices", fail)
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception
    assert at.error and "No prices returned" in at.error[0].value
    assert any(b.label == "Retry" for b in at.button)


def test_app_renders_both_results(monkeypatch):
    monkeypatch.setattr(data, "load_prices", lambda ticker: synthetic_prices(1100))
    at = AppTest.from_file(APP, default_timeout=120).run()
    assert not at.exception
    labels = [m.label for m in at.metric]
    assert "2024 model, R² on prices" in labels
    assert any("Best honest model" in label for label in labels)
    assert [t.label for t in at.tabs] == ["The trap", "Honest forecast", "Method"]
