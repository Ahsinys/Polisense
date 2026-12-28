"""US-01 / POLI-9: store petrol prices and work out monthly averages.

A price stays in force from its effective date until the next one, so the
monthly average is weighted by the number of days each price was in force.
"""
from __future__ import annotations

import math
import sqlite3
from calendar import monthrange
from datetime import date


def init_petrol_table(conn: sqlite3.Connection) -> None:
    """Create the petrol_prices table if it does not exist."""
    conn.execute(
        """CREATE TABLE IF NOT EXISTS petrol_prices (
               effective_date TEXT PRIMARY KEY,
               price          REAL NOT NULL CHECK (price > 0),
               source_ref     TEXT NOT NULL
           )"""
    )
    conn.commit()


def save_petrol_price(conn: sqlite3.Connection, record: dict) -> None:
    """Save one price. record keys: effective_date (YYYY-MM-DD), price, source_ref.

    Saving a date that already exists updates it, so the import can be run again.
    Raises ValueError when the date, price or source is missing or invalid.
    """
    try:
        effective = date.fromisoformat(record.get("effective_date") or "")
    except ValueError:
        raise ValueError("effective date must be a real date (YYYY-MM-DD)") from None

    price = record.get("price")
    if price is None:
        raise ValueError("price is missing")
    if not math.isfinite(price) or price <= 0:
        raise ValueError("price must be a positive number")

    source_ref = (record.get("source_ref") or "").strip()
    if not source_ref:
        raise ValueError("source is missing")

    with conn:
        conn.execute(
            "INSERT OR REPLACE INTO petrol_prices (effective_date, price, source_ref) "
            "VALUES (?, ?, ?)",
            (effective.isoformat(), float(price), source_ref),
        )


def load_prices(conn: sqlite3.Connection) -> list[tuple[date, float]]:
    """All saved prices as (effective_date, price), oldest first."""
    rows = conn.execute(
        "SELECT effective_date, price FROM petrol_prices ORDER BY effective_date"
    )
    return [(date.fromisoformat(d), p) for d, p in rows]


def monthly_average(prices: list[tuple[date, float]], year: int, month: int) -> float:
    """Day-weighted average price for one month, rounded to 2 decimals.

    Days before the first known price are left out. Raises ValueError if no
    price was in force on any day of the month.
    """
    ordered = sorted(prices)
    in_force, index, daily = None, 0, []
    for day_number in range(1, monthrange(year, month)[1] + 1):
        day = date(year, month, day_number)
        while index < len(ordered) and ordered[index][0] <= day:
            in_force = ordered[index][1]
            index += 1
        if in_force is not None:
            daily.append(in_force)
    if not daily:
        raise ValueError(f"no petrol price for {year}-{month:02d}")
    return round(sum(daily) / len(daily), 2)
