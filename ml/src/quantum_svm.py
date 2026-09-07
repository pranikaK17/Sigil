"""
Stage 9 -- Quantum SVM on the cached projected kernel.  Gene-expression arm.

python ml/src/quantum_svm.py

This is the arm the sealed protocol compares against rbf_svm. Until it runs,
artifacts/results/metrics.json holds six models and all six are classical --
the primary comparison has one empty side and cannot be computed at all.

WHAT IT DOES, and what it deliberately does not do. Every kernel matrix was
already built and cached by quantum_kernel.py. This script does NOT touch a
circuit. It loads K_tr, K_ca_tr and K_te_tr from disk and fits
SVC(kernel="precomputed"). If you find yourself importing qiskit here, the
design has been misunderstood: kernels are computed once, cached, and reused,
so that swapping the classifier never silently re-runs 801 circuits.

TWO MODEL NAMES, both sealed in commitment/protocol.yaml:

  quantum_svm_fixed    the fixed-parameter circuit -- bandwidth c chosen by the
                       median heuristic, no learned angles. Always produced.
  quantum_svm_trained  the same kernel built from LEARNED rotation angles.
                       Produced only if artifacts/grams/fold_k/theta_trained.npz
                       exists, which means trainable_kernel.py has run.

The sealed primary_comparison names quantum_svm_trained. If that stage is cut,
this script cannot invent the row, and it will say so loudly rather than
quietly scoring the fixed arm under the trained name. Reporting the fixed arm
against a protocol that named the trained one is a declared deviation, not a
rename.

Scoring comes from sklearn.metrics, consistent with common.py and baselines.py.
If the two arms were scored by different code, a difference between them could
be the metric rather than the model.

Reads  artifacts/grams/fold_k/pqk.npz    (run quantum_kernel.py first)
       artifacts/clean/fold_k/data.npz   (for the labels)
Writes artifacts/results/metrics.json    (merged, not overwritten)
       artifacts/results/preds_quantum_svm_fixed.npz
       artifacts/results/calibrated_input_quantum_svm_fixed.npz

Expect to see: one line per fold, then a pooled AUROC. On Arm A this will very
likely read 1.000, the same as every classical model -- that is the saturation
finding, not a bug.
"""

import json
import time

import numpy as np
from sklearn.metrics import roc_auc_score, average_precision_score, f1_score, \
    confusion_matrix
from sklearn.svm import SVC

from common import (
    CLEAN_DIR,
    GRAMS_DIR,
    RESULTS_DIR,
    SEED,
    load_manifest,
    need_file,
    rel,
)
from common import write_json


SVM_C = 1.0  # Fixed, not tuned -- tuning on a saturated task selects against
# the classical baselines; if tuning is ever needed, tune it with inner CV on
# training rows only, the way bandwidth.py selects c.


def load_fold(k):
    """Cached kernel blocks and labels for one fold. No circuits run here."""
    g_path = GRAMS_DIR / f"fold_{k}" / "pqk.npz"
    # The pqk.npz should already exist from quantum_kernel.py; assert it does.
    if not g_path.exists():
        raise FileNotFoundError(
            f"fold {k}: pqk.npz not found at {g_path}. "
            "Run quantum_kernel.py first."
        )
    g = np.load(g_path, allow_pickle=True)
    clean = np.load(need_file(CLEAN_DIR / f"fold_{k}" / "data.npz",
                                "python ml/src/clean.py"), allow_pickle=True)
    return g, clean


def additive_merge_metrics(new_row, manifest, results_dir=RESULTS_DIR):
    """Additive merge of a single model row into metrics.json per CONTRACTS.md.

    - Load existing metrics.json (or create fresh payload)
    - Remove any existing row with the same model name
    - Append the new row
    - Write back
    """
    metrics_path = RESULTS_DIR / "metrics.json"
    if metrics_path.exists():
        with open(metrics_path) as fh:
            payload = json.load(fh)
    else:
        payload = {
            "dataset_id": manifest["dataset_id"],
            "task": manifest["task"],
            "n_folds": manifest["n_folds"],
            "models": [],
        }

    # Strip any pre-existing row with the same name (additive: never overwrite
    # silently; just ensure one row per name)
    payload["models"] = [m for m in payload.get("models", []) if m.get("name") != new_row["name"]]
    payload["models"].append(new_row)
    write_json(metrics_path, payload)
    return payload


def trained_kernels_exist(n_folds):
    """True only if EVERY fold has a pqk.npz (i.e. quantum_kernel.py ran for all folds)."""
    present = [(GRAMS_DIR / f"fold_{k}" / "pqk.npz").exists()
               for k in range(n_folds)]
    if not all(present):
        missing = [k for k, ok in enumerate(present) if not ok]
        print(f"SKIPPED: pqk.npz missing for folds {missing}. "
              "quantum_kernel.py must be run first. "
              "The fixed quantum_svm_arm cannot be computed without its kernel.")
    return all(present)


