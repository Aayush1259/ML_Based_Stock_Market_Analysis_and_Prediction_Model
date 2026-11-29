# Leakage Lab

In 2024 I built a stock price predictor whose errors looked tiny. Re-running its exact
setup gives an R² of 0.9997 to 0.9999, yet it was not predicting anything. Leakage Lab
is the rebuild: an interactive app that shows the leak beside an honest, walk-forward
forecast and simple baselines, for ten US and Indian stocks.

**Live results page:** [finflexx-aayush1259.netlify.app](https://finflexx-aayush1259.netlify.app/) · **Interactive app:** Streamlit Community Cloud (see [Deploy](#deploy)).

Educational only. Nothing here is financial advice.

## What it shows

| View | What you see |
| --- | --- |
| The trap | The 2024 setup (same-day open, high and low → that day's close, shuffled split) and its near-perfect score, plus why "tomorrow = today" also scores R² ≈ 0.999 on prices |
| Honest forecast | Next-day returns predicted from past data only, tested walk-forward, against "no change" and the historical mean |
| Method | Data, features, validation, and the test that guards against leakage |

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

No model beats "no change" by a meaningful margin, which is the expected and honest
result for daily returns. The leaky setup's R² looks perfect on every stock, yet the
zero-skill rule "today's close = yesterday's close" also scores R² 0.997 to 0.999 on
price levels.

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

1. Sign in at [share.streamlit.io](https://share.streamlit.io) with GitHub.
2. **Create app** → this repository, branch `main`, main file `streamlit_app.py`.
3. Deploy. No secrets are needed.

The static results page on Netlify is `site/index.html`, generated from `results/summary.csv`:
`python scripts/build_site.py` (set `APP_URL` to add the Streamlit link). `netlify.toml` publishes `site/`.

## Project layout

| Path | What it holds |
| --- | --- |
| `streamlit_app.py` | The app |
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
