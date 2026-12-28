import sqlite3
from datetime import date

import pytest

from backend.petrol_prices import (
    DataNotFound, fill_end_dates, init_petrol_table, load_prices, monthly_average,
    monthly_change_percent, price_before, save_petrol_price,
)


@pytest.fixture
def conn():
    c = sqlite3.connect(":memory:")
    init_petrol_table(c)
    yield c
    c.close()


# ---- save_petrol_price -------------------------------------------------
def test_valid_records_are_stored(conn):
    save_petrol_price(conn, {"effective_date": "2022-06-01", "price": 150})
    save_petrol_price(conn, {"effective_date": "2022-06-16", "price": 180})
    assert load_prices(conn) == [(date(2022, 6, 1), 150.0), (date(2022, 6, 16), 180.0)]


@pytest.mark.parametrize("record", [
    {"effective_date": "2022-06-01", "price": 0},
    {"effective_date": "2022-06-01", "price": -5},
    {"effective_date": "2022-06-01"},
    {"price": 150},
    {"effective_date": "", "price": 150},
    {"effective_date": "not-a-date", "price": 150},
])
def test_invalid_records_raise_and_store_nothing(conn, record):
    with pytest.raises(ValueError):
        save_petrol_price(conn, record)
    assert load_prices(conn) == []


def test_duplicate_effective_date_rejected(conn):
    save_petrol_price(conn, {"effective_date": "2022-06-01", "price": 150})
    with pytest.raises(ValueError):
        save_petrol_price(conn, {"effective_date": "2022-06-01", "price": 160})
    assert len(load_prices(conn)) == 1


# ---- monthly_average ---------------------------------------------------
def test_monthly_average_is_day_weighted():
    prices = [(date(2022, 6, 1), 150.0), (date(2022, 6, 11), 180.0)]
    assert monthly_average(prices, 2022, 6) == 170.0  # 10 days x150 + 20 days x180 over 30


def test_single_price_gives_that_price():
    assert monthly_average([(date(2022, 1, 1), 200.0)], 2022, 3) == 200.0


def test_month_before_first_price_raises():
    with pytest.raises(DataNotFound):
        monthly_average([(date(2022, 6, 1), 150.0)], 2022, 5)


def test_empty_prices_raise():
    with pytest.raises(DataNotFound):
        monthly_average([], 2022, 6)


def test_monthly_change_percent():
    prices = [(date(2022, 5, 1), 100.0), (date(2022, 6, 1), 110.0)]
    assert monthly_change_percent(prices, 2022, 6) == 10.0


# ---- price_before ------------------------------------------------------
PRICES = [(date(2022, 6, 1), 150.0), (date(2022, 6, 16), 180.0), (date(2022, 7, 1), 200.0)]


def test_price_before_returns_previous_period_price():
    assert price_before(PRICES, date(2022, 6, 16)) == 150.0
    assert price_before(PRICES, date(2022, 7, 1)) == 180.0


def test_price_before_first_date_raises():
    with pytest.raises(DataNotFound):
        price_before(PRICES, date(2022, 6, 1))


def test_price_before_date_earlier_than_all_data_raises():
    with pytest.raises(DataNotFound):
        price_before(PRICES, date(2020, 1, 1))


# ---- extra checks ------------------------------------------------------
def test_end_date_is_day_before_next_price(conn):
    save_petrol_price(conn, {"effective_date": "2022-06-01", "price": 150})
    save_petrol_price(conn, {"effective_date": "2022-06-16", "price": 180})
    fill_end_dates(conn)
    ends = conn.execute("SELECT end_date FROM petrol_prices ORDER BY effective_date").fetchall()
    assert ends == [("2022-06-15",), (None,)]


def test_not_a_number_price_is_rejected(conn):
    with pytest.raises(ValueError):
        save_petrol_price(conn, {"effective_date": "2022-06-01", "price": float("nan")})
