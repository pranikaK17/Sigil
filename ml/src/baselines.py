"""
Stage 8 -- Classical baselines on the selected panel.  (Day 2, member task M3.)

    python ml/src/baselines.py

Runs the five classical models named in commitment/protocol.yaml, plus the PCA
arm, over all five folds. Every model sees THE SAME 12 markers and THE SAME
folds as the quantum arm will. That is the entire reason these numbers are
worth anything: if the quantum kernel later scores higher, the only thing that
changed is the kernel, not the features and not the split.

The PCA arm is deliberately different -- 12 principal components of the 300
screened candidates, fitted on training rows only. It is there to answer the
dimensionality-reduction requirement, and to make the deployment argument: a
principal component is a weighted blend of hundreds of genes and cannot be
ordered as a lab test, whereas 12 named markers can.

Predictions are pooled across folds. The fold manifest guarantees every patient
is tested exactly once, so the pooled column is one honest prediction per
patient and AUROC over it is a single number rather than an average of five.
Per-fold values are reported too, because the spread matters.

Confidence intervals are NOT computed here. bootstrap_ci.py fills auroc_lo and
auroc_hi on Day 3 using paired resample indices shared across models, which is
the only way the model-vs-model comparison is valid. Until then those fields
are null -- not zero, not a guess.

Reads  artifacts/panels/fold_k.json   (run qubo_select.py first)
Writes artifacts/results/metrics.json
       artifacts/results/preds_MODEL.npz  (y, p, fold)

Expect to see: six model lines, each with an AUROC. dummy must land near 0.500
-- if it does not, something is wrong with the labels, not with the model.
"""

import json
import time

import numpy as np
from sklearn.decomposition import PCA
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.svm import SVC

# score/ECE/at_fixed_rate live in common.py so that the quantum arm in
# quantum_svm.py is scored by byte-identical code. If the two arms used
# different metric implementations, a difference between them could be the
# metric rather than the model.
from common import (CLEAN_DIR, PANELS_DIR, RESULTS_DIR, SEED, load_manifest,
                    merge_models_into_metrics, need_file, rel, score)


def models():
    """The sealed classical line-up. Fresh instance per fold, seed fixed."""
    return {
        "dummy": lambda: DummyClassifier(strategy="stratified", random_state=SEED),
        "logistic_regression": lambda: LogisticRegression(max_iter=1000, random_state=SEED),
        "linear_svm": lambda: SVC(kernel="linear", probability=True, random_state=SEED),
        "rbf_svm": lambda: SVC(kernel="rbf", probability=True, random_state=SEED),
        "random_forest": lambda: RandomForestClassifier(n_estimators=300, random_state=SEED),
        "pca12_rbf_svm": lambda: SVC(kernel="rbf", probability=True, random_state=SEED),
    }


def load_fold(k):
    """Panel markers and PCA inputs for one fold, all from cached artifacts."""
    panel_path = need_file(PANELS_DIR / f"fold_{k}.json", "python ml/src/qubo_select.py")
    with open(panel_path) as fh:
        panel = json.load(fh)
    cols = panel["selected_screened_idx"]

    d = np.load(need_file(CLEAN_DIR / f"fold_{k}" / "screened.npz", "python ml/src/screen.py"),
                allow_pickle=True)
    clean = np.load(need_file(CLEAN_DIR / f"fold_{k}" / "data.npz", "python ml/src/clean.py"),
                    allow_pickle=True)

    panel_X = (d["Xtr"][:, cols], d["Xca"][:, cols], d["Xte"][:, cols])
    # PCA arm: 12 components of the 300 candidates, fitted on training rows only.
    pca = PCA(n_components=12, random_state=SEED).fit(d["Xtr"])
    pca_X = (pca.transform(d["Xtr"]), pca.transform(d["Xca"]), pca.transform(d["Xte"]))

    return panel_X, pca_X, clean["ytr"], clean["yca"], clean["yte"], panel["selected_names"]


def main() -> None:
    manifest = load_manifest()
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    folds = {k: load_fold(k) for k in range(manifest["n_folds"])}
    panel_names = folds[0][5]
    print(f"Panel for fold 0: {', '.join(panel_names)}\n")

    rows = []
    for name, make in models().items():
        y_all, p_all, fold_all, per_fold_auroc = [], [], [], []
        y_ca_all, p_ca_all, fold_ca_all = [], [], []
        train_seconds = 0.0
        infer_seconds = 0.0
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

            # Calibration-split predictions, cached for calibrate.py. The
            # calibration set exists so a calibrator is never fitted on test rows.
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

        # Cached for bootstrap_ci.py and significance.py -- the paired bootstrap
        # needs every model's predictions on the identical patient ordering.
        np.savez_compressed(RESULTS_DIR / f"preds_{name}.npz", y=y, p=p, fold=fold, seed=SEED)
        np.savez_compressed(RESULTS_DIR / f"calibrated_input_{name}.npz",
                            y=np.concatenate(y_ca_all), p=np.concatenate(p_ca_all),
                            fold=np.concatenate(fold_ca_all), seed=SEED)

        m = score(y, p)
        m.update({
            "name": name,
            "family": "classical",
            "feature_path": "pca_12" if name == "pca12_rbf_svm" else "portfolio_qubo_12",
            "auroc_lo": None,     # filled by bootstrap_ci.py on Day 3
            "auroc_hi": None,
            "auroc_per_fold": per_fold_auroc,
            "auroc_fold_sd": float(np.std(per_fold_auroc)),
            "train_seconds": round(train_seconds, 3),
            "infer_ms": round(1000.0 * infer_seconds / n_infer, 4),
            "energy_kwh": None,   # filled by stage 14 cost accounting
        })
        rows.append(m)

        print(f"{name:22s} AUROC {m['auroc']:.3f}  AUPRC {m['auprc']:.3f}  "
              f"sens {m['sensitivity']:.3f}  spec {m['specificity']:.3f}  "
              f"F1 {m['f1']:.3f}  ECE {m['ece']:.3f}")

    dummy = next(r for r in rows if r["name"] == "dummy")
    if not 0.35 <= dummy["auroc"] <= 0.65:
        print(f"\nWARNING: dummy AUROC is {dummy['auroc']:.3f}, not near 0.500. "
              f"Stop and check the labels before trusting anything above.")

    # Merge rather than overwrite: quantum_svm.py adds the quantum rows to
    # this same file, and significance.py fills primary_comparison.
    out_path = merge_models_into_metrics(rows, manifest, len(panel_names), RESULTS_DIR)

    print(f"\nOK: wrote {rel(out_path)} and {rel(RESULTS_DIR)}/preds_*.npz")
    print("Confidence intervals are null until bootstrap_ci.py runs on Day 3.")


if __name__ == "__main__":
    main()
