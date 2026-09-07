"""
Stage 13 -- Robustness suite.  Runs for every arm on disk.

    python ml/src/robustness.py

Four stress tests that answer the four questions a sharp judge asks, in the
order they ask them.

1. LABEL PERMUTATION -- "how do I know this isn't leakage?"
   Shuffle the training labels and retrain. AUROC must collapse to ~0.5. If a
   model still scores well after the labels are destroyed, it is reading
   something it should not be able to read. This is the direct empirical test,
   and it is worth more than any argument about the fold manifest.

2. NOISE STRESS -- "what happens when the instrument is dirty?"
   Corrupt 5 / 10 / 20% of TEST values with Gaussian noise at the feature's own
   training scale, and plot AUROC retention. Training is untouched: the model
   is fixed and the world gets worse, which is the realistic direction.

3. PREVALENCE SWEEP -- "your test set is 42% positive; screening populations
   are 1%."
   Sensitivity and specificity do not move with prevalence, but PPV collapses.
   Recomputed by Bayes at the sealed prevalences. This is arithmetic, not a
   model defect, and presenting it honestly is worth more than hiding it.

4. MARKER DROPOUT -- "what if a clinic can only run nine of the twelve?"
   Remove each marker in turn, replace it with its TRAINING mean, re-score
   without retraining. Shows which markers the panel actually leans on.

Every statistic -- the noise scale, the replacement mean -- comes from training
rows. Test rows are corrupted, never consulted.

Reads  artifacts/panels/*fold_k.json, artifacts/clean/**/fold_k/data.npz
Writes artifacts/results/robustness.json

Expect to see: permuted AUROC near 0.500 (the important one), a retention curve
that degrades gracefully, PPV falling hard as prevalence drops, and a dropout
table. A permuted AUROC well above 0.5 is a STOP -- tell the lead.
"""

import json

import numpy as np
from sklearn.metrics import roc_auc_score
from sklearn.svm import SVC

from common import (BRCA_DIR, CLEAN_DIR, PANELS_DIR, PARKINSONS_DIR, PTBXL_DIR,
                    RESULTS_DIR, ROOT, SEED, at_fixed_rate, need_file,
                    positive_class_is_healthy, rel, write_json)

NOISE_LEVELS = [0.05, 0.10, 0.20]
PREVALENCES = [0.001, 0.01, 0.05, 0.20]     # sealed in protocol.yaml
MODEL = "rbf_svm"                            # the sealed classical comparator


def arm_paths(arm):
    """Where this arm's panel and fold data live.

    Every arm is named explicitly. An earlier version returned arm C's paths
    for anything that was not "A", which silently pointed a third arm at arm
    C's files -- a wrong number that looks entirely plausible.

    The third element is the screened matrix, or None when the arm screens in
    place and its data.npz already holds the candidates.
    """
    if arm == "A":
        return (lambda k: PANELS_DIR / f"fold_{k}.json",
                lambda k: CLEAN_DIR / f"fold_{k}" / "data.npz",
                lambda k: CLEAN_DIR / f"fold_{k}" / "screened.npz",
                "artifacts/folds/fold_manifest.json")
    if arm == "B":
        return (lambda k: PANELS_DIR / f"parkinsons_fold_{k}.json",
                lambda k: PARKINSONS_DIR / f"fold_{k}" / "data.npz",
                None,
                "artifacts/folds/fold_manifest_parkinsons.json")
    if arm == "C":
        return (lambda k: PANELS_DIR / f"ptbxl_fold_{k}.json",
                lambda k: PTBXL_DIR / f"fold_{k}" / "data.npz",
                None,
                "artifacts/folds/fold_manifest_ptbxl.json")
    if arm == "D":
        return (lambda k: PANELS_DIR / f"brca_fold_{k}.json",
                lambda k: BRCA_DIR / f"fold_{k}" / "data.npz",
                None,
                "artifacts/folds/fold_manifest_brca.json")
    raise SystemExit(f"unknown arm {arm!r}; expected A, B, C or D")


def load_panel_fold(arm, k, cap=None):
    """Panel-restricted train/test matrices for one fold."""
    panel_p, data_p, screened_p, _ = arm_paths(arm)
    with open(need_file(panel_p(k), "the QUBO stage")) as fh:
        panel = json.load(fh)
    cols = panel["selected_screened_idx"]

    clean = np.load(need_file(data_p(k), "the cleaning stage"), allow_pickle=True)
    if screened_p is not None:
        d = np.load(need_file(screened_p(k), "python ml/src/screen.py"), allow_pickle=True)
        Xtr, Xte = d["Xtr"][:, cols], d["Xte"][:, cols]
    else:
        Xtr, Xte = clean["Xtr"][:, cols], clean["Xte"][:, cols]

    ytr, yte = clean["ytr"], clean["yte"]

    # Arm C caps training for tractability, the same cap the kernel uses.
    if cap and len(ytr) > cap:
        rng = np.random.default_rng(SEED)
        take = []
        for label in np.unique(ytr):
            pool = np.where(ytr == label)[0]
            n_label = max(1, int(round(cap * len(pool) / len(ytr))))
            take.append(rng.choice(pool, size=min(n_label, len(pool)), replace=False))
        sub = np.sort(np.concatenate(take))
        Xtr, ytr = Xtr[sub], ytr[sub]

    return Xtr, ytr, Xte, yte, panel["selected_names"]


