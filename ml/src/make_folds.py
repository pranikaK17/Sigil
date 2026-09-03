"""
Stage 2 -- Fold generation.  THE split files. Read by everything.

    python ml/src/make_folds.py

Generates one manifest per arm:

  Arm A, gene expression   artifacts/folds/fold_manifest.json
      Stratified 5-fold on the binary label, seed 42. One row per patient, so
      an ordinary stratified split is correct.

  Arm B, Parkinson's voice artifacts/folds/fold_manifest_parkinsons.json
      Stratified GROUPED 5-fold on subject id, seed 42. Written only if
      artifacts/clean/parkinsons/ exists; skipped with a message otherwise.

Inside each fold's training portion a further 75/25 split carves out the
calibration set that the calibration and abstention stages need. On arm B that
inner split is grouped too -- a subject that leaks from training into
calibration corrupts the calibrator just as surely as one that leaks into test.

WHY ARM B NEEDS ITS OWN CODE PATH. The Parkinson's dataset has 756 rows but
only 252 subjects: three voice recordings each. Two recordings of the same
person are far more similar to each other than to anybody else's, so a
row-level split puts a near-copy of a test voice into training. The model then
recognises the person rather than the disease, the AUROC comes out high, and
the number means nothing. Grouping by `id` is the whole reason this file
changed. If you are ever tempted to "simplify" it back to StratifiedKFold,
that is the bug.

ARM A IS FROZEN. Its manifest was generated on Day 1 and every downstream
artifact was built against it. Re-running this script regenerates it from the
same seed and must produce the identical file; if it ever does not, the script
refuses to overwrite and stops. Nothing about arm A's splits may drift.

Why one file per arm: if each stage made its own split, a patient could sit in
one stage's training set and another stage's test set. That is the leakage
failure mode, it inflates every number, and it is the first thing a sharp judge
checks. ml/tests/test_no_leakage.py enforces this.

Expect to see: "Wrote 5 folds" for arm A (or "unchanged"), then the same for
arm B, then a grouped-leakage self-check reporting 0 shared subjects.
"""

import csv
import json

import numpy as np
from sklearn.model_selection import (StratifiedGroupKFold, StratifiedKFold,
                                     train_test_split)

from common import (DATASET_ID, MANIFEST, MANIFEST_PARKINSONS, PARKINSONS_DIR,
                    POSITIVE_CLASS, SEED, TASK, load_raw, rel, write_json)

N_FOLDS = 5
CALIB_FRACTION = 0.25  # of the training portion, not of the whole dataset


def check_fold_integrity(folds, all_ids, label):
    """No sample in two splits of a fold; the three splits cover everyone."""
    for fold in folds:
        parts = [set(fold[key]) for key in ("train_ids", "calib_ids", "test_ids")]
        union = set().union(*parts)
        if sum(len(p) for p in parts) != len(union):
            raise SystemExit(f"{label} fold {fold['k']}: a sample appears in two splits")
        if union != set(all_ids):
            raise SystemExit(f"{label} fold {fold['k']}: splits do not cover every sample")

    tested = [sid for fold in folds for sid in fold["test_ids"]]
    if len(tested) != len(set(tested)):
        raise SystemExit(f"{label}: a sample is tested in two different folds")
    if len(tested) != len(all_ids):
        raise SystemExit(f"{label}: some sample is never tested")


