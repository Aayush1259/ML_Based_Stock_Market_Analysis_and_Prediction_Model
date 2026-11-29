"""Build the static Leakage Lab page (site/index.html) from results/summary.csv.

Netlify serves site/ as-is; every number on the page comes from the results file, so
rerun this after `python -m leakagelab.evaluate`:

    python scripts/build_site.py
"""

from __future__ import annotations

import csv
import html
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results" / "summary.csv"
OUT = ROOT / "site" / "index.html"
REPO = "https://github.com/Aayush1259/ML_Based_Stock_Market_Analysis_and_Prediction_Model"
# Set APP_URL when the interactive Streamlit app is deployed.
APP_URL = os.environ.get("APP_URL", "")

NAMES = {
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
MODELS = ["Historical mean return", "Linear model on past returns", "Gradient boosting on past returns"]


def load() -> tuple[str, dict[str, dict]]:
    rows = list(csv.DictReader(RESULTS.open(encoding="utf-8")))
    window = rows[0]["window"]
    by_ticker: dict[str, dict] = {}
    for r in rows:
        t = by_ticker.setdefault(r["ticker"], {})
        if r["model"].startswith("2024 setup"):
            t["leaky_r2"] = float(r["leaky_r2"])
            t["naive_r2"] = float(r["naive_price_r2"])
            t["leaky_mae_pct"] = float(r["leaky_mae_pct"])
        else:
            t[r["model"]] = float(r["rmse_vs_no_change"])
            t["days"] = int(float(r["n_days"]))
    return window, by_ticker


def pct(ratio: float) -> str:
    change = (ratio - 1) * 100
    return "same" if abs(change) < 0.05 else f"{change:+.1f}%"


def build() -> str:
    window, data = load()
    tickers = [t for t in NAMES if t in data]
    leaky = [data[t]["leaky_r2"] for t in tickers]
    naive = [data[t]["naive_r2"] for t in tickers]
    best = min(min(data[t][m] for m in MODELS) for t in tickers)
    days = data[tickers[0]]["days"]

    body_rows = "\n".join(
        "<tr><th scope='row'>{name} <span class='t'>{t}</span></th><td>{r2:.4f}</td>{cells}</tr>".format(
            name=html.escape(NAMES[t]),
            t=html.escape(t),
            r2=data[t]["leaky_r2"],
            cells="".join(f"<td>{pct(data[t][m])}</td>" for m in MODELS),
        )
        for t in tickers
    )
    app_link = (
        f'<a class="btn" href="{html.escape(APP_URL)}">Open the interactive app</a>'
        if APP_URL
        else '<span class="note">The interactive app runs with <code>streamlit run streamlit_app.py</code>; a hosted link will appear here.</span>'
    )

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Leakage Lab · Aayush Modi</title>
<meta name="description" content="Why a 2024 stock predictor scored R² 0.999 without predicting anything, and what an honest walk-forward forecast shows.">
<style>
:root {{ --bg:#fbfaf7; --card:#fff; --ink:#1c1c1c; --body:#3c3c3c; --mute:#5f5f5c; --line:#e4e2db; --accent:#24513a; --soft:#f1f3ef; }}
@media (prefers-color-scheme: dark) {{ :root {{ --bg:#121212; --card:#1a1a1b; --ink:#ecebe6; --body:#c8c7c2; --mute:#9c9c96; --line:#343432; --accent:#8fc9a3; --soft:#202321; }} }}
* {{ box-sizing:border-box; }}
body {{ margin:0; background:var(--bg); color:var(--body); font:16px/1.65 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif; }}
main {{ max-width:880px; margin:0 auto; padding:48px 20px 72px; }}
h1,h2 {{ color:var(--ink); line-height:1.2; }}
h1 {{ font-size:clamp(2rem,1.4rem+2.6vw,3rem); margin:.2em 0 .3em; letter-spacing:-.02em; }}
h2 {{ font-size:1.35rem; margin:2.4em 0 .6em; }}
.kicker {{ text-transform:uppercase; letter-spacing:.14em; font-size:.75rem; color:var(--accent); font-weight:600; }}
.lede {{ font-size:1.15rem; max-width:62ch; }}
.stats {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(220px,1fr)); gap:14px; margin:28px 0; }}
.stat {{ background:var(--card); border:1px solid var(--line); border-radius:14px; padding:18px; }}
.stat b {{ display:block; color:var(--ink); font-size:1.9rem; letter-spacing:-.02em; }}
.stat span {{ font-size:.92rem; color:var(--mute); }}
.table-wrap {{ overflow-x:auto; border:1px solid var(--line); border-radius:14px; background:var(--card); }}
table {{ border-collapse:collapse; width:100%; min-width:620px; font-size:.95rem; }}
th,td {{ padding:10px 14px; text-align:right; border-bottom:1px solid var(--line); white-space:nowrap; }}
th[scope=row], thead th:first-child {{ text-align:left; color:var(--ink); font-weight:600; }}
thead th {{ color:var(--mute); font-weight:600; font-size:.82rem; background:var(--soft); }}
tbody tr:last-child th, tbody tr:last-child td {{ border-bottom:0; }}
.t {{ color:var(--mute); font-weight:400; font-size:.85em; }}
ul {{ padding-left:1.2em; }} li {{ margin:.3em 0; }}
a {{ color:var(--accent); text-underline-offset:2px; }}
.actions {{ display:flex; flex-wrap:wrap; gap:12px; align-items:center; margin-top:24px; }}
.btn {{ display:inline-block; background:var(--ink); color:var(--bg); text-decoration:none; padding:10px 18px; border-radius:999px; font-weight:600; }}
.btn.ghost {{ background:transparent; color:var(--ink); border:1px solid var(--line); }}
.note {{ color:var(--mute); font-size:.95rem; }}
code {{ background:var(--soft); padding:.1em .35em; border-radius:6px; font-size:.92em; }}
footer {{ margin-top:56px; color:var(--mute); font-size:.9rem; border-top:1px solid var(--line); padding-top:18px; }}
</style>
</head>
<body>
<main>
<p class="kicker">Machine learning · honest evaluation</p>
<h1>Leakage Lab</h1>
<p class="lede">In 2024 I built a stock price predictor whose errors looked tiny. Re-running its exact setup gives an R² of {min(leaky):.4f} to {max(leaky):.4f}. It was not predicting anything. This page shows why, and what an honest forecast looks like.</p>

<div class="stats">
  <div class="stat"><b>{min(leaky):.4f}–{max(leaky):.4f}</b><span>R² of the 2024 setup, on ten stocks</span></div>
  <div class="stat"><b>{min(naive):.3f}–{max(naive):.3f}</b><span>R² of “today = yesterday”, which forecasts nothing</span></div>
  <div class="stat"><b>{pct(best)}</b><span>best honest model’s error vs “no change” (lower is better)</span></div>
</div>

<h2>The trap</h2>
<ul>
  <li>The 2024 model predicted each day’s <strong>closing</strong> price from that <strong>same day’s</strong> open, high and low. The high and low are known only once the day is over, and the close always sits between them.</li>
  <li>It used a shuffled train/test split, so it trained on days after the ones it was tested on.</li>
  <li>On price levels a high R² is almost free: prices are always close to yesterday’s.</li>
</ul>

<h2>An honest test</h2>
<p>Each model predicts <strong>tomorrow’s return</strong> from what was known at today’s close (recent returns, 20-day volatility and momentum). It is trained on the past, tested on the next month, then refitted (walk-forward validation), over about {days:,} trading days per stock. The table shows each model’s forecast error compared with “no change”.</p>
<div class="table-wrap" role="region" aria-label="Results table (scrolls sideways on small screens)" tabindex="0">
<table>
<caption class="note" style="text-align:left;padding:10px 14px">Error vs “no change” (RMSE of next-day returns). “same” = within 0.05%. Data: Yahoo Finance daily prices, {html.escape(window)}.</caption>
<thead><tr><th scope="col">Stock</th><th scope="col">2024 setup R²</th><th scope="col">Historical mean</th><th scope="col">Linear model</th><th scope="col">Gradient boosting</th></tr></thead>
<tbody>
{body_rows}
</tbody>
</table>
</div>
<p><strong>What this says:</strong> no model beats “no change” by a meaningful margin. That is the expected, honest result for daily returns of large, heavily traded stocks. A test in the repository fails on the 2024 setup and passes on the new pipeline, so the leak cannot come back unnoticed.</p>

<div class="actions">
  {app_link}
  <a class="btn ghost" href="{REPO}">Code, tests and method</a>
</div>

<footer>Built by <a href="https://aayushmodi18.netlify.app/">Aayush Modi</a>. Educational only; nothing here is financial advice. Numbers generated from <code>results/summary.csv</code>.</footer>
</main>
</body>
</html>
"""


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(build(), encoding="utf-8", newline="\n")
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