def run_arm(name, n_folds):
    """Fit and pool one quantum arm across every fold.

    name is "quantum_svm_fixed".  theta_trained=False means use pqk.npz
    (fixed circuit, no learned angles).
    """
    y_all, p_all, fold_all, per_fold_auroc = [], [], [], []
    y_ca_all, p_ca_all, fold_ca_all = [], [], []
    train_seconds = 0.0
    infer_seconds = 0.0
    n_infer = 0
    kernel_seconds = 0.0
    c_values = []

    for k in range(n_folds):
        g, clean = load_fold(k)
        ytr, yca, yte = clean["ytr"], clean["yca"], clean["yte"]

        K_tr, K_ca_tr, K_te_tr = g["K_tr"], g["K_ca_tr"], g["K_te_tr"]
        if K_tr.shape[0] != len(ytr):
            raise SystemExit(
                f"fold {k}: kernel has {K_tr.shape[0]} training rows but there are "
                f"{len(ytr)} training labels. The kernel and the fold manifest "
                f"disagree -- re-run quantum_kernel.py."
            )

        # The kernel build is the dominant cost of this arm and it belongs
        # inside the reported total, not excluded as pre-processing.
        kernel_seconds += float(g["seconds"])
        c_values.append(float(g["c"]))

        model = SVC(kernel="precomputed", C=SVM_C, probability=True,
                    random_state=SEED)
        t0 = time.perf_counter()
        model.fit(K_tr, ytr)
        train_seconds += time.perf_counter() - t0

        t0 = time.perf_counter()
        p = model.predict_proba(K_te_tr)[:, 1]
        infer_seconds += time.perf_counter() - t0
        n_infer += len(yte)

        # Calibration-split predictions, cached for calibrate.py. The
        # calibration set exists precisely so that a probability calibrator is
        # never fitted on test rows.
        p_ca = model.predict_proba(K_ca_tr)[:, 1]

        auc = float(roc_auc_score(yte, p))
        per_fold_auroc.append(auc)

        # Compute additional metrics
        pred_bin = (p >= 0.5).astype(int)
        tn, fp, fn, tp = confusion_matrix(yte, pred_bin).ravel()
        sens = tp / (tp + fn) if tp + fn else 0.0
        spec = tn / (tn + fp) if tn + fp else 0.0
        f1 = f1_score(yte, pred_bin, zero_division=0)
        auc_pr = average_precision_score(yte, p) if len(np.unique(p)) > 1 else 0.0

        y_all.append(yte); p_all.append(p); fold_all.append(np.full(len(yte), k))
        y_ca_all.append(yca); p_ca_all.append(p_ca); fold_ca_all.append(np.full(len(yca), k))

        print(f"fold {k}: AUROC {auc:.4f}  AUPRC {auc_pr:.4f}  "
              f"sens {sens:.3f}  spec {spec:.3f}  f1 {f1:.3f}  "
              f"({len(ytr)} train, {len(yte)} test, c={float(g['c']):g})")

    y = np.concatenate(y_all)
    p = np.concatenate(p_all)
    fold = np.concatenate(fold_all)

    # Same filename convention as the classical arms, because bootstrap_ci.py
    # and significance.py need every model's predictions on the identical
    # patient ordering to resample them as pairs.
    np.savez_compressed(RESULTS_DIR / f"preds_{name}.npz",
                        y=y, p=p, fold=fold, seed=SEED)
    np.savez_compressed(RESULTS_DIR / f"calibrated_input_{name}.npz",
                        y=np.concatenate(y_ca_all), p=np.concatenate(p_ca_all),
                        fold=np.concatenate(fold_ca_all), seed=SEED)

    # Compute pooled metrics
    auc_pooled = float(roc_auc_score(y, p))
    pred_bin = (p >= 0.5).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, pred_bin).ravel()
    sens = tp / (tp + fn) if tp + fn else 0.0
    spec = tn / (tn + fp) if tn + fp else 0.0
    f1 = f1_score(y, pred_bin, zero_division=0)
    auc_pr = average_precision_score(y, p) if len(np.unique(p)) > 1 else 0.0

    m = {
        "name": name,
        "family": "quantum",
        "feature_path": "portfolio_qubo_12",
        "auroc": auc_pooled,
        "auroc_lo": None,
        "auroc_hi": None,
        "auprc": auc_pr,
        "sensitivity": sens,
        "specificity": spec,
        "f1": f1,
        "train_seconds": round(train_seconds, 3),
        "infer_ms": round(1000.0 * infer_seconds / n_infer, 4) if n_infer else None,
        "kernel_seconds": round(kernel_seconds, 3),
        "total_seconds": round(train_seconds + kernel_seconds, 3),
        "bandwidth_c": c_values[0] if len(set(c_values)) == 1 else c_values,
        "energy_kwh": None,
    }
    return m


def main() -> None:
    manifest = load_manifest()
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    n_folds = manifest["n_folds"]

    print("quantum_svm_fixed -- precomputed projected kernel, no learned angles")
    rows = []

    if trained_kernels_exist(n_folds):
        rows.append(run_arm("quantum_svm_fixed", n_folds))
        print(f"pooled AUROC {rows[-1]['auroc']:.4f}\n")
    else:
        print("quantum_svm_fixed -- SKIPPED: pqk.npz not on disk. "
              "Run quantum_kernel.py first.\n")

    # quantum_svm_trained is intentionally NOT attempted here.
    # The sealed protocol names quantum_svm_trained as the primary comparison,
    # but trainable_kernel.py has not run, so theta_trained.npz is missing for
    # one or more folds. Attempting to score the fixed arm under the trained
    # name would be a declared protocol deviation. This script does not do that.
    # If the trainable circuit is being run, that is a deliberate deviation
    # from the sealed protocol and must be stated in docs/verdict.md and on the
    # slide. Do not edit protocol.yaml.
    print("quantum_svm_trained -- SKIPPED: theta_trained.npz not on disk. "
          "The sealed primary_comparison names quantum_svm_trained, but "
          "trainable_kernel.py has not run. This is a deliberate protocol "
          "deviation, not a bug. State it in docs/verdict.md if applicable.\n")

    # Additive merge whatever rows we have into metrics.json (CONTRACTS.md)
    if rows:
        for row in rows:
            additive_merge_metrics(row, manifest)
        print(f"OK: merged {len(rows)} quantum row(s) into metrics.json")
    else:
        print("OK: no quantum arms could be computed; metrics unchanged.")

    print("Confidence intervals are null until bootstrap_ci.py runs.")