"""US-04 / POLI-12: train and validate the regression model (SRS v1.1, 3.2.2-3.2.3).

Run:  python -m backend.ml.dataset  then  python -m backend.ml.train

For each category: change_t = alpha + beta * petrol change_(t - lag) [+ controls].
Lag and controls are chosen ONLY by expanding-window CV inside the training months.
The final test months are scored once, after every choice is fixed.
"""
from __future__ import annotations

import argparse
import json
import math
import os
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import HuberRegressor

from backend.ml.store import save_model

CATEGORIES = ("transport", "food")
MIN_MONTHS = 48


def time_series_split(n: int, gap: int, test_share: float = 0.20, first: int = 36, step: int = 6):
    """Return (folds, test_idx). folds = [(train_idx, val_idx), ...], all inside training."""
    if n < MIN_MONTHS:
        raise ValueError(f"need at least {MIN_MONTHS} months, got {n}")
    n_test = max(12, math.ceil(test_share * n))
    n_train = n - n_test
    folds = []
    for end in range(first, n_train, step):
        start = end + gap
        val = list(range(start, min(start + step, n_train)))
        if val:
            folds.append((list(range(end)), val))
    if not folds:
        raise ValueError("no validation folds: gap too large or too few months")
    return folds, list(range(n_train, n))


def fit_ols(x: np.ndarray, y: np.ndarray):
    """OLS with intercept. Returns (coefficients [alpha, beta, ...], standard errors)."""
    if len(y) < 24:
        raise ValueError("need at least 24 training rows")
    X = np.column_stack([np.ones(len(y)), x])
    coef, _, rank, _ = np.linalg.lstsq(X, y, rcond=None)
    if rank < X.shape[1]:
        import warnings
        warnings.warn("constant or duplicated input: coefficient cannot be estimated")
    resid = y - X @ coef
    sigma2 = resid @ resid / (len(y) - X.shape[1])
    se = np.sqrt(np.clip(np.diag(sigma2 * np.linalg.pinv(X.T @ X)), 0, None))
    return coef, se


def features(df: pd.DataFrame, lag: int, controls: tuple) -> np.ndarray:
    cols = [df[f"petrol_pct_lag{lag}"].to_numpy(float)]
    if "usd" in controls:
        cols.append(df["usdpkr_pct_change"].to_numpy(float))
    if "month" in controls:
        cols += [(df["month_of_year"] == m).to_numpy(float) for m in range(2, 13)]
    return np.column_stack(cols)


def cv_mae(df, y, lag, controls, huber=False) -> float:
    folds, _ = time_series_split(len(df), gap=max(lag, 1))
    X = features(df, lag, controls)
    errors = []
    for tr, va in folds:
        if huber:
            m = HuberRegressor(alpha=0.0, max_iter=1000).fit(X[tr], y[tr])
            pred = m.predict(X[va])
        else:
            coef, _ = fit_ols(X[tr], y[tr])
            pred = coef[0] + X[va] @ coef[1:]
        errors.extend(np.abs(y[va] - pred))
    return float(np.mean(errors))


def scores(actual, pred, train_mean) -> dict:
    err = actual - pred
    denom = np.sum((actual - train_mean) ** 2)
    return {"r2": float(1 - np.sum(err ** 2) / denom) if denom else float("nan"),
            "mae": float(np.mean(np.abs(err))), "rmse": float(np.sqrt(np.mean(err ** 2)))}


def acceptance_path(model: dict, b1: dict, b2: dict, usable_months: int) -> str:
    """Table 15 of the SRS."""
    if usable_months < 60 or model["mae"] >= b1["mae"]:
        return "C"
    if model["r2"] >= 0.75 and model["mae"] < b2["mae"]:
        return "A"
    if model["r2"] > 0 and model["mae"] <= 0.90 * b1["mae"]:
        return "B"
    return "C"


