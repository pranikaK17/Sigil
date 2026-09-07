"""Arm C / secondary — four more condition heads on the SAME cached kernel.

Run from the repository root, takes no arguments:

    python ml/src/condition_heads_ptbxl.py

Writes artifacts/results/condition_heads.json
       artifacts/results/ptbxl_condition_preds.npz

THIS IS SECONDARY AND NON-SEALED. It is not in commitment/protocol.yaml and it
is not in commitment_addendum/ either. It was designed after the main
comparison existed, and the payload says so in its own `sealed: false` field.
Neither seal is touched by running this. Modelled on ml/src/early_detection.py,
which is this repository's existing precedent for a secondary analysis that
reuses the sealed folds, cleaning, panels and kernels unchanged and refits only
the classifier.

WHY THIS IS CHEAP, AND WHY THAT IS A REAL CLAIM RATHER THAN A CONVENIENCE
------------------------------------------------------------------------
A Gram matrix is a function of the FEATURES and the CIRCUIT. It is not a
function of the labels. artifacts/grams/ptbxl_fold_k/theta_trained.npz already
holds K_tr, K_ca_tr and K_te_tr, built by one statevector simulation per
recording over the 12-marker QUBO panel. Fitting a head for a different
condition is one call to SVC(kernel="precomputed") on a matrix that already
exists.

So the four new heads cost ZERO new circuit evaluations. That is the honest
form of the pitch line: one 12-marker panel, one quantum simulation, five
conditions. Not "five times the quantum work" and not a speedup claim.

FIVE INDEPENDENT ONE-VS-REST HEADS. No softmax, no argmax, no forced
exclusivity: a large minority of records carry more than one PTB-XL diagnostic
superclass, so the five probabilities are independent and DO NOT SUM TO 1.
Anything that renders them as a distribution is wrong.

Records carrying no superclass at all are kept as a negative for all five
heads, and their count is reported. Dropping records because they are awkward
to label is how a benchmark gets flattering.

TWO EXACT GUARDS, both of which must read 0
-------------------------------------------
Guard A (alignment). The chain is manifest train_ids -> rows of Xtr ->
[train_subsample] -> the 4,000 rows of K_tr. If that indexing is off by
anything, the heads train on mismatched labels and produce numbers that look
perfectly plausible. So the sealed NORM label is reconstructed through the same
indexing and compared to the stored labels -- exact, not a tolerance -- on
every fold and on all three splits. If it reconstructs bit-identically, the
other four columns are aligned too, because they are columns of the same frame
indexed by the same ids.

Guard A earned its place on its very first run: pointed at the multi-hot `NORM`
column instead of the sealed `label_norm_vs_rest` one, it reported 1,303
mismatches and stopped the script. See LABEL_COLUMN below for why those two
columns are different and which one the sealed task uses.

Guard B (reproduction). The NORM head refitted here must reproduce the STORED
quantum_svm_trained test predictions at exactly 0.0. That is what lets us say
these heads ARE the measured pipeline rather than a cousin of it. The four new
heads differ from it in one argument: the label column handed to SVC.fit.

CALIBRATION IS PER HEAD. Isotonic, pooled across all five folds' calibration
splits, calibration rows only. NORM's calibrator is never reused for another
condition: an isotonic map fitted at one prevalence is meaningless at another.

COMPARATORS ARE NOT OPTIONAL. dummy, logistic_regression, rbf_svm (the 12 QUBO
markers) and pca12_rbf_svm (12 components of all 120 features) sit beside every
head, fitted on the identical capped training rows. A head with no dummy beside
it is a number nobody can size.

Reads  artifacts/folds/fold_manifest_ptbxl.json
       artifacts/clean/ptbxl/labels.csv
       artifacts/clean/ptbxl/fold_k/data.npz
       artifacts/panels/ptbxl_fold_k.json
       artifacts/grams/ptbxl_fold_k/theta_trained.npz
       artifacts/results/ptbxl_preds_quantum_svm_trained.npz   (guard B)

Expect to see: two guard lines reading 0 and 0.0, then one block per condition
with its AUROC and its comparators. If a guard prints anything else, stop --
every number below it is meaningless.
"""

import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
from sklearn.metrics import roc_auc_score
from sklearn.svm import SVC

from baselines import models as classical_models
from calibrate import fit_calibrator
from common import (GRAMS_DIR, MANIFEST_PTBXL, PANELS_DIR, PTBXL_DIR,
                    RESULTS_DIR, SEED, expected_calibration_error, need_file,
                    rel, write_json)
from quantum_svm import SVM_C

