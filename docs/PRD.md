# FinFlexx: product requirements

Status: live, version 2 · Owner: Aayush Modi · Last updated: 2026-12-26

## In one line

A website that shows live charts and news for ten US and Indian stocks, and a next-day forecast
that says how often it is wrong.

## The problem

Many student stock projects show a near-perfect score. The first FinFlexx (2024) did too: 0.9999.
The score came from using each day's high and low to work out that same day's close. People who see
such a number trust it, and nothing on the page tells them not to.

## Who it is for

| Person | Needs | It works if |
| --- | --- | --- |
| Someone new to investing | To see what a forecast can and cannot tell them | They read the range and the "we don't know" note, not only the forecast |
| A student or interviewer | To see whether the model was tested fairly | In a minute they find the old score, why it was wrong and the fair result |
| A visitor on a phone | To use it without an account | Every page works with no sign-up |

## Goals

1. Never show a forecast without its usual range and how often its direction was right.
2. The range holds on about 80% of days, in rough markets too.
3. Every number on the site can be made again with one command.
4. No account, no tracking, no API key.

## Not goals

- Trading signals or advice. If the model is no better than "no change", the site says so.
- More stocks, or prices by the minute.
- Storing Yahoo's prices. Only percentages are saved.

## What is in it

| Page | Must do |
| --- | --- |
| Home, Explore, News | Charts and headlines from TradingView |
| Predict | Forecast, range, how often the range held, direction score, last 60 forecasts against what happened |
| Watchlist | Saved in this browser only |
| The 2024 mistake | The 2024 mistake, the fair test and the maths |

## How we know it works

| Measure | Goal | Result (2026-12-26) |
| --- | --- | --- |
| Range holds, all days, 2022 to 2025 | 80% | 80.1% |
| Range holds, rough days, 2022 to 2025 | 80% | 81.6% (69.9% before) |
| Models that beat "no change" | Report it honestly | 0 of 30 model and stock pairs |
| The leakage test | Fails for the 2024 setup, passes for this one | Yes |

## Open

- Forecasts are refreshed by hand. A note appears when they are more than 5 days old.
- Nobody outside the project has tested whether people understand the range.
