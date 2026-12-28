"""US-01 acceptance check: 5 months, code result against a separate days x price sum.

Run from the repo root:   python -m data.check_months
"""
import csv
from datetime import date, timedelta

from backend.petrol_prices import monthly_average
from data.import_ogra import CSV_PATH

PERIODS_PATH = "data/raw/ogra_price_periods.csv"
MONTHS = [(2020, 5), (2022, 5), (2022, 6), (2023, 1), (2026, 4)]


def read(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def main() -> None:
    prices = [(date.fromisoformat(r["effective_date"]), float(r["ms_price"]))
              for r in read(CSV_PATH) if r["ms_price"].strip()]
    periods = read(PERIODS_PATH)

    for year, month in MONTHS:
        first = date(year, month, 1)
        last = date(year + month // 12, month % 12 + 1, 1) - timedelta(days=1)
        total, days = 0.0, 0
        print(f"\n{year}-{month:02d}")
        for p in periods:
            start = max(first, date.fromisoformat(p["period_start"]))
            end = min(last, date.fromisoformat(p["period_end"]) if p["period_end"] else last)
            if start > end or not p["ms_price"].strip():
                continue
            n, price = (end - start).days + 1, float(p["ms_price"])
            print(f"  {start} to {end}: {n:>2} days x {price}")
            total += n * price
            days += n
        by_hand = round(total / days, 2)
        by_code = monthly_average(prices, year, month)
        verdict = "MATCH" if abs(by_hand - by_code) < 0.011 else "DIFFERENT"
        print(f"  sum {total:.2f} / {days} days = {by_hand}   code = {by_code}   {verdict}")


if __name__ == "__main__":
    main()