def fit(Xtr, ytr):
    m = SVC(kernel="rbf", probability=True, random_state=SEED)
    m.fit(Xtr, ytr)
    return m


def pooled_auroc(per_fold):
    y = np.concatenate([f[0] for f in per_fold])
    p = np.concatenate([f[1] for f in per_fold])
    return float(roc_auc_score(y, p)), y, p


# --- 1. label permutation ------------------------------------------------

def label_permutation(arm, n_folds, cap):
    """Destroy the labels, retrain, and check the score collapses."""
    real, permuted = [], []
    rng = np.random.default_rng(SEED)
    for k in range(n_folds):
        Xtr, ytr, Xte, yte, _ = load_panel_fold(arm, k, cap)

        real.append((yte, fit(Xtr, ytr).predict_proba(Xte)[:, 1]))

        y_shuffled = rng.permutation(ytr)
        permuted.append((yte, fit(Xtr, y_shuffled).predict_proba(Xte)[:, 1]))

    real_auc, _, _ = pooled_auroc(real)
    perm_auc, _, _ = pooled_auroc(permuted)
    passed = 0.40 <= perm_auc <= 0.60
    return {
        "real_auroc": real_auc,
        "permuted_auroc": perm_auc,
        "collapsed_to_chance": bool(passed),
        "band": [0.40, 0.60],
        "interpretation": (
            "labels destroyed, score collapsed to chance -- no leakage detected"
            if passed else
            "PERMUTED AUROC IS NOT AT CHANCE. Stop and investigate before "
            "reporting any result from this arm."),
    }


# --- 2. noise stress -----------------------------------------------------

def noise_stress(arm, n_folds, cap):
    """Corrupt a share of TEST values at the training scale of each feature."""
    rows = []
    baseline = None
    for level in [0.0] + NOISE_LEVELS:
        per_fold = []
        rng = np.random.default_rng(SEED)
        for k in range(n_folds):
            Xtr, ytr, Xte, yte, _ = load_panel_fold(arm, k, cap)
            model = fit(Xtr, ytr)

            Xn = Xte.copy()
            if level > 0:
                scale = Xtr.std(axis=0)          # training scale, not test
                mask = rng.random(Xn.shape) < level
                Xn = Xn + mask * rng.normal(0.0, 1.0, Xn.shape) * scale
            per_fold.append((yte, model.predict_proba(Xn)[:, 1]))

        auc, _, _ = pooled_auroc(per_fold)
        if level == 0.0:
            baseline = auc
        rows.append({"noise_fraction": level, "auroc": auc,
                     "retention": float(auc / baseline) if baseline else None})
    return {"baseline_auroc": baseline, "curve": rows,
            "noise_applied_to": "test values only, at the training scale"}


# --- 3. prevalence sweep -------------------------------------------------

def prevalence_sweep(arm, n_folds, cap):
    """PPV and NPV by Bayes at the sealed prevalences, sens/spec held fixed."""
    per_fold = []
    for k in range(n_folds):
        Xtr, ytr, Xte, yte, _ = load_panel_fold(arm, k, cap)
        per_fold.append((yte, fit(Xtr, ytr).predict_proba(Xte)[:, 1]))
    _, y, p = pooled_auroc(per_fold)

    # ORIENT TO THE DISEASE CLASS FIRST. This is not cosmetic.
    #
    # y and p are for the POSITIVE class, and on arm C the positive class is
    # NORM -- the healthy one. Scoring this sweep as stored asked "if only 0.1%
    # of people were healthy, how well could we find them?", which is not a
    # screening scenario. Every PPV and screened_per_true_case below is a
    # clinical number, so it has to describe finding DISEASE.
    #
    # Arms A and B are unaffected: their positive class already is the disease.
    healthy_positive = positive_class_is_healthy(ROOT / arm_paths(arm)[3])
    if healthy_positive:
        y, p = 1 - y, 1.0 - p

    # Operating point: the sealed reporting convention, sensitivity at 95%
    # specificity. Sensitivity and specificity are properties of the model and
    # do not move with prevalence; PPV and NPV do.
    sens = at_fixed_rate(y, p, "specificity", 0.95)
    spec = 0.95
    observed = float(y.mean())

    rows = []
    for prev in PREVALENCES:
        tp = sens * prev
        fp = (1.0 - spec) * (1.0 - prev)
        fn = (1.0 - sens) * prev
        tn = spec * (1.0 - prev)
        ppv = tp / (tp + fp) if (tp + fp) > 0 else None
        npv = tn / (tn + fn) if (tn + fn) > 0 else None
        rows.append({
            "prevalence": prev, "ppv": ppv, "npv": npv,
            "screened_per_true_case": (1.0 / ppv) if ppv else None,
        })

    return {
        "observed_test_prevalence": observed,
        # State the orientation in the artifact so no downstream surface has to
        # infer it. scored_class is what these numbers are ABOUT.
        "scored_class": "disease",
        "positive_class_is_healthy": healthy_positive,
        "orientation_note": (
            "Probabilities were inverted before scoring because this arm's "
            "positive class is the healthy one; sensitivity and PPV below "
            "describe detecting DISEASE."
            if healthy_positive else
            "This arm's positive class is the disease class; no inversion "
            "was needed."),
        "operating_point": {"sensitivity": sens, "specificity": spec},
        "sweep": rows,
        "note": ("Sensitivity and specificity are unchanged by prevalence; PPV "
                 "is not. At screening prevalence most positives are false, and "
                 "that is arithmetic rather than a defect in the model."),
    }


