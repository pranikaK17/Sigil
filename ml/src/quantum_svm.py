"""
Stage 9 -- Quantum SVM on the cached projected kernel.  [QUANTUM]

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
against a protocol that named the trained one is a declared deviation and must
be written up in docs/verdict.md -- not papered over here.

Scoring comes from common.py, the same functions baselines.py uses. That is on
purpose: if the two arms were scored by different code, a difference between
them could be the metric rather than the model.

Reads  artifacts/grams/fold_k/pqk.npz    (run quantum_kernel.py first)
       artifacts/clean/fold_k/data.npz   (for the labels)
Writes artifacts/results/metrics.json    (merged, not overwritten)
       artifacts/results/preds_quantum_svm_fixed.npz
       artifacts/results/calibrated_input_quantum_svm_fixed.npz

Expect to see: one line per fold, then a pooled AUROC. On Arm A this will very
likely read 1.000, the same as every classical model -- that is the saturation
finding, not a bug. Read blocker 1 in PROGRESS.md before reporting it.
"""

import time

import numpy as np
from sklearn.metrics import roc_auc_score
from sklearn.svm import SVC

from common import (CLEAN_DIR, GRAMS_DIR, RESULTS_DIR, SEED, load_manifest,
                    merge_models_into_metrics, need_file, rel, score)

# C for the SVM. Fixed, not tuned -- tuning it on Arm A would be selecting a
# hyper-parameter against a saturated task, and tuning it against test rows
# would be leakage. If it ever needs tuning, tune it with inner CV on training
# rows only, the way bandwidth.py selects c.
SVM_C = 1.0


def load_fold(k, theta_trained=False):
    """Cached kernel blocks and labels for one fold. No circuits run here."""
    name = "theta_trained.npz" if theta_trained else "pqk.npz"
    produced_by = ("python ml/src/trainable_kernel.py" if theta_trained
                   else "python ml/src/quantum_kernel.py")
    g = np.load(need_file(GRAMS_DIR / f"fold_{k}" / name, produced_by), allow_pickle=True)
    clean = np.load(need_file(CLEAN_DIR / f"fold_{k}" / "data.npz",
                              "python ml/src/clean.py"), allow_pickle=True)
    return g, clean


def trained_kernels_exist(n_folds):
    """True only if EVERY fold has a trained kernel. A partial set is useless."""
    present = [(GRAMS_DIR / f"fold_{k}" / "theta_trained.npz").exists()
               for k in range(n_folds)]
    if any(present) and not all(present):
        missing = [k for k, ok in enumerate(present) if not ok]
        print(f"WARNING: theta_trained.npz exists for some folds but not {missing}. "
              f"Skipping quantum_svm_trained -- a model scored on a subset of "
              f"folds is not comparable to one scored on all five.")
    return all(present)


