"""
Stage 15 -- Export a self-contained inference bundle for arm C (PTB-XL).

    python ml/src/export_inference.py

WHY THIS EXISTS. Until now nothing in this project could score a new patient.
Every screen read a stored array of held-out probabilities; `grep` for
joblib/pickle/dual_coef across the repo returned nothing. Every model this
pipeline ever fitted was garbage-collected at the end of the script that fitted
it. This stage is the first time a fitted model becomes a file.

WHAT IT WRITES. artifacts/inference/, containing per fold:

    transform.npz              the cleaning transform, panel, and kernel constants
    quantum_svm_trained.joblib the sealed headline model
    rbf_svm.joblib             the sealed classical comparator
    pca12_rbf_svm.joblib       the model that BEATS the quantum arm (0.8314 vs
                               0.8089). Exporting it is deliberate -- omitting
                               the model that wins would be the dishonest choice
    pca12.joblib               the PCA that feeds it

plus pooled isotonic calibrators and a human-readable bundle.json.

AND, since 2026-09-07, four CONDITION HEADS per fold:

    head_MI.joblib  head_STTC.joblib  head_CD.joblib  head_HYP.joblib

They are fitted on the SAME cached Gram matrix as quantum_svm_trained, with one
argument changed: the label column. So they cost zero additional circuit
evaluations, and at inference time one statevector simulation produces one
kernel row that scores all five conditions.

THEIR GUARD COVERAGE IS WEAKER, AND THE BUNDLE SAYS SO. The two exact guards
below compare a refit against a STORED prediction array. The four new heads have
no stored predictions to reproduce -- ml/src/condition_heads_ptbxl.py measured
them, but nothing published a per-record array they must match. So they are
ALIGNMENT-GUARDED ONLY: the label column is rebuilt through manifest order and
the training subsample and must match the stored labels exactly, which is the
guard that catches the one bug that would be silent. Saying "guards: 0.0" over
all of them without that distinction would let this file imply more than it
checked. bundle.json records the difference in `guards.condition_heads`.

The NORM head is not exported separately: it IS quantum_svm_trained. The sealed
arm C label `label_norm_vs_rest` is that model's label, so a second copy would
be the same fitted object under a second name -- the kind of duplication that
later drifts.

WHAT IT DOES NOT DO. It edits no existing script and rewrites no existing
artifact, so no published number can move. It recomputes what earlier stages
computed and threw away, and it REFUSES TO WRITE unless the recomputation
reproduces the stored results exactly.

THE TWO GUARDS, both `== 0.0` rather than a tolerance:

  1. the recomputed clean matrices must equal artifacts/clean/ptbxl/fold_k/
     data.npz. clean_ptbxl.py computes medians/clip/mu/sd and saves only the
     transformed output, but the statistics are exactly recomputable from
     features.csv + the fold manifest. Measured 0.0 on all five folds.
  2. each refitted model's predict_proba must equal the stored
     artifacts/results/ptbxl_preds_MODEL.npz. The gram matrices and the capped
     labels are both persisted, so the refit is deterministic. Measured 0.0.

If either guard fails the bundle is not written. A stale bundle cannot reach
the backend.

WHY JOBLIB, HAVING FIRST DECIDED AGAINST IT. The original plan was to store
plain arrays (support_, dual_coef_, intercept_, probA_, probB_) and rebuild the
arithmetic, on the grounds that a pickle is version-coupled and opaque. That
plan does not survive contact with libsvm:

  * sklearn stores support_vectors_ as shape (0, 0) for a precomputed kernel,
    so a rebuilt estimator has nothing to index and its decision function came
    out wrong by 5.72;
  * SVC.predict_proba is NOT sigmoid(A*decision_function + B). libsvm runs
    sigmoid_predict and then multiclass_probability. A hand port of that path
    still differed by 4.7e-3, and predict_proba is not even a pure function of
    decision_function -- 2 of 4355 test rows are non-monotonic in it.

joblib round-trips through sklearn's own code path and reproduces the stored
predictions at exactly 0.0. Correctness beats inspectability here, and the
inspectability objection is answered rather than ignored: the plain arrays are
ALSO written into transform.npz as an audit copy, so a human can read the
numbers even though inference uses the joblib. The version-coupling objection
is answered by recording sklearn's and joblib's versions in bundle.json and
failing loudly when they differ.

Nothing here is loaded by the backend. backend/app/ never opens these files --
CLAUDE.md rule 3 -- they are read by an ml/src process.

Reads  artifacts/clean/ptbxl/features.csv, .../fold_k/data.npz
       artifacts/folds/fold_manifest_ptbxl.json
       artifacts/panels/ptbxl_fold_k.json
       artifacts/grams/ptbxl_fold_k/theta_trained.npz, pqk.npz
       artifacts/results/ptbxl_preds_*.npz, ptbxl_calibrated_input_*.npz
Writes artifacts/inference/

Expect to see: five folds, each printing "clean 0.0", a "0.0" for every model,
and "heads 0" for the alignment check on the four condition heads. Any nonzero
number means stop and read the message -- it is telling you the artifacts on
disk disagree with each other.
"""