# --- 4. marker dropout ---------------------------------------------------

def marker_dropout(arm, n_folds, cap):
    """Replace each marker with its training mean, one at a time. No retraining."""
    _, _, _, _, names = load_panel_fold(arm, 0, cap)
    n_markers = len(names)

    models, folds = [], []
    for k in range(n_folds):
        Xtr, ytr, Xte, yte, _ = load_panel_fold(arm, k, cap)
        models.append(fit(Xtr, ytr))
        folds.append((Xtr, Xte, yte))

    base, _, _ = pooled_auroc(
        [(yte, m.predict_proba(Xte)[:, 1]) for m, (_, Xte, yte) in zip(models, folds)])

    rows = []
    for j in range(n_markers):
        per_fold = []
        for m, (Xtr, Xte, yte) in zip(models, folds):
            Xd = Xte.copy()
            Xd[:, j] = Xtr[:, j].mean()      # TRAINING mean, not test
            per_fold.append((yte, m.predict_proba(Xd)[:, 1]))
        auc, _, _ = pooled_auroc(per_fold)
        rows.append({"marker": names[j], "auroc_without": auc,
                     "auroc_drop": float(base - auc)})

    rows.sort(key=lambda r: -r["auroc_drop"])
    return {"full_panel_auroc": base, "n_markers": n_markers,
            "replacement": "training-set mean", "per_marker": rows,
            "most_load_bearing": rows[0]["marker"] if rows else None}


def run_arm(arm, dataset, n_folds, cap):
    print(f"\nArm {arm} -- {dataset}  (model: {MODEL})")

    print("  1/4 label permutation ...", flush=True)
    perm = label_permutation(arm, n_folds, cap)
    flag = "PASS" if perm["collapsed_to_chance"] else "*** FAIL ***"
    print(f"      real {perm['real_auroc']:.4f} -> permuted "
          f"{perm['permuted_auroc']:.4f}  [{flag}]")

    print("  2/4 noise stress ...", flush=True)
    noise = noise_stress(arm, n_folds, cap)
    print("      " + "  ".join(
        f"{r['noise_fraction']:.0%}:{r['auroc']:.4f}" for r in noise["curve"]))

    print("  3/4 prevalence sweep ...", flush=True)
    prev = prevalence_sweep(arm, n_folds, cap)
    print("      " + "  ".join(
        f"{r['prevalence']:.1%}:PPV {r['ppv']:.3f}" for r in prev["sweep"]))

    print("  4/4 marker dropout ...", flush=True)
    drop = marker_dropout(arm, n_folds, cap)
    print(f"      most load-bearing: {drop['most_load_bearing']} "
          f"(drop {drop['per_marker'][0]['auroc_drop']:+.4f})")

    return {"arm": arm, "dataset": dataset, "model": MODEL,
            "label_permutation": perm, "noise_stress": noise,
            "prevalence_sweep": prev, "marker_dropout": drop}


def main() -> None:
    arms = []

    if (CLEAN_DIR / "fold_0" / "data.npz").exists():
        arms.append(run_arm("A", "gene expression (TCGA)", 5, None))
    if (PARKINSONS_DIR / "fold_0" / "data.npz").exists():
        arms.append(run_arm("B", "Parkinson's voice", 5, None))
    if (PTBXL_DIR / "fold_0" / "data.npz").exists():
        arms.append(run_arm("C", "PTB-XL ECG", 5, 4000))
    if (BRCA_DIR / "fold_0" / "data.npz").exists():
        arms.append(run_arm("D", "breast cancer subtype (TCGA)", 5, None))

    if not arms:
        raise SystemExit("No arm has cleaned folds on disk. Run the cleaning stages.")

    write_json(RESULTS_DIR / "robustness.json", {
        "model": MODEL,
        "noise_levels": NOISE_LEVELS,
        "prevalences": PREVALENCES,
        "fitted_on": "training rows only; test rows are corrupted, never consulted",
        "seed": SEED,
        "arms": arms,
    })

    failed = [a["arm"] for a in arms if not a["label_permutation"]["collapsed_to_chance"]]
    print(f"\nOK: wrote {rel(RESULTS_DIR)}/robustness.json")
    if failed:
        print(f"\n*** STOP: permutation test did not collapse to chance on arm(s) "
              f"{failed}. Do not report results from that arm until this is "
              f"explained. ***")
    else:
        print("Label permutation collapsed to chance on every arm -- no leakage detected.")


if __name__ == "__main__":
    main()
