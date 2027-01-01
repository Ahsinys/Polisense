"""US-12 / POLI-20: GET /api/defaults - HIES 2024-25 urban averages.

Only sends public averages. User income and expenses are never sent to the server.
"""
from pathlib import Path

from flask import Blueprint, jsonify

from data.loaders import load_hies_urban

defaults_bp = Blueprint("defaults", __name__)
HIES = Path(__file__).resolve().parents[1] / "data" / "raw" / "hies_urban_baselines.csv"


@defaults_bp.get("/api/defaults")
def defaults():
    return jsonify(load_hies_urban(HIES))
