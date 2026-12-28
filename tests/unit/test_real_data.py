"""Tests on the REAL data files (data/raw, data/processed). They check our own numbers."""
import pandas as pd
import pytest

from data.inventory import build_inventory
from data.loaders import (
    load_cpi_monthly, load_hies_urban, load_petrol_prices, load_training_monthly, petrol_source_summary,
)

RAW, PROC = "data/raw", "data/processed"


def test_cpi_has_137_months_and_88_usable():
    cpi = load_cpi_monthly(f"{RAW}/cpi_monthly_final.csv")
    assert len(cpi) == 137
    assert cpi["usable"].sum() == 88
    assert cpi.loc[cpi["usable"], "month"].min() == pd.Timestamp("2019-08-01")


def test_rebase_month_has_no_pct_change():
    cpi = load_cpi_monthly(f"{RAW}/cpi_monthly_final.csv").set_index("month")
    assert bool(cpi.loc["2019-07-01", "rebase_break"]) is True
    assert pd.isna(cpi.loc["2019-07-01", "pct_transport"])
    assert cpi.loc["2019-08-01", "pct_transport"] == pytest.approx(1.86, abs=0.01)


def test_known_big_transport_move_june_2022():
    cpi = load_cpi_monthly(f"{RAW}/cpi_monthly_final.csv").set_index("month")
    assert cpi.loc["2022-06-01", "pct_transport"] == pytest.approx(23.51, abs=0.01)


def test_petrol_sources_are_reported_honestly():
    s = petrol_source_summary(load_petrol_prices(f"{RAW}/ogra_petrol_prices_final.csv"))
    assert s["dates"] == 275 and s["ogra_actual"] == 106 and s["estimated"] == 168
    assert s["first_actual"] == "2026-03-07"
    assert s["share_actual"] < 0.5      # most dates are estimates; the report must say so


def test_training_table_split_is_chronological():
    t = load_training_monthly(f"{PROC}/polisense_training_monthly.csv")
    assert len(t) == 88 and (t["split"] == "train").sum() == 70 and (t["split"] == "test").sum() == 18
    assert t.loc[t["split"] == "test", "month"].min() == pd.Timestamp("2025-06-01")


def test_training_targets_match_cpi():
    t = load_training_monthly(f"{PROC}/polisense_training_monthly.csv").set_index("month")
    cpi = load_cpi_monthly(f"{RAW}/cpi_monthly_final.csv").set_index("month")
    diff = (t["target_transport_pct"] - cpi.loc[t.index, "pct_transport"]).abs().max()
    assert diff < 0.01          # training file stores 6 decimals, loader rounds to 2


def test_hies_urban_baselines():
    h = load_hies_urban(f"{RAW}/hies_urban_baselines.csv")
    assert h["transport_rs"] == 5825.62 and h["food_rs"] == 30339.54 and h["receipts_rs"] == 96577.06


def test_bad_split_is_rejected(tmp_path):
    t = pd.read_csv(f"{PROC}/polisense_training_monthly.csv")
    t.loc[0, "split"] = "test"           # a test month before training months
    f = tmp_path / "bad.csv"
    t.to_csv(f, index=False)
    with pytest.raises(ValueError):
        load_training_monthly(str(f))


def test_inventory_has_four_sources():
    rows = build_inventory()
    assert len(rows) == 4 and all(r["coverage"] for r in rows)


def test_training_targets_have_no_missing_values():
    t = load_training_monthly(f"{PROC}/polisense_training_monthly.csv")
    assert t["target_food_pct"].notna().all()
    assert t["target_transport_pct"].notna().all()


def test_petrol_has_one_undated_price_and_all_others_positive():
    p = load_petrol_prices(f"{RAW}/ogra_petrol_prices_final.csv")
    assert p["effective_date"].is_unique
    missing = p[p["ms_price"].isna()]
    assert list(missing["effective_date"].dt.strftime("%Y-%m-%d")) == ["2026-08-11"]
    assert (p["ms_price"].dropna() > 0).all()
