import pytest

from backend.app import create_app
from backend.impact import impact_range, predict_impact, validate
from backend.ml.store import save_model

MODEL = {"version": 1, "data_to": "2026-11", "max_abs_petrol_change": 30, "note": "n",
         "categories": {"transport": {"beta": 0.72, "std_err": 0.10, "lag": 0, "path": "A", "alpha": 0},
                        "food": {"beta": 0.31, "std_err": 0.05, "lag": 1, "path": "B", "alpha": 0}}}
EXPENSES = {"transport": 5000, "food": 12000}
BODY = {"petrol_change_pct": 10, "income": 60000, "expenses": EXPENSES}


@pytest.mark.parametrize("pct,transport,food", [(10, 360, 372), (0, 0, 0), (-10, -360, -372)])
def test_impact(pct, transport, food):
    r = predict_impact(EXPENSES, pct, MODEL)
    assert r["categories"]["transport"]["impact_rs"] == transport
    assert r["categories"]["food"]["impact_rs"] == food


def test_range():
    assert [round(v) for v in impact_range(5000, 10, 0.72, 0.10)] == [296, 424]
    lo, hi = impact_range(5000, 10, 0.72, 0)
    assert lo == hi


@pytest.mark.parametrize("change", [{"petrol_change_pct": 80}, {"income": 0},
                                    {"expenses": {"transport": -1, "food": 1}},
                                    {"income": "abc"}])
def test_bad_input(change):
    with pytest.raises(ValueError):
        validate({**BODY, **change})


def test_path_c_has_no_point_estimate():
    model = {**MODEL, "categories": {**MODEL["categories"],
             "food": {**MODEL["categories"]["food"], "path": "C"}}}
    r = predict_impact(EXPENSES, 10, model)
    assert r["categories"]["food"]["impact_rs"] is None
    assert r["not_estimated"] == ["food"] and r["total_rs"] == 360


def test_api(tmp_path):
    db = str(tmp_path / "t.db")
    client = create_app({"TESTING": True, "DATABASE": db}).test_client()
    assert client.post("/api/predict", json=BODY).status_code == 503
    save_model(db, {**{k: v for k, v in MODEL.items() if k != "version"}, "data_from": "2019-08"})
    assert client.post("/api/predict", json=BODY).get_json()["total_rs"] == 732
    bad = client.post("/api/predict", json={**BODY, "petrol_change_pct": 80})
    assert bad.status_code == 400 and "petrol_change_pct" in bad.get_json()["error"]


def test_limits_are_accepted():
    for pct in (-20, 50):
        assert validate({**BODY, 'petrol_change_pct': pct})['pct'] == pct


def test_outside_limits_is_rejected():
    for pct in (-21, 51):
        with pytest.raises(ValueError):
            validate({**BODY, 'petrol_change_pct': pct})