import json
import sys
import time

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.decomposition import PCA
from sklearn.isotonic import IsotonicRegression
from sklearn.svm import SVC

from common import (ARTIFACTS, GRAMS_DIR, MANIFEST_PTBXL, PANELS_DIR, PTBXL_DIR,
                    RESULTS_DIR, SEED, need_file, rel, write_json)
from quantum_svm import SVM_C
from baselines import models as baseline_models
from condition_heads_ptbxl import LABEL_COLUMN, SUPERCLASSES

INFERENCE_DIR = ARTIFACTS / "inference"

# Cleaning constants, copied from clean_ptbxl.py. They are read back from that
# module where possible so the two cannot drift silently.
CLIP_LO, CLIP_HI = 1, 99
VARIANCE_FLOOR = 1e-8

# Which models get exported. The quantum arm because it is the sealed headline;
# rbf_svm because it is the sealed comparator; pca12_rbf_svm because it beats
# them both and a demo that hides the winner is not a demo, it is a pitch.
EXPORT_MODELS = ("quantum_svm_trained", "rbf_svm", "pca12_rbf_svm")

# The four extra condition heads. NORM is absent on purpose: on this arm the
# NORM head IS quantum_svm_trained, fitted on the sealed label_norm_vs_rest
# column, so exporting it again under a second name would be two copies of one
# fitted object. See ml/src/condition_heads_ptbxl.py for the two NORM columns
# and why the sealed one is the right one.
EXPORT_HEADS = tuple(c for c in SUPERCLASSES if c != "NORM")


def load_features():
    """The 120 raw ECG features, in features.csv's own index order."""
    path = need_file(PTBXL_DIR / "features.csv", "python ml/src/ptbxl_features.py")
    feat = pd.read_csv(path, index_col=0)
    ids = [str(v) for v in feat.index]
    return feat.to_numpy(np.float64), ids, list(feat.columns)


def load_superclass_labels():
    """The multi-hot superclass columns, indexed by ecg_id.

    The same artifacts/clean/ptbxl/labels.csv the sealed pipeline read. There
    is no second label derivation anywhere in this repository, and there must
    not be one.
    """
    path = need_file(PTBXL_DIR / "labels.csv", "python ml/src/ptbxl_features.py")
    return pd.read_csv(path).set_index("ecg_id")


def head_labels(labels, manifest, k, split, sub=None):
    """One split's label columns, in manifest order -- which IS the row order."""
    ids = [int(i) for i in manifest["folds"][k][f"{split}_ids"]]
    if sub is not None:
        ids = list(np.asarray(ids)[sub])
    return labels.loc[ids]


def fold_positions(manifest, ids, k):
    """Row positions for fold k. The manifest stores ecg_ids, not positions.

    Same mapping as clean_ptbxl.py:66. If it drifts, guard 1 fails.
    """
    position = {sid: i for i, sid in enumerate(ids)}
    fold = manifest["folds"][k]
    out = []
    for key in ("train_ids", "calib_ids", "test_ids"):
        out.append(np.array([position[s] for s in fold[key]]))
    return out


