"""
Stage 2 -- Fold generation.  THE split file. Run once, read by everything.

    python ml/src/make_folds.py

Stratified 5-fold on the binary label, seed 42. Inside each fold's training
portion a further stratified 75/25 split carves out the calibration set that
the calibration and abstention stages need.

Writes artifacts/folds/fold_manifest.json -- three explicit lists of sample
IDs per fold. Every later stage looks patients up by ID in this file.

Why one file: if each stage made its own split, a patient could sit in one
stage's training set and another stage's test set. That is the leakage
failure mode, it inflates every number, and it is the first thing a sharp
judge checks. ml/tests/test_no_leakage.py enforces this.

Expect to see: "Wrote 5 folds".
"""

import numpy as np
from sklearn.model_selection import StratifiedKFold, train_test_split

from common import (
    DATASET_ID,
    MANIFEST,
    POSITIVE_CLASS,
    SEED,
    TASK,
    load_raw,
    rel,
    write_json,
)

N_FOLDS = 5
CALIB_FRACTION = 0.25  # of the training portion, not of the whole dataset


def main() -> None:
    X, y, sample_ids, _ = load_raw()
    ids = np.array(sample_ids)

    print(f"dataset {DATASET_ID}: {X.shape[0]} patients, {X.shape[1]} features")
    print(f"task {TASK}: {int(y.sum())} positive ({POSITIVE_CLASS}), "
          f"{int((1 - y).sum())} negative")

    skf = StratifiedKFold(n_splits=N_FOLDS, shuffle=True, random_state=SEED)
    folds = []

    for k, (train_pool, test_idx) in enumerate(skf.split(X, y)):
        # Split the training pool again so calibration never touches test.
        train_idx, calib_idx = train_test_split(
            train_pool,
            test_size=CALIB_FRACTION,
            stratify=y[train_pool],
            random_state=SEED,
        )
        folds.append(
            {
                "k": k,
                "train_ids": ids[np.sort(train_idx)].tolist(),
                "calib_ids": ids[np.sort(calib_idx)].tolist(),
                "test_ids": ids[np.sort(test_idx)].tolist(),
            }
        )
        print(
            f"fold {k}: {len(train_idx)} train ({int(y[train_idx].sum())} pos), "
            f"{len(calib_idx)} calib ({int(y[calib_idx].sum())} pos), "
            f"{len(test_idx)} test ({int(y[test_idx].sum())} pos)"
        )

    # Self-check before writing: no patient may appear twice inside a fold,
    # and the three lists together must cover every patient exactly once.
    for fold in folds:
        parts = [set(fold[key]) for key in ("train_ids", "calib_ids", "test_ids")]
        union = set().union(*parts)
        if sum(len(p) for p in parts) != len(union):
            raise SystemExit(f"fold {fold['k']}: a patient appears in two splits")
        if union != set(sample_ids):
            raise SystemExit(f"fold {fold['k']}: splits do not cover every patient")

    manifest = {
        "dataset_id": DATASET_ID,
        "task": TASK,
        "positive_class": POSITIVE_CLASS,
        "n_samples": int(X.shape[0]),
        "n_features": int(X.shape[1]),
        "n_folds": N_FOLDS,
        "calib_fraction_of_train": CALIB_FRACTION,
        "seed": SEED,
        "folds": folds,
    }
    write_json(MANIFEST, manifest)

    print(f"\nWrote {N_FOLDS} folds -> {rel(MANIFEST)}")
    print("OK: commit this file and tell the team. Everything downstream reads it.")


if __name__ == "__main__":
    main()
