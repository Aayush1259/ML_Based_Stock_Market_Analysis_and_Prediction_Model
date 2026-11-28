# Leakage Lab: technical requirements

Status: draft for v2.0 · Owner: Aayush Modi · Last updated: 2026-11-28 · Rules: `docs/STANDARDS.md`

## 1. Current state (v1, 2024)

XAMPP (Apache, PHP, MySQL) website with `login`, `signup` and `watchlist` tables,
static HTML pages per ticker, and 13 Streamlit apps started together by a batch file
(ports 8501–8513).

| Area | Problem | Effect |
| --- | --- | --- |
| Security | `php/watchlist.php` builds SQL from `$_POST['images']` | SQL injection |
| Security | Passwords stored in plain text; `details.php` prints the last logged-in user's password into the page | Credential exposure |
| Security | "Current user" is the newest row in `login`; no sessions | Anyone sees whoever logged in last |
| Security | NewsAPI key hard-coded in `python/news.py` | Leaked key; revoke |
| ML | `X = [open, high, low]`, `y = close` on the same day | Target leakage: not a forecast |
| ML | `train_test_split(shuffle=True)` on a time series | Look-ahead: trains on the future |
| ML | No baseline; MSE/MAE/RMSE on price levels only | Scores look good and mean nothing |
| Code | 10 per-ticker scripts that differ by a few lines; 26 near-identical HTML pages | Duplication |
| Ops | Live `yfinance`/`yahoo_fin` calls; Yahoo often blocks cloud IPs | Breaks when deployed |
| Repo | Videos, screenshots and images committed; `CMD codes.txt`; no dependency file, tests or licence | Heavy, unrunnable |

## 2. Target architecture (v2.0)

```mermaid
flowchart LR
  D[data/snapshot/*.parquet, daily OHLCV, fixed end date] --> F[features.py: lagged returns only]
  F --> S[splits.py: walk-forward, expanding window]
  S --> M[models.py: naive, mean, linear, optional GBM]
  M --> E[evaluate.py: MAE, RMSE, directional accuracy vs baselines]
  E --> A[Streamlit app: Trap / Honest / Method]
  L[leaky.py: the 2024 setup, kept for the demo] --> A
```

Decisions:

| # | Decision | Why |
| --- | --- | --- |
| 1 | Delete the PHP/MySQL site entirely | Securing it costs more than it is worth; accounts are out of scope |
| 2 | One Streamlit app with pages, deployed on Streamlit Community Cloud | Free, one URL, already the project's UI library |
| 3 | Predict next-day returns, not price levels | Price levels make any model look good (prices are close to yesterday's) |
| 4 | Walk-forward validation (expanding window, refit monthly) | The only honest way to test a time-series forecast |
| 5 | Baselines always shown | A model is only interesting if it beats "tomorrow equals today" |
| 6 | Committed data snapshot (if the licence allows) with a refresh script | Reproducible results; no runtime calls to blocked APIs |
| 7 | Keep the leaky setup as a clearly labelled module | The lesson is the point of v2 |

## 3. Modules

```text
src/leakagelab/
  data.py        load snapshot; refresh script (offline, owner-run)
  features.py    lagged log returns (1, 5, 20 days), rolling volatility; uses data up to t-1 only
  splits.py      walk_forward(index, start, step) -> (train_idx, test_idx) pairs
  models.py      NaiveLast, MeanReturn, LinearLagged, (P1) GradientBoostingLagged
  leaky.py       same-day open/high/low -> close, shuffled split (for the demo only)
  evaluate.py    metrics and summary table; CLI: python -m leakagelab.evaluate
app/
  Home.py, pages/1_Trap.py, pages/2_Honest_forecast.py, pages/3_Method.py
tests/           test_no_lookahead.py, test_splits.py, test_metrics.py, test_app_smoke.py
```

## 4. Leakage guard

`test_no_lookahead.py` shifts the future: it replaces every row after time t with
random values and checks that features and predictions at time t do not change. The
test must fail for `leaky.py` and pass for the honest pipeline.

## 5. Testing, CI, deployment

- pytest, ruff, mypy; `pip-audit`; gitleaks. Streamlit app smoke test with
  `streamlit.testing`.
- Python 3.12, `pyproject.toml`, `uv.lock`. `requirements.txt` exported for Streamlit Cloud.
- Streamlit Community Cloud from `main`; uptime monitor on the app URL.

## 6. Risks

| Risk | Mitigation |
| --- | --- |
| Snapshot licence not allowed | Fetch at build time with caching; document the source |
| Honest model is no better than the baseline | Show that clearly; it is the expected and correct result for daily returns |
| Reviewers read the old PHP in history | README states v1 is retired and why; tag `v1-college` before removal |
