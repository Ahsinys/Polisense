"""US-01 / POLI-9: import the compiled petrol price CSV into the database.

Run from the repo root:   python -m data.import_ogra
"""
import csv
import os
import sqlite3

from backend.petrol_prices import fill_end_dates, init_petrol_table, save_petrol_price

CSV_PATH = "data/raw/ogra_petrol_prices_final.csv"


def row_to_record(row: dict) -> dict:
    """Turn one CSV row into the record that save_petrol_price() expects."""
    text = (row.get("ms_price") or "").strip()
    return {
        "effective_date": (row.get("effective_date") or "").strip(),
        "price": float(text) if text else None,
        # keep the source type, so an estimate is never mistaken for an OGRA notice
        "source_ref": f"{row.get('source', '')}: {row.get('source_file', '')}",
    }


def import_csv(conn: sqlite3.Connection, path: str) -> tuple[int, list[str]]:
    """Save every valid row. Returns (number saved, list of rejection messages)."""
    saved, rejected = 0, []
    with open(path, newline="", encoding="utf-8-sig") as f:
        for line_no, row in enumerate(csv.DictReader(f), start=2):
            try:
                save_petrol_price(conn, row_to_record(row))
                saved += 1
            except ValueError as exc:
                rejected.append(f"line {line_no} ({row.get('effective_date')}): {exc}")
    fill_end_dates(conn)
    return saved, rejected


def main() -> None:
    conn = sqlite3.connect(os.environ.get("POLISENSE_DB", "polisense.sqlite3"))
    init_petrol_table(conn)
    saved, rejected = import_csv(conn, CSV_PATH)
    conn.close()
    print(f"Saved: {saved}   Rejected: {len(rejected)}")
    for message in rejected:
        print("  REJECTED", message)


if __name__ == "__main__":
    main()
