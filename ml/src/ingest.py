"""
Stage 1 -- Ingestion.  Check the raw files and describe them.

    python ml/src/ingest.py

Reads data/raw/, validates that the two CSVs agree, prints the shape and
the class counts, and writes artifacts/clean/ingest_summary.json for the
data card and the backend.

This script trains nothing and splits nothing. If it halts, the download
is wrong and nothing downstream should be run.
"""

from collections import Counter

import numpy as np
import pandas as pd

from common import (
    CLEAN_DIR,
    DATA_RAW,
    DATASET_ID,
    POSITIVE_CLASS,
    TASK,
    load_raw,
    rel,
    write_json,
)


def main() -> None:
    X, y, sample_ids, feature_names = load_raw()

    labels = pd.read_csv(DATA_RAW / "labels.csv", index_col=0)
    class_counts = Counter(labels[labels.columns[0]].astype(str))

    n_missing = int(np.isnan(X).sum())
    n_constant = int((np.nanstd(X, axis=0) == 0).sum())

    print(f"dataset {DATASET_ID}: {X.shape[0]} patients, {X.shape[1]} features")
    print("class counts:")
    for name, count in sorted(class_counts.items(), key=lambda kv: -kv[1]):
        print(f"  {name:<6} {count:>4}")
    print(f"binary task {TASK}: {int(y.sum())} positive ({POSITIVE_CLASS}), "
          f"{int((1 - y).sum())} negative")
    print(f"missing cells: {n_missing}   constant columns: {n_constant}")

    summary = {
        "dataset_id": DATASET_ID,
        "task": TASK,
        "positive_class": POSITIVE_CLASS,
        "n_samples": int(X.shape[0]),
        "n_features": int(X.shape[1]),
        "class_counts": dict(sorted(class_counts.items())),
        "n_positive": int(y.sum()),
        "n_negative": int((1 - y).sum()),
        "n_missing_cells": n_missing,
        "n_constant_columns": n_constant,
        "first_feature": feature_names[0],
        "last_feature": feature_names[-1],
        "first_sample": sample_ids[0],
    }
    out = CLEAN_DIR / "ingest_summary.json"
    write_json(out, summary)
    print(f"\nOK: wrote {rel(out)}")


if __name__ == "__main__":
    main()
