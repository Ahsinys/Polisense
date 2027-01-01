import numpy as np
import pandas as pd
import pytest

from backend.ml.store import load_active_model, save_model
from backend.ml.train import acceptance_path, fit_ols, time_series_split, train_regression


def synthetic(n=80):
    rng = np.random.default_rng(1)
    x = rng.normal(0, 5, n)
    return pd.DataFrame({"month": pd.date_range("2019-01-01", periods=n, freq="MS"),
                         "petrol_pct_lag0": x, "petrol_pct_lag1": rng.normal(0, 5, n),
                         "petrol_pct_lag2": rng.normal(0, 5, n),
                         "month_of_year": [i % 12 + 1 for i in range(n)],
                         "pct_transport": 0.7 * x + 0.2, "pct_food": 0.3 * x + 0.1})


def test_training_dates_precede_validation_with_gap():
    folds, test = time_series_split(80, gap=2)
    for tr, va in folds:
        assert min(va) - max(tr) > 2
        assert max(va) < test[0]
    assert len(test) == 16


def test_too_few_months():
    with pytest.raises(ValueError):
        time_series_split(47, gap=1)


def test_recovers_known_coefficients():
    c = train_regression(synthetic())["categories"]["transport"]
    assert c["lag"] == 0
    assert c["beta"] == pytest.approx(0.7, abs=0.01)
    assert c["alpha"] == pytest.approx(0.2, abs=0.01)
    assert c["path"] == "A"


def test_small_data_and_constant_input():
    with pytest.raises(ValueError):
        fit_ols(np.ones((10, 1)), np.ones(10))
    with pytest.warns(UserWarning):
        fit_ols(np.ones((30, 1)), np.arange(30.0))


def test_path_c_when_not_better_than_mean():
    worse = {"r2": -0.1, "mae": 2.0}
    base = {"r2": 0.0, "mae": 1.0}
    assert acceptance_path(worse, base, base, 88) == "C"


def test_saved_model_reloads_identically(tmp_path):
    db = str(tmp_path / "m.db")
    report = train_regression(synthetic())
    version = save_model(db, report)
    loaded = load_active_model(db)
    assert loaded["version"] == version
    assert loaded["categories"]["food"]["beta"] == report["categories"]["food"]["beta"]





def test_path_depends_on_months():
    model = {"r2": 0.3, "mae": 0.85}
    b1 = {"r2": 0.0, "mae": 1.0}
    b2 = {"r2": 0.0, "mae": 0.5}
    assert acceptance_path(model, b1, b2, 88) == "B"
    assert acceptance_path(model, b1, b2, 59) == "C"


def test_env_variable_restores_old_version(tmp_path, monkeypatch):
    db = str(tmp_path / "m.db")
    report = train_regression(synthetic())
    first = save_model(db, report)
    second = save_model(db, report)
    monkeypatch.delenv("POLISENSE_MODEL_VERSION", raising=False)
    assert load_active_model(db)["version"] == second
    monkeypatch.setenv("POLISENSE_MODEL_VERSION", str(first))
    assert load_active_model(db)["version"] == first
