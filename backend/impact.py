"""US-05 / POLI-13: rupee impact and 80% range (SRS v1.1, 3.2.4).

impact_k = expense_k * (petrol change % / 100) * beta_k
range    = beta +/- 1.28 * standard error.  Round to rupees only at the end.
"""
from __future__ import annotations

import math

Z80 = 1.28
MIN_CHANGE, MAX_CHANGE = -20, 50


def _number(value, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{field} must be a number")
    return float(value)


def validate(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise ValueError("body must be a JSON object")
    expenses = payload.get("expenses") or {}
    if not isinstance(expenses, dict):
        raise ValueError("expenses must be an object")
    pct = _number(payload.get("petrol_change_pct"), "petrol_change_pct")
    income = _number(payload.get("income"), "income")
    transport = _number(expenses.get("transport"), "transport")
    food = _number(expenses.get("food"), "food")
    if not MIN_CHANGE <= pct <= MAX_CHANGE:
        raise ValueError(f"petrol_change_pct must be between {MIN_CHANGE} and {MAX_CHANGE}")
    if income <= 0:
        raise ValueError("income must be greater than 0")
    if transport < 0:
        raise ValueError("transport must be 0 or more")
    if food < 0:
        raise ValueError("food must be 0 or more")
    return {"pct": pct, "income": income, "expenses": {"transport": transport, "food": food}}


def impact_range(expense: float, pct: float, beta: float, se: float) -> tuple[float, float]:
    ends = [expense * pct / 100 * (beta + s * Z80 * se) for s in (-1, 1)]
    return min(ends), max(ends)


def predict_impact(expenses: dict, pct: float, model: dict) -> dict:
    """A category on acceptance path C gets NO point estimate (SRS Table 15)."""
    categories, total, low, high, left_out = {}, 0.0, 0.0, 0.0, []
    for name, expense in expenses.items():
        c = model["categories"][name]
        if c["path"] == "C":
            left_out.append(name)
            categories[name] = {"impact_rs": None, "range_rs": None, "confidence": "C"}
            continue
        value = expense * pct / 100 * c["beta"]
        lo, hi = impact_range(expense, pct, c["beta"], c["std_err"])
        total, low, high = total + value, low + lo, high + hi
        categories[name] = {"impact_rs": round(value), "range_rs": [round(lo), round(hi)],
                            "confidence": c["path"], "lag_months": c["lag"]}
    none_estimated = len(left_out) == len(expenses)
    return {
        "categories": categories,
        "total_rs": None if none_estimated else round(total),
        "total_range_rs": None if none_estimated else [round(low), round(high)],
        "not_estimated": left_out,
        "out_of_range": abs(pct) > model["max_abs_petrol_change"],
        "model_version": model["version"],
        "data_up_to": model["data_to"],
        "note": model["note"],
    }
