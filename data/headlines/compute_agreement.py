"""
Compute annotator agreement on filled petrol-headline sheets (test split).
Run after annotator_A.csv and annotator_B.csv are filled.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
LABEL_COLS = [
    "policy_type",
    "direction",
    "certainty",
    "value",
    "unit",
    "value_type",
    "from_price",
    "to_price",
    "baseline_price",
]


def _norm(x):
    if pd.isna(x):
        return ""
    s = str(x).strip().lower()
    return s


def _num(x):
    if pd.isna(x) or str(x).strip() == "":
        return None
    try:
        return float(str(x).replace(",", "").strip())
    except ValueError:
        return None


def cohen_kappa(y1, y2, labels=None):
    """Cohen's kappa for two label lists (strings)."""
    a = [_norm(v) for v in y1]
    b = [_norm(v) for v in y2]
    if labels is None:
        labels = sorted(set(a) | set(b))
    if not labels:
        return float("nan")
    idx = {lab: i for i, lab in enumerate(labels)}
    n = len(a)
    k = len(labels)
    mat = np.zeros((k, k), dtype=float)
    for i in range(n):
        mat[idx[a[i]], idx[b[i]]] += 1
    mat = mat / n
    po = np.trace(mat)
    pe = np.sum(mat.sum(axis=0) * mat.sum(axis=1))
    if pe == 1:
        return 1.0 if po == 1 else float("nan")
    return float((po - pe) / (1 - pe))


def confusion(y1, y2):
    a = [_norm(v) for v in y1]
    b = [_norm(v) for v in y2]
    labels = sorted(set(a) | set(b))
    mat = pd.DataFrame(0, index=labels, columns=labels, dtype=int)
    for x, y in zip(a, b):
        mat.loc[x, y] += 1
    mat.index.name = "annotator_A"
    mat.columns.name = "annotator_B"
    return mat


def agreement(a_path: Path, b_path: Path, out_dir: Path):
    A = pd.read_csv(a_path)
    B = pd.read_csv(b_path)
    for df in (A, B):
        if "split" not in df.columns:
            raise ValueError("missing split column")
    m = A.merge(B, on="headline_id", suffixes=("_A", "_B"))
    test = m[m["split_A"] == "test"].copy()
    if test.empty:
        # allow split only on one side
        if "split" in A.columns:
            test = m[m["split"] == "test"].copy() if "split" in m.columns else m
        else:
            test = m

    lines = []
    lines.append(f"test rows: {len(test)}")

    cat_fields = ["policy_type", "direction", "certainty", "unit", "value_type"]
    for f in cat_fields:
        ca, cb = f"{f}_A", f"{f}_B"
        agree = sum(_norm(test[ca].iloc[i]) == _norm(test[cb].iloc[i]) for i in range(len(test)))
        pct = 100.0 * agree / len(test) if len(test) else float("nan")
        kappa = cohen_kappa(test[ca], test[cb])
        lines.append(f"{f}: agreement={pct:.2f}%  kappa={kappa:.4f}")

    # numeric exact match with tolerance
    for f in ["value", "baseline_price"]:
        ca, cb = f"{f}_A", f"{f}_B"
        matches = 0
        for i in range(len(test)):
            na, nb = _num(test[ca].iloc[i]), _num(test[cb].iloc[i])
            if na is None and nb is None:
                # also count both blank as match
                if _norm(test[ca].iloc[i]) == _norm(test[cb].iloc[i]):
                    matches += 1
            elif na is not None and nb is not None and abs(na - nb) <= 0.01:
                matches += 1
        pct = 100.0 * matches / len(test) if len(test) else float("nan")
        lines.append(f"{f}: exact_match_tol_0.01={pct:.2f}%")

    # joint agreement all label fields
    joint = 0
    for i in range(len(test)):
        ok = True
        for f in cat_fields:
            if _norm(test[f"{f}_A"].iloc[i]) != _norm(test[f"{f}_B"].iloc[i]):
                ok = False
                break
        if ok:
            for f in ["value", "from_price", "to_price", "baseline_price"]:
                na, nb = _num(test[f"{f}_A"].iloc[i]), _num(test[f"{f}_B"].iloc[i])
                if na is None and nb is None:
                    if _norm(test[f"{f}_A"].iloc[i]) != _norm(test[f"{f}_B"].iloc[i]):
                        # both non-numeric text
                        if _norm(test[f"{f}_A"].iloc[i]) != _norm(test[f"{f}_B"].iloc[i]):
                            ok = False
                            break
                elif na is None or nb is None or abs(na - nb) > 0.01:
                    ok = False
                    break
        if ok:
            joint += 1
    lines.append(
        f"joint_all_fields: {100.0 * joint / len(test) if len(test) else float('nan'):.2f}%"
    )

    conf_p = confusion(test["policy_type_A"], test["policy_type_B"])
    conf_d = confusion(test["direction_A"], test["direction_B"])
    conf_p.to_csv(out_dir / "confusion_policy.csv")
    conf_d.to_csv(out_dir / "confusion_direction.csv")

    # disagreements
    dis_rows = []
    for i in range(len(test)):
        diffs = []
        for f in LABEL_COLS:
            va, vb = test[f"{f}_A"].iloc[i], test[f"{f}_B"].iloc[i]
            if f in {"value", "from_price", "to_price", "baseline_price"}:
                na, nb = _num(va), _num(vb)
                same = (
                    (na is None and nb is None and _norm(va) == _norm(vb))
                    or (na is not None and nb is not None and abs(na - nb) <= 0.01)
                )
            else:
                same = _norm(va) == _norm(vb)
            if not same:
                diffs.append(f)
        if diffs:
            row = {
                "headline_id": test["headline_id"].iloc[i],
                "title": test.get("title_A", test.get("title", pd.Series([""]))).iloc[i]
                if "title_A" in test.columns
                else test["title"].iloc[i]
                if "title" in test.columns
                else "",
                "diff_fields": ";".join(diffs),
            }
            for f in LABEL_COLS:
                row[f"{f}_A"] = test[f"{f}_A"].iloc[i]
                row[f"{f}_B"] = test[f"{f}_B"].iloc[i]
            row["final_label"] = ""
            dis_rows.append(row)
    dis = pd.DataFrame(dis_rows)
    dis.to_csv(out_dir / "disagreements.csv", index=False)

    # final labels template
    tmpl = test[["headline_id"]].copy()
    if "title_A" in test.columns:
        tmpl["title"] = test["title_A"].values
    for f in LABEL_COLS:
        tmpl[f] = ""
    tmpl.to_csv(out_dir / "final_labels_template.csv", index=False)

    report = out_dir / "agreement_report.txt"
    report.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print(f"Wrote {report}")
    return lines


