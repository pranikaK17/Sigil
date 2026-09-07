"""
Stage 8C -- Quantum SVM, arm C (PTB-XL ECG).

    python ml/src/quantum_svm_ptbxl.py

Fits an SVM on the cached projected quantum kernel. No circuits run here --
quantum_kernel_ptbxl.py already did that and saved the gram blocks.

Scored by the same code in common.py as every classical model, so a difference
between the arms cannot be a difference in the metric.

TRAINING LABELS COME FROM THE KERNEL FILE, NOT FROM data.npz. Arm C caps
training at a 4,000-row subsample, so clean["ytr"] (13,077 rows) does not line
up with K_tr (4,000 rows). pqk.npz stores ytr_capped for exactly this reason.
The classical baselines read the same subsample, so the comparison is
like-for-like.

BOTH ARMS ARE SCORED HERE, but only when the whole trained set exists.
quantum_svm_trained needs theta_trained.npz for ALL FIVE folds -- see
trained_kernels_exist(). While those files were missing this script scored the
fixed arm alone, and that was a declared protocol deviation, because the sealed
primary_comparison names quantum_svm_trained and substituting the fixed arm
under that name would be misreporting. The deviation was CLOSED on 2026-09-06:
all five theta_trained.npz exist and quantum_svm_trained is scored at 0.8089.
Never edit protocol.yaml to make a substitution legal.

Reads  artifacts/grams/ptbxl_fold_k/pqk.npz            (fixed arm)
       artifacts/grams/ptbxl_fold_k/theta_trained.npz  (trained arm, all 5 or none)
       artifacts/clean/ptbxl/fold_k/data.npz   (for calibration and test labels)
Writes artifacts/results/metrics_ptbxl.json    (merged, not overwritten)
       artifacts/results/ptbxl_preds_quantum_svm_{fixed,trained}.npz
       artifacts/results/ptbxl_calibrated_input_quantum_svm_{fixed,trained}.npz

Expect to see: one line per fold, then the pooled AUROC.
"""

import json
import time

import numpy as np
from sklearn.metrics import roc_auc_score
from sklearn.svm import SVC

from common import (GRAMS_DIR, MANIFEST_PTBXL, PTBXL_DIR, RESULTS_DIR, SEED,
                    merge_models_into_metrics, need_file, rel, score)
from quantum_svm import SVM_C


def trained_kernels_exist(n_folds):
    """True only if EVERY fold has a trained kernel. A partial set is useless."""
    present = [(GRAMS_DIR / f"ptbxl_fold_{k}" / "theta_trained.npz").exists()
               for k in range(n_folds)]
    if any(present) and not all(present):
        missing = [k for k, ok in enumerate(present) if not ok]
        print(f"WARNING: theta_trained.npz missing for folds {missing}. Skipping "
              f"quantum_svm_trained -- a model scored on a subset of folds is "
              f"not comparable to one scored on all five.")
    return all(present)


