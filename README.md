# Stock market analysis and prediction

A 2024 college project: a website for exploring stock prices, with a Linear Regression
"predictor", a watchlist and market news, for ten US and Indian stocks (AAPL, AMZN,
GOOGL, MSFT, TSLA, Reliance, TCS, Infosys, SBI, HDFC Bank).

**Status:** version 1 is retired and kept for reference. It is not safe to deploy (see
below). Version 2, "Leakage Lab", is being built: one Streamlit app that shows why the
v1 model's score was misleading and what an honest forecast looks like. Plan:
[PRD](docs/PRD.md) · [technical design](docs/TRD.md) · [plan](docs/PLAN.md) ·
[engineering standards](docs/STANDARDS.md).

## What v1 contains

- **Website** (`index.html`, per-stock pages, `css/`, `js/`): landing, explore and
  predict pages.
- **PHP + MySQL** (`php/`, `Table Structure/`): sign up, log in and a watchlist, run on XAMPP.
- **Streamlit apps** (`python/`): one per stock plus explore, predict and news pages,
  started together by `run_all_streamlit_apps.bat` on ports 8501–8513. Prices come
  from `yfinance`; news from NewsAPI.
- A demo video is linked from the original write-up.

## What I learned from it (why v1 is retired)

- **The model did not forecast anything.** It predicted a day's closing price from the
  same day's open, high and low. The high and low already bracket the close, so the
  error looks tiny. A real forecast may only use information available before the day
  starts.
- **The test split looked into the future.** `train_test_split` shuffled the days, so
  the model trained on dates after the ones it was tested on.
- **No baseline.** Without comparing to "tomorrow equals today", low error on price
  levels means very little.
- **Security.** The watchlist builds SQL from form input (SQL injection), passwords are
  stored and shown in plain text, the "current user" is simply the last person who
  logged in, and an API key was written into the code.

Version 2 fixes each of these: next-day returns as the target, walk-forward validation,
naive baselines, a test that fails on look-ahead leakage, and no accounts at all.

## Running v1 (reference only, local machine)

Requires XAMPP (Apache + MySQL), Python 3 with `streamlit`, `yfinance`, `yahoo_fin`,
`plotly`, `scikit-learn`, `newsapi-python` and `streamlit-option-menu`.

1. Start Apache and MySQL in XAMPP; create a database `loginpage` with the tables in
   `Table Structure/`.
2. Run `python/run_all_streamlit_apps.bat`.
3. Open `http://localhost/<folder>/index.html`.

Do not expose this version to the internet.