def check_group_integrity(folds, ids, groups, label):
    """The check that makes arm B trustworthy: no SUBJECT spans two splits.

    Fold integrity above only proves no individual recording is duplicated.
    That is not enough here -- three different recordings of the same person
    split across train and test is exactly the leak grouping exists to stop.
    Verified explicitly rather than trusted to the splitter.
    """
    group_of = dict(zip(ids, groups))
    worst = 0
    for fold in folds:
        sets = {key: {group_of[s] for s in fold[key]}
                for key in ("train_ids", "calib_ids", "test_ids")}
        for a, b in (("train_ids", "calib_ids"), ("train_ids", "test_ids"),
                     ("calib_ids", "test_ids")):
            shared = sets[a] & sets[b]
            worst = max(worst, len(shared))
            if shared:
                raise SystemExit(
                    f"{label} fold {fold['k']}: {len(shared)} subject(s) appear in both "
                    f"{a} and {b}, e.g. {sorted(shared)[:5]}. The grouped split is "
                    f"broken and every arm B number would be invalid.")
    print(f"  grouped-leakage check: 0 subjects shared across any two splits "
          f"in any fold (worst case {worst})")


def write_manifest(path, payload, label):
    """Write, or refuse to silently change a manifest that already exists.

    Downstream artifacts are built against a specific manifest. Overwriting one
    with different splits would invalidate them without anybody noticing.
    """
    if path.exists():
        with open(path) as fh:
            existing = json.load(fh)
        if existing == payload:
            print(f"{label}: manifest unchanged -- {rel(path)} already matches "
                  f"(seed {SEED} reproduces it exactly)")
            return
        raise SystemExit(
            f"\n{label}: {rel(path)} exists and DIFFERS from what this run produced.\n"
            f"Refusing to overwrite. Every cached artifact was built against the\n"
            f"file on disk, so replacing it would silently invalidate them.\n"
            f"If the change is genuinely intended, move the old file aside by hand\n"
            f"and re-run every downstream stage.\n")
    write_json(path, payload)
    print(f"{label}: wrote {payload['n_folds']} folds -> {rel(path)}")


# ---------------------------------------------------------------------------
# Arm A -- gene expression. One row per patient, ordinary stratified split.
# ---------------------------------------------------------------------------

