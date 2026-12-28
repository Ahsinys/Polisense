"""US-01 / POLI-9: store OGRA petrol prices and derive monthly figures.

Rules (SRS v1.1, Section 5.3, US-01):
  * store product, price (Rs/litre), effective date, end date, source reference
  * reject a missing date or a price <= 0; reject a duplicate effective date
  * monthly average price is DAY-WEIGHTED
  * month-on-month % change = (avg - prev avg) / prev avg * 100, 2 decimals
  * price_before(date) = price in force immediately before an effective date
"""
from __future__ import annotations

import calendar
import math
import sqlite3
from datetime import date, datetime

SCHEMA = """
CREATE TABLE IF NOT EXISTS petrol_prices (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    product        TEXT    NOT NULL DEFAULT 'petrol',
    price          REAL    NOT NULL CHECK (price > 0),
    effective_date TEXT    NOT NULL UNIQUE,
    end_date       TEXT,
    source_ref     TEXT
);
"""


class DataNotFound(Exception):
    """Raised when no price is available for the requested date or month."""


def init_petrol_table(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)
    conn.commit()


def _to_date(value) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if not value:
        raise ValueError("effective_date is required")
    try:
        return date.fromisoformat(str(value))
    except ValueError as exc:
        raise ValueError(f"invalid date: {value!r}") from exc


def save_petrol_price(conn: sqlite3.Connection, record: dict) -> int:
    """Validate and store one OGRA notification. Returns the new row id."""
    eff = _to_date(record.get("effective_date"))
    price = record.get("price")
    if price is None or not isinstance(price, (int, float)) \
            or not math.isfinite(price) or price <= 0:
        raise ValueError("price must be a number greater than 0")
    try:
        cur = conn.execute(
            "INSERT INTO petrol_prices (product, price, effective_date, end_date, source_ref)"
            " VALUES (?, ?, ?, ?, ?)",
            (
                record.get("product", "petrol"),
                float(price),
                eff.isoformat(),
                record.get("end_date"),
                record.get("source_ref"),
            ),
        )
    except sqlite3.IntegrityError as exc:
        raise ValueError(f"a price with effective date {eff} already exists") from exc
    conn.commit()
    return cur.lastrowid


def fill_end_dates(conn: sqlite3.Connection) -> None:
    """Set each price's end_date to the day before the next one. The latest stays open."""
    conn.execute(
        "UPDATE petrol_prices SET end_date = ("
        " SELECT date(MIN(n.effective_date), '-1 day') FROM petrol_prices AS n"
        " WHERE n.effective_date > petrol_prices.effective_date)"
    )
    conn.commit()


def load_prices(conn: sqlite3.Connection) -> list[tuple[date, float]]:
    """All stored prices as (effective_date, price), oldest first."""
    rows = conn.execute(
        "SELECT effective_date, price FROM petrol_prices ORDER BY effective_date"
    ).fetchall()
    return [(date.fromisoformat(r[0]), r[1]) for r in rows]


def monthly_average(prices: list[tuple[date, float]], year: int, month: int) -> float:
    """Day-weighted average price for one calendar month.

    `prices` is a list of (effective_date, price). A price stays in force until
    the next effective date. Days before the first known price are not counted.
    """
    if not prices:
        raise DataNotFound("no prices loaded")
    prices = sorted(prices)
    days_in_month = calendar.monthrange(year, month)[1]
    total, counted = 0.0, 0
    for day in range(1, days_in_month + 1):
        d = date(year, month, day)
        in_force = [p for eff, p in prices if eff <= d]
        if in_force:
            total += in_force[-1]
            counted += 1
    if counted == 0:
        raise DataNotFound(f"no price in force during {year}-{month:02d}")
    return round(total / counted, 2)


def monthly_change_percent(prices: list[tuple[date, float]], year: int, month: int) -> float:
    """Month-on-month % change of the monthly average (2 decimals)."""
    prev_year, prev_month = (year - 1, 12) if month == 1 else (year, month - 1)
    current = monthly_average(prices, year, month)
    previous = monthly_average(prices, prev_year, prev_month)
    return round((current - previous) / previous * 100, 2)


def price_before(prices: list[tuple[date, float]], effective: date) -> float:
    """Price in force immediately before `effective` (the previous period's price)."""
    earlier = [(eff, p) for eff, p in sorted(prices) if eff < effective]
    if not earlier:
        raise DataNotFound(f"no price before {effective}")
    return earlier[-1][1]