def self_test() -> bool:
    """Tiny self-test with two nearly identical fake filled sheets."""
    tmp = HERE / "_work" / "_selftest"
    tmp.mkdir(parents=True, exist_ok=True)
    rows = []
    for i in range(10):
        rows.append(
            {
                "headline_id": f"H{i+1:03d}",
                "title": f"Petrol price increased by Rs {i+1}",
                "split": "test" if i < 8 else "dev",
                "prefill_direction": "",
                "prefill_value_rs": "",
                "policy_type": "petrol",
                "direction": "increase",
                "certainty": "confirmed",
                "value": str(i + 1),
                "unit": "Rs",
                "value_type": "change",
                "from_price": "",
                "to_price": "",
                "baseline_price": "",
                "notes": "",
            }
        )
    A = pd.DataFrame(rows)
    B = A.copy()
    # introduce two disagreements on test rows
    B.loc[0, "direction"] = "decrease"
    B.loc[1, "policy_type"] = "unsupported"
    a_path = tmp / "annotator_A.csv"
    b_path = tmp / "annotator_B.csv"
    A.to_csv(a_path, index=False)
    B.to_csv(b_path, index=False)
    lines = agreement(a_path, b_path, tmp)
    # expect less than 100% on direction and policy
    text = "\n".join(lines)
    ok = "test rows: 8" in text and "policy_type:" in text and "direction:" in text
    ok = ok and (tmp / "confusion_policy.csv").exists()
    ok = ok and (tmp / "disagreements.csv").exists()
    ok = ok and (tmp / "final_labels_template.csv").exists()
    dis = pd.read_csv(tmp / "disagreements.csv")
    ok = ok and len(dis) >= 2
    print("SELFTEST:", "PASS" if ok else "FAIL")
    return ok


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--selftest":
        raise SystemExit(0 if self_test() else 1)
    a = HERE / "annotator_A.csv"
    b = HERE / "annotator_B.csv"
    if not a.exists() or not b.exists():
        print("Place filled annotator_A.csv and annotator_B.csv in", HERE)
        raise SystemExit(1)
    agreement(a, b, HERE)
