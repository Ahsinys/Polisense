"""Saved model versions (design spec 5.3: model_version + model_coefficient).

Exactly one version is active. Set POLISENSE_MODEL_VERSION to restore an older one.
"""
from __future__ import annotations

import json
import os
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS model_version (
    id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT NOT NULL,
    data_from TEXT, data_to TEXT, meta TEXT NOT NULL, is_active INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS model_coefficient (
    model_version_id INTEGER NOT NULL REFERENCES model_version(id), category TEXT NOT NULL,
    alpha REAL, beta REAL, std_err REAL, lag INTEGER, path TEXT, metrics TEXT NOT NULL,
    PRIMARY KEY (model_version_id, category));
"""


def save_model(db: str, report: dict) -> int:
    with sqlite3.connect(db) as conn:
        conn.executescript(SCHEMA)
        conn.execute("UPDATE model_version SET is_active = 0")
        meta = {k: v for k, v in report.items() if k != "categories"}
        vid = conn.execute(
            "INSERT INTO model_version (created_at, data_from, data_to, meta, is_active)"
            " VALUES (datetime('now'), ?, ?, ?, 1)",
            (report["data_from"], report["data_to"], json.dumps(meta))).lastrowid
        for name, c in report["categories"].items():
            conn.execute("INSERT INTO model_coefficient VALUES (?,?,?,?,?,?,?,?)",
                         (vid, name, c["alpha"], c["beta"], c["std_err"], c["lag"], c["path"],
                          json.dumps(c)))
    return vid


def load_active_model(db: str) -> dict | None:
    """The active (or configured) version as {version, ..., categories: {...}}."""
    wanted = os.environ.get("POLISENSE_MODEL_VERSION")
    with sqlite3.connect(db) as conn:
        conn.executescript(SCHEMA)
        where, args = ("id = ?", (int(wanted),)) if wanted else ("is_active = 1", ())
        row = conn.execute(f"SELECT id, meta FROM model_version WHERE {where}", args).fetchone()
        if row is None:
            return None
        cats = conn.execute("SELECT category, metrics FROM model_coefficient"
                            " WHERE model_version_id = ?", (row[0],)).fetchall()
    return {"version": row[0], **json.loads(row[1]),
            "categories": {n: json.loads(m) for n, m in cats}}