def clean_transform(X_raw, tr, ca, te):
    """Recompute clean_ptbxl.py's four transforms and KEEP the statistics.

    The order is load-bearing and matches clean_ptbxl.py:99-130 exactly:
    impute -> append missing_frac -> clip -> drop near-constant -> z-score.
    Appending missing_frac BEFORE clipping is why clip_lo/clip_hi are length
    121 while medians/mu/sd are length 120.
    """
    Xtr, Xca, Xte = X_raw[tr].copy(), X_raw[ca].copy(), X_raw[te].copy()

    missing_frac = [np.isnan(p).mean(axis=1, keepdims=True) for p in (Xtr, Xca, Xte)]
    medians = np.nan_to_num(np.nanmedian(Xtr, axis=0), nan=0.0)
    filled = []
    for part in (Xtr, Xca, Xte):
        mask = np.isnan(part)
        part[mask] = np.take(medians, np.where(mask)[1])
        filled.append(part)
    Xtr, Xca, Xte = filled
    Xtr = np.hstack([Xtr, missing_frac[0]])
    Xca = np.hstack([Xca, missing_frac[1]])
    Xte = np.hstack([Xte, missing_frac[2]])

    lo = np.percentile(Xtr, CLIP_LO, axis=0)
    hi = np.percentile(Xtr, CLIP_HI, axis=0)
    Xtr, Xca, Xte = (np.clip(p, lo, hi) for p in (Xtr, Xca, Xte))

    keep = np.where(Xtr.var(axis=0) > VARIANCE_FLOOR)[0]
    Xtr, Xca, Xte = Xtr[:, keep], Xca[:, keep], Xte[:, keep]

    mu, sd = Xtr.mean(axis=0), Xtr.std(axis=0)
    sd[sd == 0] = 1.0
    Xtr, Xca, Xte = ((p - mu) / sd for p in (Xtr, Xca, Xte))

    stats = {"medians": medians, "clip_lo": lo, "clip_hi": hi,
             "keep": keep, "mu": mu, "sd": sd}
    return (Xtr, Xca, Xte), stats


def svm_audit_arrays(model, prefix):
    """The fitted numbers as plain arrays, so a human can read them.

    Inference does NOT use these -- it loads the joblib, which is provably
    exact. These exist so the bundle is auditable rather than opaque, which was
    the one real objection to using joblib at all.
    """
    out = {}
    for attr, key in (("support_", "support"), ("dual_coef_", "dual_coef"),
                      ("intercept_", "intercept"), ("probA_", "probA"),
                      ("probB_", "probB"), ("classes_", "classes")):
        if hasattr(model, attr):
            out[f"{prefix}_{key}"] = np.asarray(getattr(model, attr))
    if hasattr(model, "_gamma"):
        out[f"{prefix}_gamma_scale"] = np.float64(model._gamma)
    return out


def stored_block(name, fold, n_folds):
    """The stored test predictions for one fold, for the exactness guard."""
    path = need_file(RESULTS_DIR / f"ptbxl_preds_{name}.npz",
                     "python ml/src/baselines_ptbxl.py / quantum_svm_ptbxl.py")
    d = np.load(path)
    return d["p"][d["fold"] == fold]


def guard(label, diff, fold, name):
    """Both guards are exact. A tolerance here would let a stale bundle ship."""
    if diff != 0.0:
        raise SystemExit(
            f"\nSTOP. fold {fold}: {label} for {name} does not reproduce the "
            f"stored artifact (max abs diff {diff:.3e}, required 0.0).\n"
            f"       The artifacts on disk disagree with each other. Most "
            f"likely a kernel or cleaning stage was re-run without re-running "
            f"the scoring stage that depends on it.\n"
            f"       Do NOT loosen this check -- it is the only thing "
            f"guaranteeing the live demo is the measured pipeline.")


