import sqlite3
from datetime import date

import pytest

from backend.petrol_prices import (
    init_petrol_table, load_prices, monthly_average, save_petrol_price,
)

GOOD = {"effective_date": "2022-06-01", "price": 150.0, "source_ref": "ogra_actual: a.pdf"}


@pytest.fixture
def conn():
    connection = sqlite3.connect(":memory:")
    init_petrol_table(connection)
    yield connection
    connection.close()


def test_average_is_weighted_by_days():
    prices = [(date(2022, 6, 1), 100.0), (date(2022, 6, 16), 200.0)]
    assert monthly_average(prices, 2022, 6) == 150.0


def test_earlier_price_carries_into_the_month():
    prices = [(date(2022, 5, 20), 100.0), (date(2022, 6, 21), 130.0)]
    assert monthly_average(prices, 2022, 6) == 110.0


def test_month_before_first_price_raises():
    with pytest.raises(ValueError):
        monthly_average([(date(2022, 6, 1), 100.0)], 2022, 5)


@pytest.mark.parametrize("change", [
    {"price": None}, {"price": 0}, {"price": -5.0}, {"price": float("nan")},
    {"effective_date": ""}, {"effective_date": "2022-13-01"}, {"source_ref": ""},
])
def test_invalid_record_is_rejected(conn, change):
    with pytest.raises(ValueError):
        save_petrol_price(conn, {**GOOD, **change})
    assert load_prices(conn) == []


def test_saving_same_date_again_does_not_duplicate(conn):
    save_petrol_price(conn, GOOD)
    save_petrol_price(conn, {**GOOD, "price": 151.0})
    assert load_prices(conn) == [(date(2022, 6, 1), 151.0)]