def run_arm(name, n_folds, theta_trained):
    """Fit and pool one quantum arm across every fold."""
    y_all, p_all, fold_all, per_fold_auroc = [], [], [], []
    y_ca_all, p_ca_all, fold_ca_all = [], [], []
    train_seconds = 0.0
    infer_seconds = 0.0
    n_infer = 0
    kernel_seconds = 0.0
    c_values = []

    for k in range(n_folds):
        g, clean = load_fold(k, theta_trained)
        ytr, yca, yte = clean["ytr"], clean["yca"], clean["yte"]

        K_tr, K_ca_tr, K_te_tr = g["K_tr"], g["K_ca_tr"], g["K_te_tr"]
        if K_tr.shape[0] != len(ytr):
            raise SystemExit(
                f"fold {k}: kernel has {K_tr.shape[0]} training rows but there are "
                f"{len(ytr)} training labels. The kernel and the fold manifest "
                f"disagree -- re-run quantum_kernel.py.")

        # The kernel build is the dominant cost of this arm and it belongs
        # inside the reported total, not excluded as pre-processing.
        kernel_seconds += float(g["seconds"])
        c_values.append(float(g["c"]))

        model = SVC(kernel="precomputed", C=SVM_C, probability=True, random_state=SEED)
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

        per_fold_auroc.append(float(roc_auc_score(yte, p)))
        y_all.append(yte); p_all.append(p); fold_all.append(np.full(len(yte), k))
        y_ca_all.append(yca); p_ca_all.append(p_ca); fold_ca_all.append(np.full(len(yca), k))

        print(f"fold {k}: AUROC {per_fold_auroc[-1]:.4f}  "
              f"({len(ytr)} train, {len(yte)} test, c={float(g['c']):g})")

    y = np.concatenate(y_all)
    p = np.concatenate(p_all)
    fold = np.concatenate(fold_all)

    # Same filename convention as the classical arms, because bootstrap_ci.py
    # and significance.py need every model's predictions on the identical
    # patient ordering to resample them as pairs.
    np.savez_compressed(RESULTS_DIR / f"preds_{name}.npz", y=y, p=p, fold=fold, seed=SEED)
    np.savez_compressed(RESULTS_DIR / f"calibrated_input_{name}.npz",
                        y=np.concatenate(y_ca_all), p=np.concatenate(p_ca_all),
                        fold=np.concatenate(fold_ca_all), seed=SEED)

    m = score(y, p)
    m.update({
        "name": name,
        "family": "quantum",
        "feature_path": "portfolio_qubo_12",
        "auroc_lo": None,     # filled by bootstrap_ci.py
        "auroc_hi": None,
        "auroc_per_fold": per_fold_auroc,
        "auroc_fold_sd": float(np.std(per_fold_auroc)),
        "train_seconds": round(train_seconds, 3),
        "infer_ms": round(1000.0 * infer_seconds / n_infer, 4),
        # Reported separately AND folded into the total, so nobody can quote a
        # fast inference time while hiding the kernel construction behind it.
        "kernel_seconds": round(kernel_seconds, 3),
        "total_seconds": round(train_seconds + kernel_seconds, 3),
        "bandwidth_c": c_values[0] if len(set(c_values)) == 1 else c_values,
        "energy_kwh": None,
    })
    return m


def main() -> None:
    manifest = load_manifest()
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    n_folds = manifest["n_folds"]

    rows = []

    print("quantum_svm_fixed -- precomputed projected kernel, no learned angles")
    rows.append(run_arm("quantum_svm_fixed", n_folds, theta_trained=False))
    print(f"pooled AUROC {rows[-1]['auroc']:.4f}\n")

    if trained_kernels_exist(n_folds):
        print("quantum_svm_trained -- kernel from learned rotation angles")
        rows.append(run_arm("quantum_svm_trained", n_folds, theta_trained=True))
        print(f"pooled AUROC {rows[-1]['auroc']:.4f}\n")
    else:
        print("quantum_svm_trained -- SKIPPED, no theta_trained.npz on disk.\n"
              "  The sealed primary_comparison names quantum_svm_trained, so it\n"
              "  CANNOT be computed until trainable_kernel.py runs. This script\n"
              "  will not score the fixed arm under the trained name.\n"
              "  If the trainable circuit is being cut, that is a deliberate\n"
              "  deviation from the sealed protocol and must be stated in\n"
              "  docs/verdict.md and on the slide. Do not edit protocol.yaml.\n")

    out_path = merge_models_into_metrics(rows, manifest, panel_size=12,
                                         results_dir=RESULTS_DIR)

    for m in rows:
        print(f"{m['name']:22s} AUROC {m['auroc']:.4f}  AUPRC {m['auprc']:.4f}  "
              f"sens {m['sensitivity']:.3f}  spec {m['specificity']:.3f}  "
              f"ECE {m['ece']:.3f}  kernel {m['kernel_seconds']:.1f}s")

    print(f"\nOK: merged {len(rows)} quantum row(s) into {rel(out_path)}")
    print("Confidence intervals are null until bootstrap_ci.py runs.")


if __name__ == "__main__":
    main()
