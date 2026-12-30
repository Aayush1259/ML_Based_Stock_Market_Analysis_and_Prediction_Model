"""FinFlexx: why my 2024 stock "predictor" looked perfect, and what an honest forecast shows.

Run locally:  streamlit run streamlit_app.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import plotly.graph_objects as go  # noqa: E402
import streamlit as st  # noqa: E402

from leakagelab.data import END, START, TICKERS, DataUnavailable, load_prices  # noqa: E402
from leakagelab.evaluate import summarise  # noqa: E402
from leakagelab.leaky import price_level_naive, run_leaky  # noqa: E402

st.set_page_config(page_title="FinFlexx", page_icon="📉", layout="centered")

INK = "#1c1c1c"
ACCENT = "#24513a"
MUTED = "#8a8a85"


@st.cache_data(ttl=24 * 3600, show_spinner=False)
def prices_for(ticker: str) -> pd.DataFrame:
    return load_prices(ticker)


@st.cache_data(ttl=24 * 3600, show_spinner=False)
def results_for(ticker: str):
    prices = prices_for(ticker)
    leak = run_leaky(prices)
    naive_r2, naive_pct = price_level_naive(prices)
    table = summarise(prices)
    return leak, naive_r2, naive_pct, table


st.title("FinFlexx: why 99.9% was wrong")
st.markdown(
    "In 2024 I built a stock price predictor whose errors looked tiny. Re-running its exact setup "
    "today gives an almost perfect **R² of 0.9999**, yet it was not predicting anything. "
    "This app shows why, and what an honest forecast looks like."
)
st.caption("Educational only. Nothing here is financial advice.")

ticker = st.selectbox(
    "Stock",
    list(TICKERS),
    format_func=lambda t: f"{TICKERS[t]} ({t})",
    help=f"Daily prices from Yahoo Finance, {START} to {END}.",
)

try:
    with st.spinner("Downloading prices and running the walk-forward test (about 10 seconds the first time)…"):
        leak, naive_r2, naive_pct, table = results_for(ticker)
except DataUnavailable as exc:
    st.error(f"{exc} The free price source sometimes refuses requests; wait a minute and press Retry.")
    if st.button("Retry"):
        st.cache_data.clear()
        st.rerun()
    st.stop()

best = table.iloc[1:].sort_values("rmse_vs_no_change").iloc[0]

c1, c2 = st.columns(2)
c1.metric("2024 model, R² on prices", f"{leak.r2:.4f}", help="Looks excellent. It is target leakage.")
gap = (best["rmse_vs_no_change"] - 1) * 100
c2.metric(
    "Best honest model vs 'no change'",
    f"{abs(gap):.1f}% {'lower' if gap < 0 else 'higher'} error",
    help=f"{best['model']}. Anything within a percent or two of 'tomorrow = today' means no real forecasting skill.",
)

trap, honest, method = st.tabs(["The trap", "Honest forecast", "Method"])

with trap:
    st.subheader("What the 2024 model did")
    st.markdown(
        f"""
It predicted each day's **closing** price from that **same day's** open, high and low.
The high and low are only known once the day is over, and the close always sits between
them, so the model just learns to pick a point inside the day's range.

- On held-out days it is off by **{leak.mae_pct:.2f}%** on average, with R² **{leak.r2:.4f}**.
- The test days were picked by a *shuffled* split, so it also trained on days after the ones it was tested on.
- Even the rule "today's close = yesterday's close", which forecasts nothing, scores R² **{naive_r2:.4f}**
  on prices (off by {naive_pct:.2f}% a day). On price levels, a high R² is almost free.
"""
    )
    last = slice(-120, None)
    fig = go.Figure()
    fig.add_scatter(x=leak.test_dates[last], y=leak.actual[last], name="Actual close", line={"color": INK, "width": 2})
    fig.add_scatter(
        x=leak.test_dates[last],
        y=leak.predicted[last],
        name="2024 model",
        mode="markers",
        marker={"color": ACCENT, "size": 6},
    )
    fig.update_layout(
        height=380,
        margin={"l": 10, "r": 10, "t": 40, "b": 10},
        legend={"orientation": "h", "y": -0.15, "x": 0},
        yaxis_title="Price",
        title={"text": "Last 120 test days: a near-perfect fit that forecasts nothing", "font": {"size": 15}},
    )
    st.plotly_chart(fig, width="stretch")

with honest:
    st.subheader("An honest test")
    st.markdown(
        """
Each model predicts **tomorrow's return** using only what was known at today's close: recent
returns, 20-day volatility and 20-day momentum. It is trained on the past, tested on the next
month, then retrained with that month added (walk-forward validation), across about eight years.
"""
    )
    show = table.copy()
    show["vs no change"] = (show["rmse_vs_no_change"] - 1) * 100
    # "No change" never predicts a direction, so it has no up/down score.
    show["direction_acc"] = show["direction_acc"].map(lambda v: "n/a" if pd.isna(v) else f"{v:.1%}")
    show = show.rename(
        columns={
            "model": "Model",
            "mae_bp": "Mean error (bp)",
            "rmse_bp": "RMSE (bp)",
            "direction_acc": "Up/down right",
        }
    )[["Model", "Mean error (bp)", "RMSE (bp)", "vs no change", "Up/down right"]]
    st.dataframe(
        show,
        hide_index=True,
        width="stretch",
        column_config={
            "Mean error (bp)": st.column_config.NumberColumn(format="%.1f"),
            "RMSE (bp)": st.column_config.NumberColumn(format="%.1f"),
            "vs no change": st.column_config.NumberColumn(format="%+.1f%%", help="Change in RMSE against 'no change'"),
            "Up/down right": st.column_config.TextColumn(help="Share of days where the predicted direction was right"),
        },
    )
    daily = np.diff(np.log(prices_for(ticker)["Close"].to_numpy()))
    up_share = float(np.mean(daily > 0))
    st.markdown(
        f"""
**What this says.** No model beats "no change" by a meaningful margin. That is the expected
result for daily returns of large, heavily traded stocks, and it is the honest one. The
"Up/down right" column can look better than a coin flip, but this stock closed higher on
{up_share:.0%} of days in the window, so always saying "up" scores about that much.
bp = basis points of daily log return (100 bp = 1%).
"""
    )

with method:
    st.subheader("How it works")
    st.markdown(
        f"""
- **Data:** daily open, high, low and close from Yahoo Finance via `yfinance`, {START} to {END}, not adjusted.
- **Target:** next-day log return, close to close.
- **Features:** returns of the last 1, 2, 3, 5 and 10 days, 20-day volatility and 20-day momentum.
- **Validation:** walk-forward with an expanding window: 750 days (about three years) to start,
  then refit every 21 days (about a month). Every test day comes after every training day.
- **Baselines:** "no change" (a zero return) and the historical mean return.
- **Models:** ridge regression and gradient-boosted trees on the same features.
- **Leakage guard:** a test overwrites the day being predicted and everything after it, and
  checks that the inputs to that prediction do not change. It passes for this pipeline and
  fails for the 2024 setup, by design.

Code, tests and the full results table:
[github.com/Aayush1259/ML_Based_Stock_Market_Analysis_and_Prediction_Model](https://github.com/Aayush1259/ML_Based_Stock_Market_Analysis_and_Prediction_Model).
The original 2024 version is kept in the `v1-college` tag.
"""
    )
    st.caption(f"Based on {int(table['n_days'].iloc[0])} forecast days for {TICKERS[ticker]}.")