def run_arm(name, n_folds, theta_trained=False):
    y_all, p_all, fold_all, per_fold_auroc = [], [], [], []
    y_ca_all, p_ca_all, fold_ca_all = [], [], []
    train_seconds = infer_seconds = kernel_seconds = 0.0
    n_infer = 0
    c_values = []

    for k in range(n_folds):
        kernel_file = "theta_trained.npz" if theta_trained else "pqk.npz"
        produced_by = ("python ml/src/trainable_kernel_ptbxl.py" if theta_trained
                       else "python ml/src/quantum_kernel_ptbxl.py")
        g = np.load(need_file(GRAMS_DIR / f"ptbxl_fold_{k}" / kernel_file,
                              produced_by), allow_pickle=True)
        clean = np.load(need_file(PTBXL_DIR / f"fold_{k}" / "data.npz",
                                  "python ml/src/clean_ptbxl.py"), allow_pickle=True)

        # Capped training labels from the kernel file; full calib/test from the
        # fold file. Mixing these up is the one way to get a silently wrong
        # number here, so the shapes are checked below.
        ytr = g["ytr_capped"]
        yca, yte = clean["yca"], clean["yte"]

        K_tr, K_ca_tr, K_te_tr = g["K_tr"], g["K_ca_tr"], g["K_te_tr"]
        if K_tr.shape[0] != len(ytr):
            raise SystemExit(
                f"fold {k}: kernel has {K_tr.shape[0]} training rows but "
                f"{len(ytr)} capped labels. Re-run quantum_kernel_ptbxl.py.")
        if K_te_tr.shape[0] != len(yte):
            raise SystemExit(
                f"fold {k}: kernel has {K_te_tr.shape[0]} test rows but "
                f"{len(yte)} test labels -- the kernel and the manifest disagree.")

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

        p_ca = model.predict_proba(K_ca_tr)[:, 1]

        per_fold_auroc.append(float(roc_auc_score(yte, p)))
        y_all.append(yte); p_all.append(p); fold_all.append(np.full(len(yte), k))
        y_ca_all.append(yca); p_ca_all.append(p_ca); fold_ca_all.append(np.full(len(yca), k))

        print(f"fold {k}: AUROC {per_fold_auroc[-1]:.4f}  "
              f"({len(ytr)} train, {len(yte)} test, c={float(g['c']):g})")

    y = np.concatenate(y_all)
    p = np.concatenate(p_all)
    fold = np.concatenate(fold_all)

    np.savez_compressed(RESULTS_DIR / f"ptbxl_preds_{name}.npz",
                        y=y, p=p, fold=fold, seed=SEED)
    np.savez_compressed(RESULTS_DIR / f"ptbxl_calibrated_input_{name}.npz",
                        y=np.concatenate(y_ca_all), p=np.concatenate(p_ca_all),
                        fold=np.concatenate(fold_ca_all), seed=SEED)

    m = score(y, p)
    m.update({
        "name": name,
        "family": "quantum",
        "feature_path": "portfolio_qubo_12",
        "auroc_lo": None,
        "auroc_hi": None,
        "auroc_per_fold": per_fold_auroc,
        "auroc_fold_sd": float(np.std(per_fold_auroc)),
        "train_seconds": round(train_seconds, 3),
        "infer_ms": round(1000.0 * infer_seconds / n_infer, 4),
        "kernel_seconds": round(kernel_seconds, 3),
        "total_seconds": round(train_seconds + kernel_seconds, 3),
        "bandwidth_c": c_values[0] if len(set(c_values)) == 1 else c_values,
        "energy_kwh": None,
        "n_train_per_fold": int(len(ytr)),
        "n_test_per_fold": int(len(yte)),
    })
    return m


def main() -> None:
    manifest_path = need_file(MANIFEST_PTBXL, "python ml/src/make_folds.py")
    with open(manifest_path) as fh:
        manifest = json.load(fh)

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    rows = []
    print("quantum_svm_fixed -- precomputed projected kernel, no learned angles")
    rows.append(run_arm("quantum_svm_fixed", manifest["n_folds"], theta_trained=False))
    print(f"pooled AUROC {rows[-1]['auroc']:.4f}\n")

    if trained_kernels_exist(manifest["n_folds"]):
        print("quantum_svm_trained -- kernel from learned rotation angles")
        rows.append(run_arm("quantum_svm_trained", manifest["n_folds"], theta_trained=True))
        print(f"pooled AUROC {rows[-1]['auroc']:.4f}\n")
    else:
        print("quantum_svm_trained -- SKIPPED, no theta_trained.npz on this arm.\n"
              "  The sealed primary_comparison names it, so run\n"
              "  ml/src/trainable_kernel_ptbxl.py to make the sealed test\n"
              "  computable on the headline arm.\n")

    out_path = merge_models_into_metrics(rows, manifest, panel_size=12,
                                         results_dir=RESULTS_DIR,
                                         filename="metrics_ptbxl.json")

    for row in rows:
        print(f"{row['name']:22s} AUROC {row['auroc']:.4f}  AUPRC {row['auprc']:.4f}  "
              f"sens {row['sensitivity']:.3f}  spec {row['specificity']:.3f}  "
              f"ECE {row['ece']:.3f}  kernel {row['kernel_seconds']:.1f}s")
    print(f"\nOK: merged {len(rows)} quantum row(s) into {rel(out_path)}")
    print("Confidence intervals are null until bootstrap_ci.py runs.")


if __name__ == "__main__":
    main()
