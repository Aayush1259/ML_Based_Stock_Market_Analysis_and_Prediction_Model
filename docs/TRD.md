# FinFlexx: technical design

Status: matches the code · Owner: Aayush Modi · Last updated: 2026-12-26 · Rules: `docs/STANDARDS.md`

## Overview

```mermaid
flowchart LR
  Y[Yahoo Finance, daily prices] --> F[features.py: past returns only]
  F --> W[splits.py: train on the past, test the next 21 days]
  W --> M[models.py: no change, mean, ridge, boosting]
  M --> E[evaluate.py: errors and significance test]
  M --> P[predict.py: forecast and range]
  E --> R[results/summary.csv]
  R --> B[build_site.py]
  P --> B
  B --> J[site/data.json]
  J --> S[Static website on Netlify]
  T[TradingView embeds] --> S
```

There is no server. The website is files, so there is nothing to keep running or to break into.

## Decisions

| Decision | Why | What was turned down |
| --- | --- | --- |
| Predict the daily change, not the price | Any guess near yesterday's price scores above 0.99 on prices | Price-level models |
| Walk-forward test, refitted every 21 days | The model never sees days after the ones it is tested on | A random split, which caused the 2024 mistake |
| Always compare with "no change" | A model matters only if it beats doing nothing | Showing R² alone |
| Range follows recent moves, to the power 0.75 | One width for every day held on only 70% of rough days | Following moves fully: held on 76% of calm days |
| Choose the 0.75 on 2018 to 2021, check on 2022 to 2025 | A setting looks better than it is on the data that chose it | One score on all years |
| Diebold-Mariano test, 5 days of overlap | Says whether a small gap could be luck | Judging by eye |
| Static site with a saved JSON file | Free, fast and safe. Forecasts change once a day at most | A Python server, a database, Redis |

## Data

`site/data.json`, written only by `scripts/build_site.py`. For each stock: test results, and a
forecast with `as_of`, `forecast_pct`, `usual_miss_pct`, `range_held_pct`, `direction_right_pct`
and the last 60 forecasts beside what happened.

## Security

- `netlify.toml` sends a Content Security Policy, HSTS, `nosniff` and a permissions policy.
- Text is always added as text, never as HTML. A test checks this.
- TradingView runs in sandboxed frames. No keys exist, so none can leak.
- CI runs `pip-audit` and a secret scan on every push.

## Tests

| File | Checks |
| --- | --- |
| `test_no_lookahead.py` | Changing the future does not change a forecast. The 2024 setup fails this |
| `test_formulas.py` | Every formula on the site, worked out by hand |
| `test_site.py` | The site's data matches the results file, and the pages hold no keys or unsafe HTML |
| `test_pipeline.py`, `test_app.py` | The steps together, and the Streamlit app |

## Risks

| Risk | What is done |
| --- | --- |
| Yahoo refuses requests | A clear message. The website still shows the last saved forecast with its date |
| Someone trades on it | No advice, the range and the direction score are always shown |
| Yahoo corrects old prices | Results name their dates, and can be made again |