OUT = RESULTS_DIR / "condition_heads.json"
PREDS = RESULTS_DIR / "ptbxl_condition_preds.npz"

# PTB-XL's five diagnostic superclasses, in a FIXED order that every surface
# reuses. NORM first because it is the odd one out -- it is the only column
# where a high probability means a healthy patient, and the UI separates it
# visually for exactly that reason.
SUPERCLASSES = ["NORM", "MI", "STTC", "CD", "HYP"]

# WHICH COLUMN EACH HEAD IS TRAINED ON, and why NORM is not the obvious one.
#
# labels.csv carries BOTH a multi-hot `NORM` column and `label_norm_vs_rest`,
# and they are not the same column. `label_norm_vs_rest` is 1 only when NORM is
# the recording's ONLY superclass; the multi-hot `NORM` is 1 whenever NORM is
# present, including alongside another superclass. They disagree on 445 of
# 21,799 records.
#
# The sealed arm C task is `label_norm_vs_rest` -- that is the column
# clean_ptbxl.py stored, the column quantum_svm_ptbxl.py fitted, and the column
# every published arm C number was measured against. So the NORM head uses it,
# which is what lets guard B reproduce the stored predictions at exactly 0.0
# and what keeps the clinical app's p_norm identical to /api/live/predict.
#
# The four new heads use their own multi-hot column, which is the right
# one-vs-rest definition for a condition that is allowed to co-occur.
#
# Guard A caught this on its first run: reconstructing the head's label from
# the multi-hot `NORM` column produced 1,303 mismatches across the fifteen
# fold/split blocks. That is the guard doing exactly the job it exists for.
LABEL_COLUMN = {
    "NORM": "label_norm_vs_rest",
    "MI": "MI", "STTC": "STTC", "CD": "CD", "HYP": "HYP",
}

# Which comparators run beside each head. random_forest and linear_svm are in
# the sealed classical line-up but are not repeated here: four comparators are
# enough to size a head, and each one costs five fits per condition.
COMPARATORS = ["dummy", "logistic_regression", "rbf_svm", "pca12_rbf_svm"]

N_BOOTSTRAP = 2000      # matches the sealed bootstrap_2000_paired_indices style


def load_manifest():
    with open(need_file(MANIFEST_PTBXL, "python ml/src/make_folds.py")) as fh:
        return json.load(fh)


def load_labels():
    path = need_file(PTBXL_DIR / "labels.csv", "python ml/src/ptbxl_features.py")
    lab = pd.read_csv(path).set_index("ecg_id")
    missing = [c for c in set(SUPERCLASSES) | set(LABEL_COLUMN.values())
               if c not in lab.columns]
    if missing:
        raise SystemExit(f"labels.csv has no column(s) {missing}; re-run "
                         f"ml/src/ptbxl_features.py")
    return lab


def fold_ids(manifest, k, split):
    """The ids of one split, in manifest order -- which IS the row order."""
    return np.array([int(i) for i in manifest["folds"][k][f"{split}_ids"]],
                    dtype=np.int64)


def load_fold(manifest, k):
    """Everything one fold needs, all of it already on disk."""
    g = np.load(need_file(GRAMS_DIR / f"ptbxl_fold_{k}" / "theta_trained.npz",
                          "python ml/src/trainable_kernel_ptbxl.py"),
                allow_pickle=True)
    clean = np.load(need_file(PTBXL_DIR / f"fold_{k}" / "data.npz",
                              "python ml/src/clean_ptbxl.py"), allow_pickle=True)
    with open(need_file(PANELS_DIR / f"ptbxl_fold_{k}.json",
                        "python ml/src/qubo_select_ptbxl.py")) as fh:
        panel = json.load(fh)

    sub = g["train_subsample"]
    tr_ids = fold_ids(manifest, k, "train")[sub]
    ca_ids = fold_ids(manifest, k, "calib")
    te_ids = fold_ids(manifest, k, "test")

    cols = np.array(panel["selected_screened_idx"])
    Xtr_all = clean["Xtr"][sub]
    # PCA arm: 12 components of ALL candidate features, fitted on the capped
    # training rows only. Same construction as baselines_ptbxl.py, so the
    # comparator here is the comparator on the scoreboard.
    pca = PCA(n_components=12, random_state=SEED).fit(Xtr_all)

    return {
        "k": k,
        "K_tr": g["K_tr"], "K_ca_tr": g["K_ca_tr"], "K_te_tr": g["K_te_tr"],
        "ytr_capped": g["ytr_capped"], "yca": clean["yca"], "yte": clean["yte"],
        "tr_ids": tr_ids, "ca_ids": ca_ids, "te_ids": te_ids,
        "panel": (Xtr_all[:, cols], clean["Xca"][:, cols], clean["Xte"][:, cols]),
        "pca": (pca.transform(Xtr_all), pca.transform(clean["Xca"]),
                pca.transform(clean["Xte"])),
        "panel_names": panel["selected_names"],
    }


