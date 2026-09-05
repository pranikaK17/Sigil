"""
Stage 7C -- Classical baselines, arm C (PTB-XL ECG).

    python ml/src/baselines_ptbxl.py

The same six classical models as arm A, scored by the same code in common.py,
on arm C's panel.

THE FAIRNESS RULE THIS FILE EXISTS TO ENFORCE. The quantum kernel on arm C is
built from a declared 4,000-row training subsample (see
quantum_kernel_ptbxl.py for why). These baselines train on THE IDENTICAL ROWS,
read from train_subsample inside pqk.npz -- not on the full 13,077-row pool.

If the classical arm trained on 13,077 rows and the quantum arm on 4,000, a
difference between them would measure training-set size and nothing else, and
the primary comparison would be worthless. So this script REFUSES to run until
the kernel exists, because the kernel file is where the shared subsample is
defined.

The test set is the full ~4,356 recordings per fold, untouched, for both arms.

Reads  artifacts/grams/ptbxl_fold_k/pqk.npz   (run quantum_kernel_ptbxl.py first)
       artifacts/panels/ptbxl_fold_k.json
       artifacts/clean/ptbxl/fold_k/data.npz
Writes artifacts/results/metrics_ptbxl.json
       artifacts/results/ptbxl_preds_MODEL.npz

Expect to see: one line per model. Watch `dummy` -- it must sit near 0.500. If
it does not, the labels are wrong and nothing else on the line matters.
"""

import json
import time

import numpy as np
from sklearn.decomposition import PCA
from sklearn.metrics import roc_auc_score

from common import (GRAMS_DIR, MANIFEST_PTBXL, PANELS_DIR, PTBXL_DIR, RESULTS_DIR,
                    SEED, merge_models_into_metrics, need_file, rel, score)
from baselines import models


def load_fold(k):
    """Panel and PCA inputs for one fold, on the shared capped training rows."""
    panel_path = need_file(PANELS_DIR / f"ptbxl_fold_{k}.json",
                           "python ml/src/qubo_select_ptbxl.py")
    with open(panel_path) as fh:
        panel = json.load(fh)
    cols = panel["selected_screened_idx"]

    clean = np.load(need_file(PTBXL_DIR / f"fold_{k}" / "data.npz",
                              "python ml/src/clean_ptbxl.py"), allow_pickle=True)

    # The shared cap. Read from the kernel file so both arms cannot disagree.
    g = np.load(need_file(GRAMS_DIR / f"ptbxl_fold_{k}" / "pqk.npz",
                          "python ml/src/quantum_kernel_ptbxl.py"), allow_pickle=True)
    sub = g["train_subsample"]

    Xtr_all, Xte_all = clean["Xtr"], clean["Xte"]
    ytr = clean["ytr"][sub]
    yte = clean["yte"]

    if len(ytr) != g["K_tr"].shape[0]:
        raise SystemExit(
            f"fold {k}: subsample has {len(ytr)} rows but the kernel has "
            f"{g['K_tr'].shape[0]}. Re-run quantum_kernel_ptbxl.py.")

    Xca_all = clean["Xca"]
    yca = clean["yca"]

    panel_X = (Xtr_all[sub][:, cols], Xca_all[:, cols], Xte_all[:, cols])
    # PCA arm: 12 components of all candidates, fitted on the capped TRAIN rows only.
    pca = PCA(n_components=12, random_state=SEED).fit(Xtr_all[sub])
    pca_X = (pca.transform(Xtr_all[sub]), pca.transform(Xca_all), pca.transform(Xte_all))

    return panel_X, pca_X, ytr, yca, yte, panel["selected_names"]


def main() -> None:
    manifest_path = need_file(MANIFEST_PTBXL, "python ml/src/make_folds.py")
    with open(manifest_path) as fh:
        manifest = json.load(fh)

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    folds = {k: load_fold(k) for k in range(manifest["n_folds"])}
    panel_names = folds[0][5]
    print(f"Panel for fold 0: {', '.join(panel_names)}")
    print(f"Training on the shared capped subsample: {len(folds[0][2])} rows; "
          f"testing on {len(folds[0][4])} rows\n")

    rows = []
    for name, make in models().items():
        y_all, p_all, fold_all, per_fold_auroc = [], [], [], []
        y_ca_all, p_ca_all, fold_ca_all = [], [], []
        train_seconds = infer_seconds = 0.0
        n_infer = 0

        for k in range(manifest["n_folds"]):
            (Xtr_p, Xca_p, Xte_p), (Xtr_c, Xca_c, Xte_c), ytr, yca, yte, _ = folds[k]
            Xtr, Xca, Xte = ((Xtr_c, Xca_c, Xte_c) if name == "pca12_rbf_svm"
                             else (Xtr_p, Xca_p, Xte_p))

            model = make()
            t0 = time.perf_counter()
            model.fit(Xtr, ytr)
            train_seconds += time.perf_counter() - t0

            t0 = time.perf_counter()
            p = model.predict_proba(Xte)[:, 1]
            infer_seconds += time.perf_counter() - t0
            n_infer += len(yte)

            p_ca = model.predict_proba(Xca)[:, 1]

            per_fold_auroc.append(float(roc_auc_score(yte, p)))
            y_all.append(yte)
            p_all.append(p)
            fold_all.append(np.full(len(yte), k))
            y_ca_all.append(yca); p_ca_all.append(p_ca)
            fold_ca_all.append(np.full(len(yca), k))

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
            "family": "classical",
            "feature_path": "pca_12" if name == "pca12_rbf_svm" else "portfolio_qubo_12",
            "auroc_lo": None,
            "auroc_hi": None,
            "auroc_per_fold": per_fold_auroc,
            "auroc_fold_sd": float(np.std(per_fold_auroc)),
            "train_seconds": round(train_seconds, 3),
            "infer_ms": round(1000.0 * infer_seconds / n_infer, 4),
            "energy_kwh": None,
            "n_train_per_fold": int(len(folds[0][2])),
            "n_test_per_fold": int(len(folds[0][4])),
        })
        rows.append(m)

        print(f"{name:22s} AUROC {m['auroc']:.4f}  AUPRC {m['auprc']:.4f}  "
              f"sens {m['sensitivity']:.3f}  spec {m['specificity']:.3f}  "
              f"F1 {m['f1']:.3f}  ECE {m['ece']:.3f}")

    dummy = next(r for r in rows if r["name"] == "dummy")
    if not 0.35 <= dummy["auroc"] <= 0.65:
        print(f"\nWARNING: dummy AUROC is {dummy['auroc']:.3f}, not near 0.500. "
              f"Check the labels before trusting anything above.")

    out_path = merge_models_into_metrics(rows, manifest, panel_size=12,
                                         results_dir=RESULTS_DIR,
                                         filename="metrics_ptbxl.json")
    print(f"\nOK: wrote {len(rows)} classical rows to {rel(out_path)}")
    print("Confidence intervals are null until bootstrap_ci.py runs.")


if __name__ == "__main__":
    main()
