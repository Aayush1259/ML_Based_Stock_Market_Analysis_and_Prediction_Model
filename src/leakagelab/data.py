"""Daily price data from Yahoo Finance (via yfinance) for a fixed list of tickers."""

from __future__ import annotations

import pandas as pd

# The ten stocks from the 2024 project.
TICKERS: dict[str, str] = {
    "AAPL": "Apple",
    "AMZN": "Amazon",
    "GOOGL": "Alphabet",
    "MSFT": "Microsoft",
    "TSLA": "Tesla",
    "RELIANCE.NS": "Reliance Industries",
    "TCS.NS": "Tata Consultancy Services",
    "INFY.NS": "Infosys",
    "SBIN.NS": "State Bank of India",
    "HDFCBANK.NS": "HDFC Bank",
}

# A fixed window keeps every reported number reproducible.
START = "2015-01-01"
END = "2025-12-31"

COLUMNS = ["Open", "High", "Low", "Close"]


class DataUnavailable(RuntimeError):
    """Raised when prices cannot be downloaded."""


def tidy(raw: pd.DataFrame) -> pd.DataFrame:
    """Flatten yfinance's column layout and keep complete daily OHLC rows."""
    df = raw.copy()
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    missing = [c for c in COLUMNS if c not in df.columns]
    if missing:
        raise DataUnavailable(f"Price data is missing columns: {', '.join(missing)}")
    df = df[COLUMNS].astype(float).dropna()
    df = df[(df > 0).all(axis=1)]
    df.index = pd.to_datetime(df.index).tz_localize(None)
    df.index.name = "Date"
    return df.sort_index()


def load_prices(ticker: str, start: str = START, end: str = END) -> pd.DataFrame:
    """Download daily open, high, low and close (not adjusted) for one ticker."""
    if ticker not in TICKERS:
        raise ValueError(f"Unknown ticker: {ticker}")
    import yfinance as yf  # imported here so tests never touch the network

    try:
        raw = yf.download(ticker, start=start, end=end, auto_adjust=False, progress=False, threads=False)
    except Exception as exc:  # noqa: BLE001 - surface a clear message instead
        raise DataUnavailable(f"Could not download prices for {ticker}.") from exc
    if raw is None or raw.empty:
        raise DataUnavailable(f"No prices returned for {ticker}. The data source may be busy; try again.")
    df = tidy(raw)
    if len(df) < 300:
        raise DataUnavailable(f"Only {len(df)} days of prices for {ticker}; need at least 300.")
    return df
