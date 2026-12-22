"""US-02 / POLI-10: load and check the PoliSense data files.

Rules (SRS v1.1, Section 5.3, US-02):
  * month-on-month % change for each price-index series
  * flag the base-year change (2019-07) so it is never treated as a price movement
  * flag missing months; fewer than 95% of months present = data-quality failure
  * HIES baselines are stored with survey year and unit
  * report honestly how many petrol prices are real OGRA notices and how many are estimates
"""
from __future__ import annotations

import pandas as pd


def compute_pct_change(df: pd.DataFrame) -> pd.DataFrame:
    """Add pct_change (month-on-month, %, 2 decimals) and rebased (bool).

    df columns: month (YYYY-MM string), index_value, optional base_year.
    A row where base_year differs from the previous row is flagged rebased=True
    and gets no pct_change (a new base is not a price movement).
    """
    required = {"month", "index_value"}
    if not required.issubset(df.columns):
        raise ValueError(f"missing columns: {sorted(required - set(df.columns))}")
    out = df.sort_values("month").reset_index(drop=True).copy()
    out["pct_change"] = (out["index_value"].pct_change() * 100).round(2)
    if "base_year" in out.columns:
        out["rebased"] = out["base_year"].ne(out["base_year"].shift()) & out["base_year"].shift().notna()
    else:
        out["rebased"] = False
    out.loc[out["rebased"], "pct_change"] = float("nan")
    return out


def find_missing_months(months: list[str], start: str, end: str) -> list[str]:
    """Months between start and end (inclusive, 'YYYY-MM') that are not in `months`."""
    expected = pd.period_range(start=start, end=end, freq="M").astype(str)
    return [m for m in expected if m not in set(months)]


def data_quality(months: list[str], start: str, end: str, threshold: float = 0.95) -> dict:
    """Coverage report. ok is False when fewer than `threshold` of months are present."""
    expected = len(pd.period_range(start=start, end=end, freq="M"))
    missing = find_missing_months(months, start, end)
    coverage = (expected - len(missing)) / expected
    return {
        "expected_months": expected,
        "present_months": expected - len(missing),
        "missing_months": missing,
        "coverage": round(coverage, 4),
        "ok": coverage >= threshold,
    }


def load_cpi_file(path: str) -> pd.DataFrame:
    """Read a CLEAN csv (columns: month, index_value[, base_year]) and add % change."""
    try:
        df = pd.read_csv(path)
    except FileNotFoundError:
        raise
    return compute_pct_change(df)


def load_hies_value(path: str, row_label: str, value_col: int, sheet=0) -> float:
    """Find the row whose first cell contains `row_label` (case-insensitive) in an
    Excel table and return the number in column `value_col` (0-based).

    Example: load_hies_value('data/raw/hies_table16.xls', 'Transport', 3)
    Look at the real HIES file first to pick the right label and column.
    """
    df = pd.read_excel(path, sheet_name=sheet, header=None)
    first = df.iloc[:, 0].astype(str).str.strip().str.lower()
    hits = df[first.str.contains(row_label.strip().lower(), regex=False)]
    if hits.empty:
        raise ValueError(f"row {row_label!r} not found in {path}")
    value = hits.iloc[0, value_col]
    if pd.isna(value):
        raise ValueError(f"no value for {row_label!r} in column {value_col}")
    return float(value)


# ======================================================================
# Loaders for the real PoliSense data files (data/raw and data/processed)
# ======================================================================

def load_cpi_monthly(path: str) -> pd.DataFrame:
    """Urban CPI levels (cpi_monthly_final.csv) plus month-on-month % changes.

    * pct_<series> = month-on-month % change, 2 decimals
    * the base-year change (rebase_break = True, 2019-07) gets NO % change, because a
      new base is not a price movement
    * usable = True for months where all three % changes exist on the current base
    """
    df = pd.read_csv(path, parse_dates=["month"])
    needed = {"month", "rebase_break", "cpi_general", "cpi_food", "cpi_transport"}
    if not needed.issubset(df.columns):
        raise ValueError(f"missing columns: {sorted(needed - set(df.columns))}")
    df = df.sort_values("month").reset_index(drop=True)
    df["rebase_break"] = df["rebase_break"].astype(bool)
    for name in ("general", "food", "transport"):
        pct = (df[f"cpi_{name}"].pct_change() * 100).round(2)
        pct[df["rebase_break"]] = float("nan")
        df[f"pct_{name}"] = pct
    segment = df["rebase_break"].cumsum()
    df["usable"] = (segment == segment.max()) & df[["pct_general", "pct_food", "pct_transport"]].notna().all(axis=1)
    return df


def load_petrol_prices(path: str) -> pd.DataFrame:
    """Petrol (MS) price notifications: one row per effective date."""
    df = pd.read_csv(path, parse_dates=["effective_date"])
    needed = {"effective_date", "ms_price", "source"}
    if not needed.issubset(df.columns):
        raise ValueError(f"missing columns: {sorted(needed - set(df.columns))}")
    if df["effective_date"].duplicated().any():
        raise ValueError("duplicate effective dates")
    return df.sort_values("effective_date").reset_index(drop=True)


def petrol_source_summary(df: pd.DataFrame) -> dict:
    """How many price dates are real OGRA notices and how many are estimates."""
    counts = df["source"].value_counts().to_dict()
    total = len(df)
    actual = counts.get("ogra_actual", 0)
    return {
        "dates": total,
        "ogra_actual": actual,
        "estimated": counts.get("estimated_from_attock", 0),
        "share_actual": round(actual / total, 3),
        "first_actual": str(df.loc[df["source"] == "ogra_actual", "effective_date"].min().date()),
        "first_date": str(df["effective_date"].min().date()),
        "last_date": str(df["effective_date"].max().date()),
    }


def load_training_monthly(path: str) -> pd.DataFrame:
    """The monthly modelling table (88 months) with its chronological train/test split."""
    df = pd.read_csv(path, parse_dates=["month"])
    if not df["month"].is_monotonic_increasing or df["month"].duplicated().any():
        raise ValueError("months must be unique and in order")
    if set(df["split"]) - {"train", "test"}:
        raise ValueError("split must be 'train' or 'test'")
    last_train = df.loc[df["split"] == "train", "month"].max()
    first_test = df.loc[df["split"] == "test", "month"].min()
    if last_train >= first_test:
        raise ValueError("test months must all come after training months")
    return df


def load_hies_urban(path: str) -> dict:
    """HIES 2024-25 urban household baselines (Rs per household per month), Total row."""
    df = pd.read_csv(path)
    row = df[df["quintile"] == "Total"]
    if row.empty:
        raise ValueError("no 'Total' row in HIES baselines")
    r = row.iloc[0]
    return {
        "survey": "PBS HIES 2024-25", "area": "Pakistan urban", "unit": "Rs per household per month",
        "food_rs": round(float(r["food_rs"]), 2),
        "transport_rs": round(float(r["transport_rs"]), 2),
        "receipts_rs": round(float(r["receipts_rs"]), 2),
        "expenditure_rs": round(float(r["expenditure_rs"]), 2),
    }