def build_arm_a():
    X, y, sample_ids, _ = load_raw()
    ids = np.array(sample_ids)

    print(f"\nArm A -- dataset {DATASET_ID}: {X.shape[0]} patients, {X.shape[1]} features")
    print(f"  task {TASK}: {int(y.sum())} positive ({POSITIVE_CLASS}), "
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
        folds.append({
            "k": k,
            "train_ids": ids[np.sort(train_idx)].tolist(),
            "calib_ids": ids[np.sort(calib_idx)].tolist(),
            "test_ids": ids[np.sort(test_idx)].tolist(),
        })
        print(f"  fold {k}: {len(train_idx)} train ({int(y[train_idx].sum())} pos), "
              f"{len(calib_idx)} calib ({int(y[calib_idx].sum())} pos), "
              f"{len(test_idx)} test ({int(y[test_idx].sum())} pos)")

    check_fold_integrity(folds, sample_ids, "arm A")
    return {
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


# ---------------------------------------------------------------------------
# Arm B -- Parkinson's voice. Grouped by subject, because 3 rows share one.
# ---------------------------------------------------------------------------

def read_column(path, expect_header):
    """Read a one-column CSV written by process_parkinsons.py."""
    with open(path, newline="", encoding="utf-8") as fh:
        rows = list(csv.reader(fh))
    if not rows or rows[0][0].strip() != expect_header:
        raise SystemExit(f"{rel(path)}: expected a '{expect_header}' header, got {rows[:1]}")
    return [r[0] for r in rows[1:]]


def load_parkinsons():
    """Labels and subject ids for arm B, in the row order of X.csv.

    Sample ids are positional -- row_0, row_1, ... -- because the source CSV
    carries no per-recording identifier. They are only meaningful alongside
    X.csv in its written order, which is why nothing else may reorder it.
    """
    y_txt = read_column(PARKINSONS_DIR / "y.csv", "class")
    groups = read_column(PARKINSONS_DIR / "groups.csv", "id")
    if len(y_txt) != len(groups):
        raise SystemExit(f"arm B: y.csv has {len(y_txt)} rows, groups.csv has {len(groups)}")

    n_features = len(json.loads((PARKINSONS_DIR / "feature_names.json").read_text()))
    y = np.array([int(v) for v in y_txt], dtype=int)
    ids = [f"row_{i}" for i in range(len(y))]
    return y, groups, ids, n_features


def build_arm_b():
    y, groups, ids, n_features = load_parkinsons()
    ids_arr = np.array(ids)
    g = np.array(groups)

    n_subjects = len(set(groups))
    # Label per subject, for reporting. Constant within a subject by construction;
    # if it were not, the grouping itself would be wrong, so check it.
    by_subject = {}
    for subj, lab in zip(groups, y):
        by_subject.setdefault(subj, set()).add(int(lab))
    mixed = [s for s, labs in by_subject.items() if len(labs) > 1]
    if mixed:
        raise SystemExit(f"arm B: subject(s) {mixed[:5]} carry more than one label; "
                         f"the group key is wrong")

    print(f"\nArm B -- Parkinson's voice: {len(y)} recordings, {n_subjects} subjects, "
          f"{n_features} features")
    print(f"  rows: {int(y.sum())} Parkinson's / {int((1 - y).sum())} healthy")
    print(f"  subjects: {sum(1 for v in by_subject.values() if 1 in v)} Parkinson's / "
          f"{sum(1 for v in by_subject.values() if 0 in v)} healthy")

    outer = StratifiedGroupKFold(n_splits=N_FOLDS, shuffle=True, random_state=SEED)
    folds = []
    for k, (train_pool, test_idx) in enumerate(outer.split(np.zeros(len(y)), y, g)):
        # Carve calibration out of the training pool, grouped as well. 4 splits
        # gives a 25% calibration block, matching CALIB_FRACTION on arm A.
        inner = StratifiedGroupKFold(n_splits=int(round(1 / CALIB_FRACTION)),
                                     shuffle=True, random_state=SEED)
        inner_train, inner_calib = next(
            inner.split(np.zeros(len(train_pool)), y[train_pool], g[train_pool]))
        train_idx = train_pool[inner_train]
        calib_idx = train_pool[inner_calib]

        folds.append({
            "k": k,
            "train_ids": ids_arr[np.sort(train_idx)].tolist(),
            "calib_ids": ids_arr[np.sort(calib_idx)].tolist(),
            "test_ids": ids_arr[np.sort(test_idx)].tolist(),
        })
        print(f"  fold {k}: {len(train_idx)} train ({int(y[train_idx].sum())} pos, "
              f"{len(set(g[train_idx]))} subj), "
              f"{len(calib_idx)} calib ({int(y[calib_idx].sum())} pos, "
              f"{len(set(g[calib_idx]))} subj), "
              f"{len(test_idx)} test ({int(y[test_idx].sum())} pos, "
              f"{len(set(g[test_idx]))} subj)")

    check_fold_integrity(folds, ids, "arm B")
    check_group_integrity(folds, ids, groups, "arm B")

    return {
        "dataset_id": "uci_470",
        "task": "parkinsons_vs_healthy",
        "positive_class": "parkinsons",
        "n_samples": int(len(y)),
        "n_features": int(n_features),
        "n_folds": N_FOLDS,
        "calib_fraction_of_train": CALIB_FRACTION,
        "seed": SEED,
        "group_key": "id",
        "n_groups": int(n_subjects),
        "grouped": True,
        "folds": folds,
    }


def main() -> None:
    write_manifest(MANIFEST, build_arm_a(), "arm A")

    if not (PARKINSONS_DIR / "y.csv").exists():
        print(f"\nArm B -- SKIPPED: {rel(PARKINSONS_DIR)}/y.csv not found.")
        print("  Run ml/src/process_parkinsons.py first (it needs the Arm B branch merged).")
    else:
        write_manifest(MANIFEST_PARKINSONS, build_arm_b(), "arm B")

    print("\nOK: commit any manifest written above and tell the team.")
    print("Everything downstream reads these files and nothing may re-split.")


if __name__ == "__main__":
    main()
