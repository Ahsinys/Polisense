from datetime import date

import pandas as pd
import pytest

from backend.ml.dataset import build_monthly_dataset


def cpi_frame(n=24):
    m = pd.date_range("2024-01-01", periods=n, freq="MS")
    return pd.DataFrame({"month": m, "cpi_transport": 100.0, "cpi_food": 100.0,
                         "pct_transport": 1.0, "pct_food": 2.0, "pct_general": 1.5, "usable": True})


PRICES = [(date(2024, 1, 1), 100.0), (date(2024, 6, 16), 130.0)]


def test_one_row_per_month():
    data, _ = build_monthly_dataset(PRICES, cpi_frame(), lag=1)
    assert data["month"].is_unique
    assert set(data["selected_lag"]) == {1}


def test_two_prices_in_a_month_are_day_weighted():
    data, _ = build_monthly_dataset(PRICES, cpi_frame())
    june = data[data["month"] == "2024-06-01"].iloc[0]
    assert june["petrol_price_avg"] == 115.0   # 15 days at 100, 15 at 130
    assert june["petrol_price_changes"] == 1


def test_missing_cpi_month_is_dropped_and_listed():
    cpi = cpi_frame()
    cpi = cpi[cpi["month"] != "2024-08-01"]
    data, dropped = build_monthly_dataset(PRICES, cpi)
    assert pd.Timestamp("2024-08-01") not in set(data["month"])
    assert pd.Timestamp("2024-08-01") in set(dropped["month"])


def test_negative_lag_rejected():
    with pytest.raises(ValueError):
        build_monthly_dataset(PRICES, cpi_frame(), lag=-1)


def test_test_months_come_last():
    data, _ = build_monthly_dataset(PRICES, cpi_frame())
    assert data[data["split"] == "train"]["month"].max() < data[data["split"] == "test"]["month"].min()


def test_no_prices_is_rejected():
    with pytest.raises(ValueError):
        build_monthly_dataset([], cpi_frame())


def test_lag1_is_previous_months_change():
    data, _ = build_monthly_dataset(PRICES, cpi_frame())
    assert list(data["petrol_pct_lag1"][1:]) == list(data["petrol_pct_lag0"][:-1])