# ------------------------------------------------------------------ guards

def guard_alignment(folds, lab):
    """Guard A. Reconstruct NORM through the indexing; demand 0 mismatches.

    Checked on all three splits, because a bug that spared the training rows
    and shifted the test rows would be invisible in the first check alone.
    """
    mismatches = 0
    detail = []
    for f in folds:
        for split, ids, stored in (("train", f["tr_ids"], f["ytr_capped"]),
                                   ("calib", f["ca_ids"], f["yca"]),
                                   ("test", f["te_ids"], f["yte"])):
            rebuilt = lab.loc[ids, LABEL_COLUMN["NORM"]].to_numpy().astype(int)
            bad = int((rebuilt != np.asarray(stored).astype(int)).sum())
            mismatches += bad
            detail.append({"fold": f["k"], "split": split, "n": int(len(ids)),
                           "mismatches": bad})
    return mismatches, detail


def guard_reproduction(folds):
    """Guard B. The refitted NORM head must reproduce the STORED predictions.

    Exactly 0.0, not "close". These are the same rows through the same kernel
    with the same seed, so anything above zero means something moved.
    """
    stored_path = need_file(RESULTS_DIR / "ptbxl_preds_quantum_svm_trained.npz",
                            "python ml/src/quantum_svm_ptbxl.py")
    stored = np.load(stored_path)

    p_all, y_all = [], []
    for f in folds:
        model = SVC(kernel="precomputed", C=SVM_C, probability=True,
                    random_state=SEED).fit(f["K_tr"], f["ytr_capped"])
        p_all.append(model.predict_proba(f["K_te_tr"])[:, 1])
        y_all.append(f["yte"])
    p = np.concatenate(p_all)

    if len(p) != len(stored["p"]):
        raise SystemExit(
            f"refit produced {len(p)} predictions, the stored file has "
            f"{len(stored['p'])}. The manifest and the artifact disagree.")
    return float(np.max(np.abs(p - stored["p"])))


# ------------------------------------------------------------------ scoring

def bootstrap_auroc(y, s, rng):
    """Percentile 95% CI over 2,000 resamples of the pooled held-out rows."""
    y, s = np.asarray(y), np.asarray(s)
    n = len(y)
    vals = []
    for _ in range(N_BOOTSTRAP):
        idx = rng.integers(0, n, n)
        if len(np.unique(y[idx])) < 2:
            continue
        vals.append(roc_auc_score(y[idx], s[idx]))
    if not vals:
        return None, None
    return float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))


def run_condition(folds, lab, condition, rng):
    """One superclass: the quantum head, its comparators, and its calibrator."""
    per_fold, y_te, p_te, fold_te = [], [], [], []
    y_ca, p_ca = [], []
    n_pos_train = []
    fit_seconds = 0.0

    for f in folds:
        ytr = lab.loc[f["tr_ids"], LABEL_COLUMN[condition]].to_numpy().astype(int)
        yca = lab.loc[f["ca_ids"], LABEL_COLUMN[condition]].to_numpy().astype(int)
        yte = lab.loc[f["te_ids"], LABEL_COLUMN[condition]].to_numpy().astype(int)
        n_pos_train.append(int(ytr.sum()))

        t0 = time.perf_counter()
        model = SVC(kernel="precomputed", C=SVM_C, probability=True,
                    random_state=SEED).fit(f["K_tr"], ytr)
        fit_seconds += time.perf_counter() - t0

        p = model.predict_proba(f["K_te_tr"])[:, 1]
        per_fold.append(float(roc_auc_score(yte, p)))
        y_te.append(yte); p_te.append(p); fold_te.append(np.full(len(yte), f["k"]))
        y_ca.append(yca); p_ca.append(model.predict_proba(f["K_ca_tr"])[:, 1])

    y = np.concatenate(y_te); p = np.concatenate(p_te)
    lo, hi = bootstrap_auroc(y, p, rng)

    # Calibration, on calibration rows only, for THIS condition only.
    yc, pc = np.concatenate(y_ca), np.concatenate(p_ca)
    calibrate, method = fit_calibrator(pc, yc)
    p_cal = np.clip(calibrate(p), 0.0, 1.0)

    return {
        "condition": condition,
        "label_column": LABEL_COLUMN[condition],
        "positive_means": (
            "NORM is the recording's ONLY superclass -- a wholly normal ECG. "
            "This is the sealed arm C task, and the only head where a HIGH "
            "number is the reassuring one."
            if condition == "NORM"
            else f"the {condition} superclass is PRESENT on this recording, "
                 f"whether or not another superclass is present too"),
        "model": "quantum_svm_trained kernel, head refitted for this condition",
        "prevalence_test": float(y.mean()),
        "n_test": int(len(y)),
        "n_positive_train_per_fold": n_pos_train,
        "auroc": float(roc_auc_score(y, p)),
        "auroc_lo": lo,
        "auroc_hi": hi,
        "auroc_per_fold": [round(v, 4) for v in per_fold],
        "auroc_fold_sd": float(np.std(per_fold)),
        "fit_seconds": round(fit_seconds, 2),
        "new_circuit_evaluations": 0,
        "calibration": {
            "method": method,
            "n_calibration_rows": int(len(yc)),
            "ece_before": expected_calibration_error(y, p),
            "ece_after": expected_calibration_error(y, p_cal),
        },
    }, (y, p, p_cal, np.concatenate(fold_te))


