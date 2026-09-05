"""
Stage 6c -- Bandwidth sweep.  Selects c on TRAINING ROWS ONLY.

    python ml/src/bandwidth.py

The encoding bandwidth c scales every marker before it becomes a rotation
angle. Too small and every patient maps to nearly the same state; too large
and the angles wrap and similar patients look unrelated. commitment/
protocol.yaml seals the candidate set, so this script chooses among fixed
options rather than inventing a search.

THIS IS THE LEAKAGE TRAP ON THIS TASK. Choosing c by test AUROC would tune a
hyper-parameter against the very rows the final number is reported on, and
every downstream interval would be optimistic. So selection uses 3-fold
cross-validation INSIDE each fold's training rows, and the test block is not
read at any point in this script.

The winner is reported per fold and pooled. It is NOT written back into
quantum_kernel.py automatically -- changing c invalidates every cached kernel,
panel score and interval, so that is a deliberate decision for the lead to
make and re-run, not a silent edit.

Reads  artifacts/panels/fold_k.json, artifacts/clean/fold_k/screened.npz
Writes artifacts/results/bandwidth.json

Expect to see: one row per c per fold with its inner-CV AUROC, then the
selected value. If the curve is flat, say so -- that is a finding about the
encoding, not a failure.
"""

import json
import time

import numpy as np
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold  # inner-cv: training rows only
from sklearn.svm import SVC

from common import (CLEAN_DIR, PANELS_DIR, RESULTS_DIR, SEED, load_manifest,
                    need_file, rel, write_json)
from quantum_kernel import (N_QUBITS, SWEEP_VALUES, VARIANCE_FLOOR,
                            build_circuit, project, rbf_from_projections,
                            readout_operators)

INNER_FOLDS = 3
SVM_C = 1.0
MAX_ROWS = 300      # cap per fold; the sweep is 6 values x 3 inner folds


def inner_cv_auroc(P, y):
    """Mean AUROC over 3 folds carved from TRAINING rows only."""
    skf = StratifiedKFold(n_splits=INNER_FOLDS, shuffle=True, random_state=SEED)  # inner-cv: training rows only
    scores = []
    for tr, va in skf.split(P, y):
        d2 = ((P[tr][:, None, :] - P[tr][None, :, :]) ** 2).sum(-1)
        med = float(np.median(d2[np.triu_indices_from(d2, k=1)]))
        gamma = 1.0 / med if med > 0 else 1.0

        K_tr = rbf_from_projections(P[tr], P[tr], gamma)
        K_va = rbf_from_projections(P[va], P[tr], gamma)

        model = SVC(kernel="precomputed", C=SVM_C, probability=True, random_state=SEED)
        model.fit(K_tr, y[tr])
        p = model.predict_proba(K_va)[:, 1]
        if len(np.unique(y[va])) > 1:
            scores.append(roc_auc_score(y[va], p))
    return float(np.mean(scores)) if scores else 0.0


def main() -> None:
    manifest = load_manifest()
    qc, theta = build_circuit()
    ops = readout_operators()

    print(f"Sealed candidate set: {SWEEP_VALUES}")
    print(f"Selection: {INNER_FOLDS}-fold CV inside each fold's TRAINING rows.")
    print("The test block is never read by this script.\n")

    per_fold = []
    start = time.perf_counter()

    for k in range(manifest["n_folds"]):
        panel = need_file(PANELS_DIR / f"fold_{k}.json", "python ml/src/qubo_select.py")
        with open(panel) as fh:
            cols = json.load(fh)["selected_screened_idx"]

        d = np.load(need_file(CLEAN_DIR / f"fold_{k}" / "screened.npz",
                              "python ml/src/screen.py"), allow_pickle=True)
        clean = np.load(need_file(CLEAN_DIR / f"fold_{k}" / "data.npz",
                                  "python ml/src/clean.py"), allow_pickle=True)

        Xtr, ytr = d["Xtr"][:, cols], clean["ytr"]
        if Xtr.shape[1] != N_QUBITS:
            raise SystemExit(f"fold {k}: panel has {Xtr.shape[1]} markers, expected {N_QUBITS}")

        if len(ytr) > MAX_ROWS:
            rng = np.random.default_rng(SEED + k)
            take = []
            for label in np.unique(ytr):
                pool = np.where(ytr == label)[0]
                n_label = max(2, int(round(MAX_ROWS * len(pool) / len(ytr))))
                take.append(rng.choice(pool, size=min(n_label, len(pool)), replace=False))
            sub = np.sort(np.concatenate(take))
            Xtr, ytr = Xtr[sub], ytr[sub]

        scores = {}
        for c in SWEEP_VALUES:
            P = project(qc, theta, ops, Xtr, c)
            active = P.var(axis=0) > VARIANCE_FLOOR
            P = P[:, active] if active.sum() else P
            scores[c] = inner_cv_auroc(P, ytr)

        best = max(scores, key=scores.get)
        spread = max(scores.values()) - min(scores.values())
        per_fold.append({"fold": k, "n_rows": int(len(ytr)),
                         "auroc_by_c": {str(c): v for c, v in scores.items()},
                         "selected_c": best, "spread": float(spread)})

        print(f"fold {k}: " + "  ".join(f"c={c}:{v:.4f}" for c, v in scores.items()))
        print(f"         best c = {best}  (spread across c = {spread:.4f})")

    # Pooled choice: the c with the best mean inner-CV AUROC across folds.
    means = {c: float(np.mean([f["auroc_by_c"][str(c)] for f in per_fold]))
             for c in SWEEP_VALUES}
    pooled_best = max(means, key=means.get)
    votes = {c: sum(1 for f in per_fold if f["selected_c"] == c) for c in SWEEP_VALUES}
    seconds = time.perf_counter() - start

    from quantum_kernel import BANDWIDTH as CURRENT
    flat = (max(means.values()) - min(means.values())) < 0.01

    write_json(RESULTS_DIR / "bandwidth.json", {
        "candidates": SWEEP_VALUES,
        "selection": f"{INNER_FOLDS}-fold CV inside training rows",
        "fitted_on": "training rows only -- test never read",
        "mean_auroc_by_c": {str(c): v for c, v in means.items()},
        "per_fold_votes": {str(c): v for c, v in votes.items()},
        "selected_c": pooled_best,
        "currently_used_c": CURRENT,
        "matches_current": bool(pooled_best == CURRENT),
        "curve_is_flat": bool(flat),
        "seconds": seconds,
        "seed": SEED,
        "folds": per_fold,
        "note": ("Not applied automatically. Changing c invalidates every cached "
                 "kernel, score and interval, so re-running the pipeline is a "
                 "deliberate decision."),
    })

    print(f"\nmean inner-CV AUROC by c: " + "  ".join(f"{c}:{v:.4f}" for c, v in means.items()))
    print(f"selected c = {pooled_best}   (currently used: {CURRENT})")
    if flat:
        print("The curve is FLAT -- c barely matters on this task. Report that.")
    if pooled_best != CURRENT:
        print(f"\nNOTE: the sweep prefers c={pooled_best}, the pipeline uses c={CURRENT}.")
        print("Re-running with the new c means re-running every downstream stage.")
    print(f"OK: wrote {rel(RESULTS_DIR)}/bandwidth.json")


if __name__ == "__main__":
    main()
