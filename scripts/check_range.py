"""How often does the range on the Predict page hold? Writes results/range.csv.

    PYTHONPATH=src python scripts/check_range.py

The range should hold on 80% of days, in calm and in rough markets. Its setting was chosen on
2018 to 2021. The years after that were not used to choose it, so they are the fair test.
"""

from pathlib import Path

import pandas as pd

from leakagelab.data import TICKERS, load_prices
from leakagelab.evaluate import walk_forward_forecasts
from leakagelab.models import LinearLagged
from leakagelab.predict import recent_moves, usual_miss

OUT = Path(__file__).resolve().parents[1] / "results" / "range.csv"
PERIODS = {"chosen on 2018-2021": ("2018", "2021"), "checked on 2022-2025": ("2022", "2025")}


def checked_days(prices: pd.DataFrame, power: float) -> pd.DataFrame:
    past = walk_forward_forecasts(prices, models=[LinearLagged()])[0]
    miss = pd.Series(abs(past.actual - past.predicted), index=past.dates)
    moves = recent_moves(prices["Close"])
    width = usual_miss(miss, moves, power)
    # Rough = among the 20% of days with the largest recent moves in the year before. Calm = the smallest 20%.
    rank = moves.reindex(miss.index).rolling(250, min_periods=100).rank(pct=True)
    return pd.DataFrame({"width": width, "held": miss <= width, "rank": rank}).dropna()


def main() -> None:
    prices = [load_prices(t) for t in TICKERS]
    rows = []
    for power in (0, 0.25, 0.5, 0.75, 1):
        tables = [checked_days(p, power) for p in prices]
        for period, (first, last) in PERIODS.items():
            d = pd.concat([t.loc[first:last] for t in tables])
            rows.append(
                {
                    "period": period,
                    "power": power,
                    "days": len(d),
                    "held_all": d["held"].mean(),
                    "held_rough": d["held"][d["rank"] > 0.8].mean(),
                    "held_calm": d["held"][d["rank"] <= 0.2].mean(),
                    "average_width_pct": d["width"].mean() * 100,
                }
            )
    table = pd.DataFrame(rows).sort_values(["period", "power"], ascending=[False, True])
    table.to_csv(OUT, index=False, float_format="%.3f")
    print(table.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