def run_comparators(folds, lab, condition, rng):
    """The classical line-up on the same rows, so the head can be sized."""
    makers = classical_models()
    out = []
    for name in COMPARATORS:
        y_all, p_all, per_fold = [], [], []
        for f in folds:
            Xtr, _, Xte = f["pca"] if name == "pca12_rbf_svm" else f["panel"]
            ytr = lab.loc[f["tr_ids"], LABEL_COLUMN[condition]].to_numpy().astype(int)
            yte = lab.loc[f["te_ids"], LABEL_COLUMN[condition]].to_numpy().astype(int)
            m = makers[name]().fit(Xtr, ytr)
            p = m.predict_proba(Xte)[:, 1]
            per_fold.append(float(roc_auc_score(yte, p)))
            y_all.append(yte); p_all.append(p)
        y, p = np.concatenate(y_all), np.concatenate(p_all)
        lo, hi = bootstrap_auroc(y, p, rng)
        out.append({
            "name": name,
            "family": "classical",
            "feature_path": "pca_12" if name == "pca12_rbf_svm" else "portfolio_qubo_12",
            "auroc": float(roc_auc_score(y, p)),
            "auroc_lo": lo, "auroc_hi": hi,
            "auroc_per_fold": [round(v, 4) for v in per_fold],
        })
    return out


