"""US-03 / POLI-11: build the monthly modelling table (SRS v1.1, 3.2.1).

Run:  python -m backend.ml.dataset
One row per month. Petrol revisions inside a month are combined by the
day-weighted average. Rows with a missing lag or CPI value are dropped AND listed.
"""
from __future__ import annotations

import math
from pathlib import Path

import pandas as pd

from backend.petrol_prices import DataNotFound, monthly_average
from data.loaders import load_cpi_monthly, load_petrol_prices

LAGS = (0, 1, 2)
RAW = Path("data/raw")
OUT = Path("data/processed")


def petrol_monthly(prices: list, months: pd.DatetimeIndex) -> pd.DataFrame:
    """Day-weighted average price and number of price changes for each month."""
    rows = []
    for m in months:
        first_known = min(d for d, _ in prices)
        try:
            # a month that starts before the first known price is incomplete
            avg = monthly_average(prices, m.year, m.month) if m.date() >= first_known else float("nan")
        except DataNotFound:
            avg = float("nan")
        n = sum(1 for d, _ in prices if (d.year, d.month) == (m.year, m.month))
        rows.append({"month": m, "petrol_price_avg": avg, "petrol_price_changes": n})
    return pd.DataFrame(rows)


def build_monthly_dataset(prices: list, cpi: pd.DataFrame, lag: int | None = None,
                          usd: pd.DataFrame | None = None,
                          releases: pd.DataFrame | None = None):
    """Return (dataset, dropped).

    prices: [(date, price)]   cpi: output of load_cpi_monthly
    lag:    None keeps lags 0, 1 and 2; an int (0-2) is validated and recorded
            in `selected_lag`. The lag itself is CHOSEN in US-04 on training data.
    """
    if lag is not None and lag not in LAGS:
        raise ValueError("lag must be 0, 1 or 2")
    if not prices:
        raise ValueError("no petrol prices")
    cpi = cpi.sort_values("month")
    if cpi["month"].duplicated().any():
        raise ValueError("duplicate CPI month")

    months = pd.date_range(min(d for d, _ in prices).replace(day=1), cpi["month"].max(), freq="MS")
    df = petrol_monthly(prices, months)
    change = (df["petrol_price_avg"] / df["petrol_price_avg"].shift() - 1) * 100
    for k in LAGS:
        df[f"petrol_pct_lag{k}"] = change.shift(k).round(6)
    df["month_of_year"] = df["month"].dt.month

    keep = ["month", "cpi_transport", "cpi_food", "pct_transport", "pct_food", "pct_general", "usable"]
    df = df.merge(cpi[keep], on="month", how="left")

    if usd is not None:
        u = usd[["month", "usdpkr_pct_change"]].copy()
        u["month"] = pd.to_datetime(u["month"])
        df = df.merge(u, on="month", how="left")
    if releases is not None:
        r = releases[["month", "cpi_release_date"]].copy()
        r["month"] = pd.to_datetime(r["month"])
        df = df.merge(r, on="month", how="left")

    required = [f"petrol_pct_lag{k}" for k in LAGS] + ["pct_transport", "pct_food", "pct_general"]
    if usd is not None:
        required.append("usdpkr_pct_change")

    reasons = []
    for _, row in df.iterrows():
        why = [c for c in required if pd.isna(row[c])]
        if not why and not bool(row["usable"]):
            why = ["CPI not on the current base year"]
        reasons.append(", ".join(why))
    df["reason"] = reasons

    dropped = df.loc[df["reason"] != "", ["month", "reason"]].reset_index(drop=True)
    out = df[df["reason"] == ""].drop(columns=["reason", "usable"]).reset_index(drop=True)
    if out["month"].duplicated().any():
        raise ValueError("duplicate months in dataset")
    n_test = max(12, math.ceil(0.20 * len(out)))
    out["split"] = ["train"] * max(len(out) - n_test, 0) + ["test"] * min(n_test, len(out))
    if lag is not None:
        out["selected_lag"] = lag
    return out, dropped


def main() -> None:
    p = load_petrol_prices(RAW / "ogra_petrol_prices_final.csv")
    prices = [(d.date(), float(v)) for d, v in zip(p["effective_date"], p["ms_price"]) if pd.notna(v)]
    cpi = load_cpi_monthly(RAW / "cpi_monthly_final.csv")
    usd_path, rel_path = RAW / "usdpkr_monthly.csv", RAW / "cpi_release_dates.csv"
    usd = pd.read_csv(usd_path) if usd_path.exists() else None
    releases = pd.read_csv(rel_path) if rel_path.exists() else None

    data, dropped = build_monthly_dataset(prices, cpi, usd=usd, releases=releases)
    OUT.mkdir(parents=True, exist_ok=True)
    data.to_csv(OUT / "model_dataset.csv", index=False)
    dropped.to_csv(OUT / "model_dataset_dropped.csv", index=False)
    missing_release = data["cpi_release_date"].isna().sum() if "cpi_release_date" in data else len(data)
    print(f"months kept : {len(data)}  ({data['month'].min():%Y-%m} to {data['month'].max():%Y-%m})")
    print(f"train/test  : {(data['split'] == 'train').sum()} / {(data['split'] == 'test').sum()}")
    print(f"dropped     : {len(dropped)}  (see model_dataset_dropped.csv)")
    print(f"at least 60 months: {'YES' if len(data) >= 60 else 'NO'}")
    print(f"rows still without a PBS release date: {missing_release}")


if __name__ == "__main__":
    main()