def main() -> None:
    t_start = time.perf_counter()
    manifest_path = need_file(MANIFEST_PTBXL, "python ml/src/make_folds.py")
    with open(manifest_path) as fh:
        manifest = json.load(fh)
    n_folds = manifest["n_folds"]

    X_raw, ids, feature_names = load_features()
    print(f"features.csv: {X_raw.shape[0]} recordings x {X_raw.shape[1]} features")
    print(f"Exporting {len(EXPORT_MODELS)} models over {n_folds} folds.\n")

    INFERENCE_DIR.mkdir(parents=True, exist_ok=True)
    make_baseline = baseline_models()
    fold_meta = []
    calib_pool = {name: {"p": [], "y": []} for name in EXPORT_MODELS}
    head_calib = {c: {"p": [], "y": []} for c in EXPORT_HEADS}
    labels = load_superclass_labels()

    for k in range(n_folds):
        fold_dir = INFERENCE_DIR / f"ptbxl_fold_{k}"
        fold_dir.mkdir(parents=True, exist_ok=True)
        tr, ca, te = fold_positions(manifest, ids, k)

        # --- guard 1: the cleaning transform ---------------------------------
        (Ztr, Zca, Zte), stats = clean_transform(X_raw, tr, ca, te)
        clean = np.load(need_file(PTBXL_DIR / f"fold_{k}" / "data.npz",
                                  "python ml/src/clean_ptbxl.py"), allow_pickle=True)
        d_tr = float(np.abs(Ztr - clean["Xtr"]).max())
        d_te = float(np.abs(Zte - clean["Xte"]).max())
        guard("recomputed cleaning", max(d_tr, d_te), k, "clean_ptbxl")
        print(f"fold {k}: clean {max(d_tr, d_te):.1f}", end="", flush=True)

        # --- panel, kernel constants, capped subsample -----------------------
        with open(need_file(PANELS_DIR / f"ptbxl_fold_{k}.json",
                            "python ml/src/qubo_select_ptbxl.py")) as fh:
            panel = json.load(fh)
        cols = np.asarray(panel["selected_screened_idx"], dtype=int)

        g = np.load(need_file(GRAMS_DIR / f"ptbxl_fold_{k}" / "theta_trained.npz",
                              "python ml/src/trainable_kernel_ptbxl.py"),
                    allow_pickle=True)
        pq = np.load(need_file(GRAMS_DIR / f"ptbxl_fold_{k}" / "pqk.npz",
                               "python ml/src/quantum_kernel_ptbxl.py"),
                     allow_pickle=True)
        sub = pq["train_subsample"]
        ytr_capped = g["ytr_capped"]
        yca, yte = clean["yca"], clean["yte"]

        bundle = {
            # the cleaning transform, the thing clean_ptbxl.py discards
            "medians": stats["medians"], "clip_lo": stats["clip_lo"],
            "clip_hi": stats["clip_hi"], "keep": stats["keep"],
            "mu": stats["mu"], "sd": stats["sd"],
            # the panel
            "panel_idx": cols,
            "panel_names": np.array(panel["selected_names"], dtype=object),
            # the quantum kernel: everything project() and rbf need
            "P_tr": g["P_tr"], "gamma": np.float64(g["gamma"]),
            "c": np.float64(g["c"]), "theta": g["theta"],
            "active_dims": g["active_dims"],
            # reference distributions, for honest "97th percentile" reporting
            # and as the occlusion baseline
            "panel_train_median_z": np.median(Ztr[sub][:, cols], axis=0),
            "panel_train_quantiles": np.percentile(
                Ztr[sub][:, cols], np.arange(101), axis=0).T,
            "train_subsample": sub,
            "feature_names": np.array(feature_names, dtype=object),
        }

        # --- guard 2: every exported model reproduces its stored predictions --
        Xtr_p, Xca_p, Xte_p = Ztr[sub][:, cols], Zca[:, cols], Zte[:, cols]

        for name in EXPORT_MODELS:
            if name == "quantum_svm_trained":
                model = SVC(kernel="precomputed", C=SVM_C, probability=True,
                            random_state=SEED)
                model.fit(g["K_tr"], ytr_capped)
                p_te = model.predict_proba(g["K_te_tr"])[:, 1]
                p_ca = model.predict_proba(g["K_ca_tr"])[:, 1]
            elif name == "pca12_rbf_svm":
                pca = PCA(n_components=12, random_state=SEED).fit(Ztr[sub])
                model = make_baseline[name]()
                model.fit(pca.transform(Ztr[sub]), ytr_capped)
                p_te = model.predict_proba(pca.transform(Zte))[:, 1]
                p_ca = model.predict_proba(pca.transform(Zca))[:, 1]
                joblib.dump(pca, fold_dir / "pca12.joblib")
            else:
                model = make_baseline[name]()
                model.fit(Xtr_p, ytr_capped)
                p_te = model.predict_proba(Xte_p)[:, 1]
                p_ca = model.predict_proba(Xca_p)[:, 1]

            diff = float(np.abs(p_te - stored_block(name, k, n_folds)).max())
            guard("refitted model", diff, k, name)
            print(f"  {name} {diff:.1f}", end="", flush=True)

            joblib.dump(model, fold_dir / f"{name}.joblib")
            bundle.update(svm_audit_arrays(model, name))
            calib_pool[name]["p"].append(p_ca)
            calib_pool[name]["y"].append(yca)

        # --- the four condition heads, on the SAME cached kernel --------------
        # Alignment guard: rebuild the sealed NORM label through manifest order
        # and the training subsample and demand an exact match against the
        # labels the pipeline actually fitted on. If that column reconstructs
        # bit-identically, the four condition columns beside it are aligned too.
        rows_tr = head_labels(labels, manifest, k, "train", sub)
        rows_ca = head_labels(labels, manifest, k, "calib")
        rows_te = head_labels(labels, manifest, k, "test")
        head_mismatch = 0
        for rows, stored in ((rows_tr, ytr_capped), (rows_ca, yca), (rows_te, yte)):
            rebuilt = rows[LABEL_COLUMN["NORM"]].to_numpy().astype(int)
            head_mismatch += int((rebuilt != np.asarray(stored).astype(int)).sum())
        if head_mismatch:
            raise SystemExit(
                f"\nSTOP. fold {k}: the sealed NORM label does not rebuild from "
                f"labels.csv through the manifest and the training subsample "
                f"({head_mismatch} mismatches, required 0).\n"
                f"       The condition heads would train on labels belonging to "
                f"other recordings and produce numbers that look plausible and "
                f"are wrong. Do NOT loosen this check.")
        print(f"  heads {head_mismatch}", end="", flush=True)

        for condition in EXPORT_HEADS:
            head = SVC(kernel="precomputed", C=SVM_C, probability=True,
                       random_state=SEED)
            head.fit(g["K_tr"], rows_tr[LABEL_COLUMN[condition]].to_numpy().astype(int))
            joblib.dump(head, fold_dir / f"head_{condition}.joblib")
            head_calib[condition]["p"].append(head.predict_proba(g["K_ca_tr"])[:, 1])
            head_calib[condition]["y"].append(
                rows_ca[LABEL_COLUMN[condition]].to_numpy().astype(int))

        np.savez_compressed(fold_dir / "transform.npz", **bundle)
        fold_meta.append({
            "fold": k,
            "n_train_capped": int(len(ytr_capped)),
            "n_calib": int(len(yca)),
            "n_test": int(len(yte)),
            "panel": panel["selected_names"],
            "gamma": float(g["gamma"]),
            "c": float(g["c"]),
            "n_projection_dims": int(np.asarray(g["active_dims"]).size),
            "P_tr_shape": list(g["P_tr"].shape),
        })
        print()

    # --- pooled isotonic calibrators, matching calibrate.py ------------------
    # calibrate.py fits on the pooled calibration predictions across all folds,
    # not per fold. Reproduce that or the calibrated number will not match.
    print("\nFitting pooled isotonic calibrators (matching calibrate.py):")
    for name in EXPORT_MODELS:
        p_cal = np.concatenate(calib_pool[name]["p"])
        y_cal = np.concatenate(calib_pool[name]["y"])
        iso = IsotonicRegression(out_of_bounds="clip", y_min=0.0, y_max=1.0)
        iso.fit(p_cal, y_cal)
        joblib.dump(iso, INFERENCE_DIR / f"calibrator_{name}.joblib")
        print(f"  {name:22s} {len(y_cal)} calibration rows, "
              f"{len(iso.X_thresholds_)} knots")

    print("\nFitting pooled isotonic calibrators for the condition heads:")
    for condition in EXPORT_HEADS:
        # A separate calibrator per condition, never NORM's. An isotonic map
        # fitted at one prevalence is meaningless at another, and these five
        # prevalences differ by more than a factor of three.
        p_cal = np.concatenate(head_calib[condition]["p"])
        y_cal = np.concatenate(head_calib[condition]["y"])
        iso = IsotonicRegression(out_of_bounds="clip", y_min=0.0, y_max=1.0)
        iso.fit(p_cal, y_cal)
        joblib.dump(iso, INFERENCE_DIR / f"calibrator_head_{condition}.joblib")
        print(f"  {condition:22s} {len(y_cal)} calibration rows, "
              f"prevalence {y_cal.mean():.3f}, {len(iso.X_thresholds_)} knots")

    write_json(INFERENCE_DIR / "bundle.json", {
        "arm": "C",
        "dataset": manifest["dataset_id"],
        "task": manifest["task"],
        "positive_class": manifest["positive_class"],
        "positive_class_is_healthy": True,
        "clinical_note": (
            "The positive class is NORM -- the HEALTHY class. Every probability "
            "in this bundle is P(normal). The clinical number is 1 - p. Do not "
            "put p in front of a clinician without inverting it."),
        "models": list(EXPORT_MODELS),
        "headline_model": "quantum_svm_trained",
        "best_model_on_this_arm": "pca12_rbf_svm",
        "best_model_note": (
            "pca12_rbf_svm scores 0.8314 against the quantum arm's 0.8089. It is "
            "exported so the live screen can show it winning."),
        "n_folds": n_folds,
        "folds": fold_meta,
        "seed": SEED,
        "svm_C": SVM_C,
        "sklearn_version": sklearn.__version__,
        "joblib_version": joblib.__version__,
        "numpy_version": np.__version__,
        "python_version": sys.version.split()[0],
        "condition_heads": {
            "sealed": False,
            "conditions": list(SUPERCLASSES),
            "exported": list(EXPORT_HEADS),
            "norm_head_is": "quantum_svm_trained",
            "label_columns": dict(LABEL_COLUMN),
            "measured_by": "ml/src/condition_heads_ptbxl.py",
            "new_circuit_evaluations": 0,
            "reporting_rule": (
                "Independent one-vs-rest heads. The five probabilities DO NOT "
                "SUM TO 1 -- 5,144 of 21,799 records carry more than one "
                "superclass. Never render them as a distribution, never take "
                "an argmax, and never present a 'top condition'. Each head "
                "ships with its own AUROC and interval from "
                "artifacts/results/condition_heads.json."),
            "not_sealed_note": (
                "These four heads appear in neither commitment/protocol.yaml "
                "nor commitment_addendum/. They are a secondary analysis and "
                "every surface that shows one must say so on the number "
                "itself."),
        },
        "guards": {
            "cleaning_vs_data_npz": "max abs diff == 0.0, all folds",
            "refit_vs_stored_preds": (
                "max abs diff == 0.0, all folds, for quantum_svm_trained, "
                "rbf_svm and pca12_rbf_svm -- the three models with stored "
                "prediction arrays to reproduce"),
            "condition_heads": (
                "ALIGNMENT-GUARDED ONLY. The four condition heads have no "
                "stored per-record predictions to reproduce, so no exactness "
                "guard is possible for them. What IS checked, exactly, is that "
                "the sealed label column rebuilds through manifest order and "
                "the training subsample with 0 mismatches on all three splits "
                "of all five folds -- the check that catches the one bug that "
                "would otherwise be silent. This is deliberately weaker than "
                "the guard above and is recorded as weaker."),
        },
        "produced_by": "python ml/src/export_inference.py",
    })

    total = sum(f.stat().st_size for f in INFERENCE_DIR.rglob("*") if f.is_file())
    print(f"\nOK: wrote {rel(INFERENCE_DIR)} ({total / 1e6:.1f} MB, "
          f"{n_folds} folds) in {time.perf_counter() - t_start:.1f}s")
    print(f"All {n_folds} folds reproduce artifacts/results/ptbxl_preds_*.npz "
          f"exactly (max diff 0.0) for every exported model.")
    print("Next: python ml/src/infer_ptbxl.py")


if __name__ == "__main__":
    main()
