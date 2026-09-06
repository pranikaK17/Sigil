"""
Stage 7B -- Classical baselines, arm B (Parkinson's voice).

    python ml/src/baselines_parkinsons.py

The same six classical models as arms A and C, built by the same models()
factory in baselines.py and scored by the same code in common.py. A difference
between the arms therefore cannot be a difference in the model line-up or in
the metric -- only in the data.

THE FAIRNESS RULE. Both arms train on the SAME rows. Arm C needed a declared
4,000-row cap and had to read the subsample out of the kernel file so the two
arms could not disagree; arm B has 453 training rows and no cap, so every model
-- classical and quantum -- sees all of them. Nothing to reconcile here, but it
is worth stating because it is the thing that would invalidate the comparison
if it were ever untrue.

THE SPLIT IS GROUPED. Each subject contributed three recordings, so a row-level
split would put the same voice in train and test and every number here would be
meaningless. fold_manifest_parkinsons.json is grouped by subject `id`: 252
subjects over 756 rows, and no subject spans two splits.

Reads  artifacts/panels/parkinsons_fold_k.json
       artifacts/clean/parkinsons/fold_k/data.npz
Writes artifacts/results/metrics_parkinsons.json
       artifacts/results/parkinsons_preds_MODEL.npz

Expect to see: one line per model. Watch `dummy` -- it must sit near 0.500. If
it does not, the labels or the grouping are wrong and nothing else on the line
matters.
"""

import json
import time

import numpy as np
from sklearn.decomposition import PCA
from sklearn.metrics import roc_auc_score

from common import (MANIFEST_PARKINSONS, PANELS_DIR, PARKINSONS_DIR, RESULTS_DIR,
                    SEED, merge_models_into_metrics, need_file, rel, score)
from baselines import models


def load_fold(k):
    """Panel markers and PCA inputs for one fold, from cached artifacts only."""
    panel_path = need_file(PANELS_DIR / f"parkinsons_fold_{k}.json",
                           "python ml/src/qubo_select_parkinsons.py")
    with open(panel_path) as fh:
        panel = json.load(fh)
    cols = panel["selected_screened_idx"]

    d = np.load(need_file(PARKINSONS_DIR / f"fold_{k}" / "data.npz",
                          "python ml/src/clean_parkinsons.py"), allow_pickle=True)

    panel_X = (d["Xtr"][:, cols], d["Xca"][:, cols], d["Xte"][:, cols])

    # The PCA arm: 12 components of all 300 screened candidates, fitted on
    # TRAINING rows only. This is the hardest honest classical opponent --
    # classical dimensionality reduction to 12, then a classical kernel, which
    # is the closest classical mirror of what the quantum arm does.
    pca = PCA(n_components=12, random_state=SEED).fit(d["Xtr"])
    pca_X = (pca.transform(d["Xtr"]), pca.transform(d["Xca"]), pca.transform(d["Xte"]))

    return panel_X, pca_X, d["ytr"], d["yca"], d["yte"], panel["selected_names"]


def main() -> None:
    manifest_path = need_file(MANIFEST_PARKINSONS, "python ml/src/make_folds.py")
    with open(manifest_path) as fh:
        manifest = json.load(fh)

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    folds = {k: load_fold(k) for k in range(manifest["n_folds"])}
    print(f"Panel for fold 0: {', '.join(folds[0][5])}")
    print(f"Grouped by '{manifest.get('group_key', 'id')}' -- "
          f"{manifest.get('n_groups', '?')} subjects over "
          f"{manifest.get('n_rows', '?')} recordings")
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

        np.savez_compressed(RESULTS_DIR / f"parkinsons_preds_{name}.npz",
                            y=y, p=p, fold=fold, seed=SEED)
        np.savez_compressed(RESULTS_DIR / f"parkinsons_calibrated_input_{name}.npz",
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

    out_path = merge_models_into_metrics(rows, manifest, panel_size=12,
                                         results_dir=RESULTS_DIR,
                                         filename="metrics_parkinsons.json")
    print(f"\nOK: wrote {len(rows)} classical rows to {rel(out_path)}")
    print("Confidence intervals are null until bootstrap_ci.py runs.")


if __name__ == "__main__":
    main()
