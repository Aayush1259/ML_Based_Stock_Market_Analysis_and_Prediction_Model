# Leakage Lab: improvement plan

P0 must, P1 should, P2 could. One phase at a time; nothing pushed or deployed without
the owner's go-ahead.

## Phase 0: stop the harm (now)

| P | What | Why | Check |
| --- | --- | --- | --- |
| P0 | Owner revokes the NewsAPI key in `python/news.py` | It is public | Key removed in the NewsAPI dashboard |
| Decided | Keep the portfolio card while v2 is built (owner decision, 2026-11-28); switch it to the live URL when v2 ships | Owner preference | Card updated at launch |
| Done | Tagged the current state `v1-college`; README explains why v1 is retired | Keep the history honest and findable | Tag exists |

## Phase 1: clean slate

| P | What | Why | Check |
| --- | --- | --- | --- |
| Done | Remove the PHP site, HTML pages, `Table Structure/`, videos, images, batch files, `CMD codes.txt`, per-ticker scripts | Insecure or duplicated | Repo is mostly `src/`, `app/`, `tests/`, `docs/` |
| Done | `pyproject.toml`, `requirements.txt` (pinned), `.gitignore`, `.env.example`, MIT licence | Runnable and clear | `uv sync && make test` on a clean clone |

## Phase 2: honest pipeline

| P | What | Why | Check |
| --- | --- | --- | --- |
| Done (changed) | Prices are downloaded at run time for a fixed window (2015-01-01 to 2025-12-31) instead of committing a snapshot, which avoids redistributing Yahoo data; results are cached for a day | Reproducible numbers without storing third-party data | `make eval` equivalent: `python -m leakagelab.evaluate` reproduces `results/summary.csv` |
| Done | Features from past data only; walk-forward splits | Correct evaluation | `test_no_lookahead.py` passes |
| Done | Baselines and linear model; metrics table | Honest comparison | `make eval` writes `results/summary.csv` |
| Done | `leaky.py` reproducing the 2024 setup | The lesson | The leakage test fails on it, as expected |
| Done | Gradient boosting on lagged features; 5-day horizon | Shows complexity is not the fix | Added to the summary |

## Phase 3: app and ship

| P | What | Why | Check |
| --- | --- | --- | --- |
| Done | Streamlit pages: Home, Trap, Honest forecast, Method, with disclaimer | The 60-second path | Smoke test; manual phone check |
| Done | CI: ruff, mypy, pytest, pip-audit, gitleaks | Keep it correct | Green on `main` |
| P0 | Deploy to Streamlit Community Cloud; uptime monitor | Live | URL works after sleep |
| P0 | README rewrite with the real results table, `CHANGELOG.md`, tag `v2.0.0` | Honest showcase | Every number links to `results/` |
| P1 | Rename the repo (for example `leakage-lab`); GitHub redirects the old URL | Name matches the product | Old URL redirects |
| P0 | Portfolio card "Try it" + "Code", with a one-line story: found and fixed my own leakage | Strong interview story | Links work |

## Definition of done

A visitor sees the leaky score and the honest result side by side within a minute.
The leakage test guards the pipeline in CI. README numbers are reproduced by
`make eval` on a clean clone. No PHP, no accounts, no hard-coded keys.
