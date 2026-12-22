import pandas as pd
import pytest

from data.loaders import (
    compute_pct_change, data_quality, find_missing_months, load_cpi_file, load_hies_value,
)


def test_pct_change_is_month_on_month():
    df = pd.DataFrame({"month": ["2022-01", "2022-02", "2022-03"], "index_value": [100, 110, 99]})
    out = compute_pct_change(df)
    assert out["pct_change"].iloc[1] == 10.0
    assert out["pct_change"].iloc[2] == -10.0
    assert pd.isna(out["pct_change"].iloc[0])


def test_rebasing_is_flagged_and_not_treated_as_movement():
    df = pd.DataFrame({
        "month": ["2022-01", "2022-02", "2022-03"],
        "index_value": [150, 152, 100],
        "base_year": [2015, 2015, 2025],
    })
    out = compute_pct_change(df)
    assert list(out["rebased"]) == [False, False, True]
    assert pd.isna(out["pct_change"].iloc[2])


def test_missing_columns_raise():
    with pytest.raises(ValueError):
        compute_pct_change(pd.DataFrame({"month": ["2022-01"]}))


def test_missing_months_are_found():
    assert find_missing_months(["2022-01", "2022-03"], "2022-01", "2022-04") == ["2022-02", "2022-04"]


def test_data_quality_fails_below_95_percent():
    months = [f"2022-{m:02d}" for m in range(1, 11)]  # 10 of 12
    report = data_quality(months, "2022-01", "2022-12")
    assert report["ok"] is False
    assert report["missing_months"] == ["2022-11", "2022-12"]


def test_data_quality_passes_when_complete():
    months = [f"2022-{m:02d}" for m in range(1, 13)]
    assert data_quality(months, "2022-01", "2022-12")["ok"] is True


def test_load_cpi_file_reads_csv(tmp_path):
    f = tmp_path / "cpi.csv"
    f.write_text("month,index_value\n2022-01,100\n2022-02,105\n")
    out = load_cpi_file(str(f))
    assert out["pct_change"].iloc[1] == 5.0


def test_load_cpi_file_missing_file_raises():
    with pytest.raises(FileNotFoundError):
        load_cpi_file("does_not_exist.csv")


def test_load_hies_value_finds_row(tmp_path):
    f = tmp_path / "t16.xlsx"
    pd.DataFrame([["Food", 30340, 1], ["Transport", 5826, 2]]).to_excel(f, header=False, index=False)
    assert load_hies_value(str(f), "transport", 1) == 5826.0


def test_load_hies_value_missing_row_raises(tmp_path):
    f = tmp_path / "t16.xlsx"
    pd.DataFrame([["Food", 30340]]).to_excel(f, header=False, index=False)
    with pytest.raises(ValueError):
        load_hies_value(str(f), "Transport", 1)
