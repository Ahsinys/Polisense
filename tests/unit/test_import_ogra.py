import sqlite3

from backend.petrol_prices import init_petrol_table, load_prices
from data.import_ogra import import_csv

HEADER = "effective_date,ms_price,source,source_file\n"


def run(tmp_path, rows):
    path = tmp_path / "prices.csv"
    path.write_text(HEADER + rows, encoding="utf-8")
    conn = sqlite3.connect(":memory:")
    init_petrol_table(conn)
    saved, rejected = import_csv(conn, str(path))
    return conn, saved, rejected


def test_row_without_price_is_rejected_and_others_are_saved(tmp_path):
    conn, saved, rejected = run(
        tmp_path, "2022-06-01,150,ogra_actual,a.pdf\n2022-06-16,,none,\n")
    assert saved == 1
    assert len(rejected) == 1 and "2022-06-16" in rejected[0]
    assert len(load_prices(conn)) == 1


def test_source_type_is_recorded(tmp_path):
    conn, _, _ = run(tmp_path, "2022-06-01,150,estimated_from_attock,a.pdf\n")
    ref = conn.execute("SELECT source_ref FROM petrol_prices").fetchone()[0]
    assert ref == "estimated_from_attock: a.pdf"