def main() -> None:
    manifest = load_manifest()
    lab = load_labels()
    rng = np.random.default_rng(SEED)

    print("Loading five folds of cached kernels (no circuit runs here) ...")
    folds = [load_fold(manifest, k) for k in range(manifest["n_folds"])]

    print("\nGuard A -- label alignment through manifest -> subsample -> kernel")
    mismatches, align_detail = guard_alignment(folds, lab)
    print(f"  NORM reconstructed on 15 fold/split blocks: {mismatches} mismatches")
    if mismatches != 0:
        raise SystemExit("ALIGNMENT BROKEN. Every number below would be "
                         "plausible and wrong. Refusing to continue.")

    print("\nGuard B -- refit NORM and reproduce the stored predictions")
    t0 = time.perf_counter()
    max_delta = guard_reproduction(folds)
    print(f"  max |refit - stored| = {max_delta}  ({time.perf_counter() - t0:.1f}s)")
    if max_delta != 0.0:
        raise SystemExit("REPRODUCTION FAILED. These heads would not be the "
                         "measured pipeline. Refusing to continue.")

    # Multi-label facts, measured rather than asserted.
    multi = int((lab[SUPERCLASSES].sum(axis=1) > 1).sum())
    none_ = int((lab[SUPERCLASSES].sum(axis=1) == 0).sum())
    print(f"\n{len(lab):,} records: {multi:,} carry more than one superclass, "
          f"{none_:,} carry none.")
    print("The heads are independent one-vs-rest. The five probabilities do "
          "not sum to 1.\n")

    heads, store = [], {}
    for condition in SUPERCLASSES:
        head, (y, p, p_cal, fold) = run_condition(folds, lab, condition, rng)
        head["comparators"] = run_comparators(folds, lab, condition, rng)
        heads.append(head)
        store[f"y_{condition}"] = y
        store[f"p_{condition}"] = p
        store[f"pcal_{condition}"] = p_cal
        store["fold"] = fold

        best = max(head["comparators"], key=lambda c: c["auroc"])
        print(f"{condition:6s} AUROC {head['auroc']:.4f} "
              f"[{head['auroc_lo']:.4f}, {head['auroc_hi']:.4f}]   "
              f"prevalence {head['prevalence_test']:.3f}   "
              f"best classical {best['name']} {best['auroc']:.4f}   "
              f"dummy "
              f"{next(c['auroc'] for c in head['comparators'] if c['name'] == 'dummy'):.4f}")

    weakest = min(heads, key=lambda h: h["auroc"])
    fewest = min(heads, key=lambda h: min(h["n_positive_train_per_fold"]))

    disagree = int((lab["NORM"] != lab["label_norm_vs_rest"]).sum())
    payload = {
        "arm": "C",
        "dataset": "PTB-XL ECG",
        "generated_by": "ml/src/condition_heads_ptbxl.py",
        "seed": SEED,
        "sealed": False,
        "n_folds": manifest["n_folds"],
        "panel_size": 12,
        "conditions": SUPERCLASSES,
        "provenance": (
            "Secondary and NON-SEALED. These four extra heads appear in "
            "neither commitment/protocol.yaml nor commitment_addendum/. They "
            "were designed after the main comparison had run. They reuse the "
            "existing patient-disjoint folds, the existing cleaned matrices, "
            "the existing 12-marker QUBO panels and the existing cached "
            "trained kernels unchanged; only the classifier is refitted, on "
            "the same capped training rows, with a different label column."),
        "reporting_rule": (
            "The five probabilities are INDEPENDENT one-vs-rest outputs and "
            "DO NOT SUM TO 1. A large minority of records carry more than one "
            "superclass. Never render them as a distribution, never take an "
            "argmax, and never present a 'top condition'. Every head ships "
            "with its own AUROC, its own confidence interval and a non-sealed "
            "label attached to the number itself."),
        "cost_claim": (
            "Zero new circuit evaluations. A Gram matrix is a function of the "
            "features and the circuit, not of the labels, so all five heads "
            "read the kernel that quantum_svm_trained already paid for. State "
            "this as circuit evaluations, never as energy."),
        "norm_label_note": {
            "head_column": "label_norm_vs_rest",
            "multi_hot_column": "NORM",
            "n_records_where_they_disagree": None,   # filled in below
            "statement": (
                "labels.csv carries two NORM columns and they are not the "
                "same. `label_norm_vs_rest` is 1 only when NORM is the "
                "recording's ONLY superclass; the multi-hot `NORM` is 1 "
                "whenever NORM is present at all. The NORM head is trained on "
                "`label_norm_vs_rest`, because that is the sealed arm C task "
                "and the column every published arm C number was measured "
                "against. Guard A caught the alternative on its first run "
                "with 1,303 mismatches."),
        },
        "multi_label": {
            "n_records": int(len(lab)),
            "n_with_more_than_one_superclass": multi,
            "n_with_no_superclass": none_,
            "no_superclass_handling": (
                f"The {none_:,} records carrying no superclass are kept as a "
                f"NEGATIVE for all five heads. Dropping records because they "
                f"are awkward to label is how a benchmark gets flattering."),
        },
        "guards": {
            "alignment_mismatches": mismatches,
            "alignment_detail": align_detail,
            "reproduction_max_abs_delta": max_delta,
            "statement": (
                "Guard A rebuilds the sealed label_norm_vs_rest column "
                "through manifest order, the "
                "training subsample and the kernel rows, and requires exactly "
                "0 mismatches on all three splits of all five folds. Guard B "
                "refits the NORM head and requires it to reproduce "
                "ptbxl_preds_quantum_svm_trained.npz at exactly 0.0. Both "
                "passed. The four new heads differ from the measured pipeline "
                "in exactly one argument: the label column."),
        },
        "weakest_head": {
            "condition": weakest["condition"],
            "auroc": weakest["auroc"],
            "statement": (
                f"{weakest['condition']} is the weakest head at "
                f"{weakest['auroc']:.4f}. {fewest['condition']} has the fewest "
                f"positives in training "
                f"(~{min(fewest['n_positive_train_per_fold'])} per fold). Both "
                f"facts ship on the gauge itself. A tool that hides which "
                f"conditions it is bad at is the dangerous kind."),
        },
        "heads": heads,
    }
    payload["norm_label_note"]["n_records_where_they_disagree"] = disagree
    write_json(OUT, payload)
    np.savez_compressed(PREDS, seed=SEED, **store)

    print(f"\nWeakest head: {weakest['condition']} at {weakest['auroc']:.4f} "
          f"-- shipped with that label attached, not hidden.")
    print(f"OK: wrote {rel(OUT)} and {rel(PREDS)}")


if __name__ == "__main__":
    main()