def train_category(df: pd.DataFrame, category: str) -> dict:
    y = df[f"pct_{category}"].to_numpy(float)
    _, test = time_series_split(len(df), gap=1)
    train = list(range(test[0]))
    choices = [()] + ([("usd",)] if "usdpkr_pct_change" in df else []) + [("month",)]
    if "usdpkr_pct_change" in df:
        choices.append(("usd", "month"))
    cv = {(lag, c): cv_mae(df, y, lag, c) for lag in (0, 1, 2) for c in choices}
    lag, controls = min(cv, key=cv.get)

    X = features(df, lag, controls)
    coef, se = fit_ols(X[train], y[train])
    pred = coef[0] + X[test] @ coef[1:]
    mean = y[train].mean()
    model = scores(y[test], pred, mean)
    b1 = scores(y[test], np.full(len(test), mean), mean)
    b2 = scores(y[test], y[[i - 1 for i in test]], mean)

    resid = y[train] - (coef[0] + X[train] @ coef[1:])
    z = resid / resid.std(ddof=len(coef))
    petrol = df[f"petrol_pct_lag{lag}"].to_numpy(float)
    month = df["month"].dt.strftime("%Y-%m")
    biggest = np.argsort(-np.abs(petrol))[:5]
    fitted = coef[0] + X @ coef[1:]

    # 80% prediction band from training residuals, checked on the test months
    half = 1.28 * resid.std(ddof=len(coef))
    return {
        "alpha": float(coef[0]), "beta": float(coef[1]), "std_err": float(se[1]),
        "lag": lag, "controls": list(controls), "n_train": len(train), "n_test": len(test),
        "train_range": [month.iloc[0], month.iloc[train[-1]]],
        "test_range": [month.iloc[test[0]], month.iloc[test[-1]]],
        "cv_mae_ols": cv[(lag, controls)], "cv_mae_huber": cv_mae(df, y, lag, controls, huber=True),
        "test": model, "baseline_b1": b1, "baseline_b2": b2,
        "test_coverage_80": float(np.mean(np.abs(y[test] - pred) <= half)),
        "outlier_months": [month.iloc[i] for i in train if abs(z[i]) > 3],
        "stress_test": [{"month": month.iloc[i], "petrol_pct": float(petrol[i]),
                         "actual": float(y[i]), "predicted": float(fitted[i]),
                         "set": "test" if i in test else "train"} for i in biggest],
        "path": acceptance_path(model, b1, b2, len(df)),
    }


def train_regression(df: pd.DataFrame) -> dict:
    df = df.sort_values("month").reset_index(drop=True)
    df["month"] = pd.to_datetime(df["month"])
    return {
        "data_from": f"{df['month'].min():%Y-%m}", "data_to": f"{df['month'].max():%Y-%m}",
        "months": len(df),
        "max_abs_petrol_change": float(df["petrol_pct_lag0"].abs().max()),
        "note": "Estimated historical association, not a proven cause.",
        "categories": {c: train_category(df, c) for c in CATEGORIES},
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/processed/model_dataset.csv")
    ap.add_argument("--db", default=os.environ.get("POLISENSE_DB", "polisense.sqlite3"))
    args = ap.parse_args()
    report = train_regression(pd.read_csv(args.data))
    version = save_model(args.db, report)
    Path("model").mkdir(exist_ok=True)
    Path(f"model/report_v{version}.json").write_text(json.dumps(report, indent=2))
    for name, c in report["categories"].items():
        print(f"\n{name.upper()}  lag={c['lag']} controls={c['controls'] or 'none'}"
              f"  beta={c['beta']:.3f} (se {c['std_err']:.3f})  alpha={c['alpha']:.3f}")
        print(f"  train {c['train_range']} n={c['n_train']}   test {c['test_range']} n={c['n_test']}")
        for label, key in (("model", "test"), ("B1 mean", "baseline_b1"), ("B2 last", "baseline_b2")):
            s = c[key]
            print(f"  {label:8} R2={s['r2']:6.3f}  MAE={s['mae']:.3f}  RMSE={s['rmse']:.3f}")
        print(f"  80% band coverage on test: {c['test_coverage_80']:.0%}   PATH {c['path']}")
    print(f"\nsaved model version {version} and model/report_v{version}.json")


if __name__ == "__main__":
    main()
