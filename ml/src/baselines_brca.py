"""
Stage 7D -- Classical baselines, arm D (TCGA breast cancer subtype).

    python ml/src/baselines_brca.py

The same six classical models as arms A, B and C, built by the same models()
factory in baselines.py and scored by the same code in common.py. A difference
between the arms therefore cannot be a difference in the model line-up or in
the metric -- only in the data.

WHY THIS ARM MATTERS. Arm A runs the identical models on the identical assay
and every one of them returns 1.000, because separating four organs by gene
expression is a solved problem. Here the models are asked to separate Luminal A
from Luminal B WITHIN breast tissue -- the boundary that decides whether a
patient is offered chemotherapy -- and they come apart. That spread is what
makes a comparison mean anything, and it is the whole reason this arm exists.

THE FAIRNESS RULE. Every model trains on the SAME rows. Arm C needed a declared
4,000-row cap and had to read the subsample out of the kernel file so the arms
could not disagree; arm D has ~368 training rows and no cap, so every model --
classical and quantum -- sees all of them. Nothing to reconcile, but worth
stating, because it is the thing that would invalidate the comparison if it
were ever untrue.

THE SPLIT IS GROUPED, by TCGA patient barcode. One sample per patient today
(fetch_brca.py asserts it), but the manifest groups anyway so that if Xena ever
ships a second sample for someone they cannot land on opposite sides of a split.

Reads  artifacts/panels/brca_fold_k.json
       artifacts/clean/brca/fold_k/data.npz, screened.npz
Writes artifacts/results/metrics_brca.json
       artifacts/results/brca_preds_MODEL.npz

Expect to see: one line per model, AUROC roughly 0.85-0.95, and the models
DIFFERING from each other. Watch `dummy` -- it must sit near 0.500. If it does
not, the labels or the grouping are wrong and nothing else on the line matters.
"""

import json
import time

import numpy as np
from sklearn.decomposition import PCA
from sklearn.metrics import roc_auc_score

from baselines import models
from common import (BRCA_DIR, MANIFEST_BRCA, PANELS_DIR, RESULTS_DIR, SEED,
                    merge_models_into_metrics, need_file, rel, score)


def load_fold(k):
    """Panel markers and PCA inputs for one fold, from cached artifacts only."""
    panel_path = need_file(PANELS_DIR / f"brca_fold_{k}.json",
                           "python ml/src/qubo_select_brca.py")
    with open(panel_path) as fh:
        panel = json.load(fh)
    cols = panel["selected_screened_idx"]

    d = np.load(need_file(BRCA_DIR / f"fold_{k}" / "screened.npz",
                          "python ml/src/screen_brca.py"), allow_pickle=True)
    clean = np.load(need_file(BRCA_DIR / f"fold_{k}" / "data.npz",
                              "python ml/src/clean_brca.py"), allow_pickle=True)

    panel_X = (d["Xtr"][:, cols], d["Xca"][:, cols], d["Xte"][:, cols])

    # The PCA arm: 12 components of all 300 screened candidates, fitted on
    # TRAINING rows only. This is the hardest honest classical opponent --
    # classical dimensionality reduction to 12, then a classical kernel, which
    # is the closest classical mirror of what the quantum arm does. On arm C it
    # is the model that beats the quantum arm, so it is not a straw man.
    pca = PCA(n_components=12, random_state=SEED).fit(d["Xtr"])
    pca_X = (pca.transform(d["Xtr"]), pca.transform(d["Xca"]), pca.transform(d["Xte"]))

    return (panel_X, pca_X, clean["ytr"], clean["yca"], clean["yte"],
            panel["selected_names"])


def main() -> None:
    with open(need_file(MANIFEST_BRCA, "python ml/src/make_folds.py")) as fh:
        manifest = json.load(fh)

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    folds = {k: load_fold(k) for k in range(manifest["n_folds"])}
    print(f"Arm D -- {manifest['task']}, positive class "
          f"{manifest['positive_class']}")
    print(f"Panel for fold 0: {', '.join(folds[0][5])}")
    print(f"Grouped by '{manifest.get('group_key')}' -- "
          f"{manifest.get('n_groups')} patients over "
          f"{manifest.get('n_samples')} samples")
    print(f"Training on {len(folds[0][2])} rows; testing on {len(folds[0][4])}\n")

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
            y_all.append(yte); p_all.append(p); fold_all.append(np.full(len(yte), k))
            y_ca_all.append(yca); p_ca_all.append(p_ca)
            fold_ca_all.append(np.full(len(yca), k))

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
              f"Check the labels and the grouping before trusting anything above.")

    spread = max(r["auroc"] for r in rows if r["name"] != "dummy") - \
             min(r["auroc"] for r in rows if r["name"] != "dummy")
    print(f"\nspread between non-dummy models: {spread:.4f}")
    print("A spread near zero would mean this arm saturates like arm A and "
          "cannot rank methods either.")

    out_path = merge_models_into_metrics(rows, manifest, panel_size=12,
                                         results_dir=RESULTS_DIR,
                                         filename="metrics_brca.json")
    print(f"\nOK: wrote {len(rows)} classical rows to {rel(out_path)}")
    print("Confidence intervals are null until bootstrap_ci.py runs.")
    print("    next: python ml/src/quantum_svm_brca.py")


if __name__ == "__main__":
    main()
