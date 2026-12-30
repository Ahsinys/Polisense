"""Score the parser against the labelled headlines.

Run:  python -m backend.nlp.evaluate              (dev set: use while writing rules)
      python -m backend.nlp.evaluate --split test (once, after the rules are frozen)
"""
import argparse

import pandas as pd

from backend.nlp.parser import detect_policy

FIELDS = ("policy_type", "direction", "certainty")


def predict(title: str) -> dict:
    r = detect_policy(title)
    return r or {"policy_type": "not_policy", "direction": "unclear", "certainty": "confirmed"}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=["dev", "test"], default="dev")
    split = ap.parse_args().split
    gold = pd.read_csv(f"data/headlines/headlines_{split}.csv")
    pred = pd.DataFrame([predict(t) for t in gold["title"]])
    print(f"{split} set: {len(gold)} headlines, label status: {sorted(gold['label_status'].unique())}")
    for f in FIELDS:
        print(f"  {f:12} accuracy {(gold[f] == pred[f]).mean():.1%}")
    for f in FIELDS[:2]:
        print(f"\nconfusion matrix: {f} (rows = gold, columns = predicted)")
        print(pd.crosstab(gold[f], pred[f]))
    if split == "dev":
        wrong = (gold[list(FIELDS)].values != pred[list(FIELDS)].values).any(axis=1)
        print("\nmistakes:")
        for i in gold.index[wrong]:
            print(f"  {gold.headline_id[i]} {gold.title[i][:80]} | gold "
                  f"{[gold[f][i] for f in FIELDS]} got {[pred[f][i] for f in FIELDS]}")


if __name__ == "__main__":
    main()
