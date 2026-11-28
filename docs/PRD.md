# Stock forecasting, honestly ("Leakage Lab"): product requirements

Status: draft for v2.0 · Owner: Aayush Modi · Last updated: 2026-11-28

## One line

An interactive app that shows how easy it is to fool yourself when predicting stock
prices, then shows what an honest forecast looks like next to a simple baseline.

## Background

Version 1 (2024) was a college project: a PHP and MySQL site with login and a
watchlist, plus thirteen Streamlit apps, one per stock or page. Its model predicted a
day's closing price from the same day's open, high and low. That is target leakage:
the high and low already bracket the close, so the score looks excellent while
forecasting nothing. The split also shuffled days, so the model trained on the future.

Version 2 keeps the lesson and drops the rest. Finding and fixing your own model's
leakage is a stronger signal of ML judgment than another dashboard.

## Who it is for

| Persona | Need | Success |
| --- | --- | --- |
| ML interviewer or student | See whether the author understands evaluation | Within a minute, sees the leaky score, why it is wrong, and the honest result |
| Curious investor | Understand what a model can and cannot predict | Reads plain explanations; never sees advice |
| First-time visitor on a phone | See it work with no setup | Picks a ticker and sees both results side by side |

## Goals (v2.0)

1. One app, one URL, no login. Choose a ticker from a fixed list.
2. "The trap" view: the 2024 model's same-day setup, its suspiciously high score, and
   a plain explanation of the leak.
3. "Honest forecast" view: next-day return forecasts with walk-forward validation,
   compared with naive baselines ("tomorrow equals today", "average return").
4. A results table that anyone can regenerate with one command.

## Non-goals

- Trading signals, portfolio advice, real-time prices, accounts, watchlists, news.
- Beating the market. If the honest model does not beat the baseline, the app says so.

## User stories

- As a visitor, I pick a ticker and see a chart of its prices from the stored snapshot.
- As a visitor, I see the leaky model's R² next to the honest model's error and the
  baseline's error, with one sentence on what each means.
- As a reviewer, I open "Method" and read how the split works, which features are
  allowed, and the test that guards against leakage.
- As a developer, I run `make eval` and get the same table.

## The 60-second path

Open the URL, the default ticker loads with both results visible on the first screen,
and a short caption explains the gap. Changing the ticker updates both.

## Scope

Must (P0): ticker select (a fixed list of 8–10 US and Indian tickers from the original
project), price chart, trap view, honest view with two baselines, method page,
disclaimer ("educational, not financial advice").

Should (P1): horizon choice (1 or 5 days), a second honest model (for example gradient
boosting on lagged returns) to show that complexity does not fix a weak signal.

Could (P2): download the results CSV.

## Success metrics

- Correctness: the leakage test fails on the 2024 setup and passes on the honest one.
- Reproducibility: `make eval` on a clean clone reproduces the README table exactly
  (fixed snapshot, fixed seeds).
- Speed: the app's first screen renders in under 5 seconds on a warm server.

## Dependencies and open questions

- Owner revokes the NewsAPI key that is hard-coded in `python/news.py` (blocking).
- Data snapshot licence: confirm the source's terms allow storing a small daily-price
  snapshot in a public repo; otherwise fetch at build time and cache.
