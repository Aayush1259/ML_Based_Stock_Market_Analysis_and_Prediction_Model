# FinFlexx

Explore ten US and Indian stocks, read market news, and see a next-day forecast that shows
how often it is wrong.

**Website:** [finflexx-aayush1259.netlify.app](https://finflexx-aayush1259.netlify.app/)

For learning only. Nothing here is financial advice.

## What it does

| Page | What you can do |
| --- | --- |
| Home | Live ticker, search, price chart, and the ten stocks |
| News | Market headlines, or headlines for one stock |
| Explore Stocks | Price chart for any stock and time frame |
| Predict | A next-day forecast with its usual range, how often its direction was right, and its last 60 forecasts beside what happened |
| Watchlist | Save stocks in your own browser. No account or password |
| The 2024 mistake | Why the 2024 version scored 0.9999 without predicting anything |

The 2024 version scored almost perfectly because it used each day's high and low to work out
that same day's close. This version keeps the FinFlexx interface and replaces the model with
one tested only on days it had not seen.

## How the website works

- `site/` is plain HTML, CSS and JavaScript. There is no server, database or API key.
- Charts, quotes and news are TradingView's public embeds. Indian stocks use their BSE listing,
  because the free charts do not include NSE.
- Forecasts and test results are in `site/data.json`, made by `scripts/build_site.py`. Only
  percentages are stored, never Yahoo's prices. Forecasts do not update by themselves.

```bash
python scripts/serve.py                      # http://localhost:8080, with the live security headers
PYTHONPATH=src python scripts/build_site.py --forecasts   # refresh the forecasts
```

## Results

From `python -m leakagelab.evaluate` (`results/summary.csv`): daily prices from
Yahoo Finance, 2015-01-01 to 2025-12-31, about 1,990 forecast days per stock.

RMSE of next-day return forecasts relative to "no change" (1.000 = same error; lower is better):

| Stock | Historical mean | Linear model | Gradient boosting | 2024 setup R² (leaky) |
| --- | --- | --- | --- | --- |
| AAPL | 0.999 | 1.004 | 1.004 | 0.9999 |
| AMZN | 1.000 | 1.004 | 1.027 | 0.9998 |
| GOOGL | 0.999 | 1.005 | 1.026 | 0.9998 |
| MSFT | 0.999 | 0.999 | 1.018 | 0.9999 |
| TSLA | 1.000 | 1.003 | 1.014 | 0.9997 |
| RELIANCE.NS | 1.000 | 1.005 | 1.016 | 0.9999 |
| TCS.NS | 1.000 | 1.006 | 1.027 | 0.9998 |
| INFY.NS | 1.000 | 1.004 | 1.012 | 0.9999 |
| SBIN.NS | 1.000 | 1.006 | 1.032 | 0.9998 |
| HDFCBANK.NS | 1.000 | 1.004 | 1.033 | 0.9998 |

No model beats "no change". A Diebold-Mariano test on each of the 30 pairs of model and stock
finds none with really smaller errors (the smallest p-value is 0.19, and it would need to be
under 0.05). That is the expected and honest result for daily returns. The leaky setup's R² looks perfect on every stock, yet the
zero-skill rule "today's close = yesterday's close" also scores R² 0.997 to 0.999 on
price levels.

### Does the range hold?

The Predict page shows a range that should hold on 8 days out of 10. The first version used the
same width on calm and rough days, so it failed when prices moved most. The new one follows
recent moves. Its setting was chosen on 2018 to 2021 and checked on 2022 to 2025, 9,935 forecasts
across the ten stocks (`python scripts/check_range.py`, `results/range.csv`):

| Days (goal: 80%) | Same width | Follows recent moves |
| --- | --- | --- |
| All | 79.7% | 80.1% |
| Rough: the 20% of days with the largest recent moves | 69.9% | 81.6% |
| Calm: the 20% with the smallest | 86.3% | 78.7% |

The average width is almost the same (2.16% and 2.19%). It says how big a move could be, not
which way it goes.

## The maths

`C`, `O`, `H` and `L` are the day's close, open, high and low. `r` is the daily log return.

| Step | Formula | Why |
| --- | --- | --- |
| 2024 model (leaky) | `Ĉ(t) = b0 + b1·O(t) + b2·H(t) + b3·L(t)` | `H(t)` and `L(t)` are known only after day `t`, and `L ≤ C ≤ H` |
| Score | `R² = 1 − Σ(C − Ĉ)² / Σ(C − mean C)²` | Prices drift far from their mean, so R² on prices is close to 1 for almost any nearby guess |
| Check | `Ĉ(t) = C(t−1)` | Has no skill and still scores above 0.99 |
| Honest target | `r(t+1) = ln(C(t+1) / C(t))` | Removes the price level |
| Inputs | returns of days `t, t−1, t−2, t−4, t−9`; 20-day standard deviation and sum of `r`; each scaled with training days only | All are known at the close of day `t` |
| Linear model | minimise `Σ(r − b0 − z·b)² + α·Σb²`, `α = 1` | Ridge regression keeps weights small |
| Walk-forward | train on days `1…n`, test on the next 21, then `n = n + 21`, from `n = 750` | Tested days always come later |
| Result | `RMSE(model) / RMSE(no change)`, where `RMSE = √mean((r − r̂)²)` | 1.000 is the same as predicting no change |
| Usual miss | 80th percentile of `abs(miss) / v^0.75` over the last 250 days, times today's `v^0.75` | The range on the Predict page. `v` is the recent size of daily moves |

## How it works

```mermaid
flowchart LR
  D[Daily OHLC, Yahoo Finance] --> F[Features from past data only]
  F --> W[Walk-forward: train on the past, test on the next month, refit]
  W --> M[No change · mean · ridge · gradient boosting]
  M --> E[RMSE, MAE, direction vs baselines]
  D --> L[2024 setup, kept for the demo]
```

- **Target:** next-day log return (close to close).
- **Features:** returns of the last 1, 2, 3, 5 and 10 days, 20-day volatility, 20-day momentum.
- **Validation:** expanding window, 750 days to start, refit every 21 days.
- **Leakage guard:** `tests/test_no_lookahead.py` overwrites the day being predicted
  and everything after it, and checks that the inputs to that prediction do not
  change. It passes for this pipeline and fails for the 2024 setup.

## Words used here

| Word | What it means |
| --- | --- |
| Leakage | When a model is given information it could not have had at the time, so its score looks better than it is |
| Return | How much a price changed from one day to the next. The log return is a close version that is easier to add up |
| RMSE | The usual size of the mistakes. Large mistakes count more |
| MAE | The average size of the mistakes |
| R² | How well the guesses follow the real values. 1 is perfect, and 0 is no better than the average |
| "No change" | The simplest forecast: tomorrow is the same as today. A useful model has to beat it |
| Ridge regression | A straight-line model that is kept from trusting any one input too much |
| Gradient boosting | A model made of many small decision trees, each fixing the mistakes of the ones before |
| Walk-forward test | Train on the past, test on the next days, then move ahead and repeat |
| Diebold-Mariano test | A check of whether one forecast is really better than another, or just lucky |
| p-value | How easily luck alone could give a result like this. Under 0.05 is the usual line |
| Volatility | How much a price jumps around |
| Momentum | How far a price has moved lately |
| OHLC | The open, high, low and close price of a day |
| Ticker | The short name of a stock, such as AAPL for Apple |

## Run it locally

Python 3.11 or newer.

```bash
git clone https://github.com/Aayush1259/ML_Based_Stock_Market_Analysis_and_Prediction_Model.git
cd ML_Based_Stock_Market_Analysis_and_Prediction_Model
python -m venv .venv && . .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run streamlit_app.py                  # http://localhost:8501
```

The first load of each stock downloads its prices and runs the walk-forward test
(about 10 seconds); results are cached for a day.

## Tests and evaluation

```bash
pip install -r requirements-dev.txt
pytest                                    # offline, on synthetic prices
PYTHONPATH=src python -m leakagelab.evaluate   # downloads prices, writes results/summary.csv
```

CI runs ruff, the tests, `pip-audit` and a secret scan on every push.

## Deploy

The Streamlit app is optional:

1. Sign in at [share.streamlit.io](https://share.streamlit.io) with GitHub.
2. **Create app** → this repository, branch `main`, main file `streamlit_app.py`.
3. Deploy. No secrets are needed.

Netlify publishes `site/` as it is (`netlify.toml`). No secrets are needed.

## Project layout

| Path | What it holds |
| --- | --- |
| `site/` | The website |
| `scripts/` | Build the site data, serve it locally |
| `streamlit_app.py` | The 2024 mistake as an interactive Python app |
| `src/leakagelab/` | Data loading, features, walk-forward splits, models, the 2024 setup, evaluation |
| `tests/` | Leakage guard, pipeline and app tests |
| `results/summary.csv` | Evaluation output used in this README |
| `docs/` | [PRD](docs/PRD.md), [technical design](docs/TRD.md), [plan](docs/PLAN.md), [standards](docs/STANDARDS.md) |

## Version 1 (2024)

The original college project (a PHP + MySQL site with per-stock Streamlit pages) is
kept in the [`v1-college`](https://github.com/Aayush1259/ML_Based_Stock_Market_Analysis_and_Prediction_Model/tree/v1-college)
tag. It is not safe to deploy: it had SQL injection, plain-text passwords and a
hard-coded API key, besides the leaky model.

## Licence

MIT. See [LICENSE](LICENSE).
