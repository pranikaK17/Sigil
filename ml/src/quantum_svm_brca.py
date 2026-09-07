"""
Stage 8D -- Quantum SVM, arm D (TCGA breast cancer subtype).

    python ml/src/quantum_svm_brca.py

Fits an SVM on the cached projected quantum kernel. NO CIRCUITS RUN HERE --
quantum_kernel_brca.py and trainable_kernel_brca.py already did
that and saved the gram blocks.

Scored by the same code in common.py as every classical model on every arm, so
a difference between arms cannot be a difference in the metric.

NO TRAINING CAP ON THIS ARM, so labels come straight from data.npz and line up
with K_tr by construction. Arm C has to read its labels out of the kernel file
because it caps training at 4,000 rows; here the shapes are checked instead, so
a mismatch fails loudly rather than scoring a silently misaligned model.

WHAT TO WATCH ON THIS ARM. The classical models sit within 0.006 of each other,
so any quantum-vs-classical gap here is small by construction and the honest
report is the ranking, not the sealed pairwise test alone. See
docs/brca_label_audit.md for what this arm's label can and cannot support.

quantum_svm_trained is scored only if EVERY fold has a trained kernel. A model
scored on a subset of folds is not comparable to one scored on all five, so a
partial set is skipped rather than averaged.

Reads  artifacts/grams/brca_fold_k/pqk.npz
       artifacts/grams/brca_fold_k/theta_trained.npz   (optional)
       artifacts/clean/parkinsons/fold_k/data.npz
Writes artifacts/results/metrics_brca.json    (merged, not overwritten)
       artifacts/results/brca_preds_MODEL.npz

Expect to see: one line per fold, then the pooled AUROC.
"""

import json
import time

import numpy as np
from sklearn.metrics import roc_auc_score
from sklearn.svm import SVC

from common import (BRCA_DIR, GRAMS_DIR, MANIFEST_BRCA, RESULTS_DIR, SEED,
                    merge_models_into_metrics, need_file, rel, score)
from quantum_svm import SVM_C


def trained_kernels_exist(n_folds):
    """True only if EVERY fold has a trained kernel. A partial set is useless."""
    present = [(GRAMS_DIR / f"brca_fold_{k}" / "theta_trained.npz").exists()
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
        produced_by = ("python ml/src/trainable_kernel_brca.py" if theta_trained
                       else "python ml/src/quantum_kernel_brca.py")
        g = np.load(need_file(GRAMS_DIR / f"brca_fold_{k}" / kernel_file,
                              produced_by), allow_pickle=True)
        d = np.load(need_file(BRCA_DIR / f"fold_{k}" / "data.npz",
                              "python ml/src/clean_brca.py"), allow_pickle=True)

        ytr, yca, yte = d["ytr"], d["yca"], d["yte"]
        K_tr, K_ca_tr, K_te_tr = g["K_tr"], g["K_ca_tr"], g["K_te_tr"]

        # There is no cap on this arm, so these must line up exactly. If they
        # do not, the kernel and the fold file disagree and every number below
        # would be silently wrong.
        if K_tr.shape[0] != len(ytr):
            raise SystemExit(
                f"fold {k}: kernel has {K_tr.shape[0]} training rows but "
                f"{len(ytr)} labels. Re-run {produced_by}.")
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
        y_ca_all.append(yca); p_ca_all.append(p_ca)
        fold_ca_all.append(np.full(len(yca), k))

        print(f"fold {k}: AUROC {per_fold_auroc[-1]:.4f}  "
              f"({len(ytr)} train, {len(yte)} test, c={float(g['c']):g})")

    y = np.concatenate(y_all)
    p = np.concatenate(p_all)
    fold = np.concatenate(fold_all)

    np.savez_compressed(RESULTS_DIR / f"brca_preds_{name}.npz",
                        y=y, p=p, fold=fold, seed=SEED)
    np.savez_compressed(RESULTS_DIR / f"brca_calibrated_input_{name}.npz",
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
    manifest_path = need_file(MANIFEST_BRCA, "python ml/src/make_folds.py")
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
              "  Run ml/src/trainable_kernel_brca.py to make the sealed\n"
              "  comparison computable here.\n")

    out_path = merge_models_into_metrics(rows, manifest, panel_size=12,
                                         results_dir=RESULTS_DIR,
                                         filename="metrics_brca.json")

    for row in rows:
        print(f"{row['name']:22s} AUROC {row['auroc']:.4f}  AUPRC {row['auprc']:.4f}  "
              f"sens {row['sensitivity']:.3f}  spec {row['specificity']:.3f}  "
              f"ECE {row['ece']:.3f}  kernel {row['kernel_seconds']:.1f}s")
    print(f"\nOK: merged {len(rows)} quantum row(s) into {rel(out_path)}")
    print("Confidence intervals are null until bootstrap_ci.py runs.")


if __name__ == "__main__":
    main()
