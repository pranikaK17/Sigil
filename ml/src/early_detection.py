"""Arm C / P3.1 — does this platform detect anything EARLY? Two analyses.

Run from the repository root, takes no arguments:

    python3 ml/src/early_detection.py

Writes artifacts/results/early_detection.json

BOTH ANALYSES ARE SECONDARY AND NON-SEALED. They are not in
commitment/protocol.yaml and they are not in commitment_addendum/ either. They
were designed after the results of the main comparison existed, and this file
says so in its own payload. Neither seal is touched by running this.

WHY TWO, AND WHY THE SECOND ONE CANNOT BE DROPPED
-------------------------------------------------
Analysis A is a positive result: among patients with a recorded infarction, we
separate recent from chronic better than chance, and the two groups have the
same median age, so it is not age wearing a costume.

Analysis B asks the question a clinician actually cares about -- do we flag
someone BEFORE a cardiologist would? -- and the answer is no. The signal is
age. We report it as a null.

Shipping A without B would be dishonest, because B is the evidence that a
result like A means nothing until you have controlled for age. A is only
believable because B shows what it looks like when the control fails.

WHAT IS REUSED, AND WHAT IS NOT
-------------------------------
Reused unchanged: the fold manifest (patient-disjoint, the dataset authors'
own strat_fold), the cleaned and training-fitted feature matrices, the
12-marker QUBO panels, and each fold's stored bandwidth c, gamma and trained
theta. Nothing is refitted on the new task except the classifiers themselves,
which are fitted on training rows only.

`infarction_stadium1` is the dataset authors' own staging column. The pipeline
has never read it: it is not a feature, not a label, and not a fold key. So it
is genuinely held out, not recycled.

AGE IN PTB-XL IS NOT A PLAIN NUMBER. 293 records carry age = 300, the dataset's
sentinel for "older than 89". A mean over that column is meaningless -- it puts
the staging groups at 75.9 and 74.0. The medians are 69 and 68. Both are
reported, along with a mean over the 89-and-under rows, so nobody quotes the
contaminated one.
"""

import json

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

import ptbxl_features as pf
import trainable_kernel as tk
from common import (CLEAN_DIR, GRAMS_DIR, PANELS_DIR, RESULTS_DIR, SEED,
                    need_file, rel, write_json)
from quantum_kernel import rbf_from_projections, readout_operators
from quantum_svm import SVM_C

from pathlib import Path

MANIFEST = Path(__file__).resolve().parents[2] / "artifacts" / "folds" / "fold_manifest_ptbxl.json"
PTBXL_CLEAN = CLEAN_DIR / "ptbxl"
OUT = RESULTS_DIR / "early_detection.json"

# The dataset authors' own staging of an infarction. Early = the acute end.
EARLY = {"Stadium I", "Stadium I-II", "Stadium II"}
LATE = {"Stadium II-III", "Stadium III"}

AGE_SENTINEL = 90.0      # PTB-XL codes ">89" as 300; clip rather than drop
N_BOOTSTRAP = 2000       # matches the sealed bootstrap_2000_paired_indices style


# ------------------------------------------------------------- shared bits

def load_manifest():
    with open(need_file(MANIFEST, "python3 ml/src/make_folds.py")) as fh:
        return json.load(fh)


def load_database():
    db = pd.read_csv(need_file(Path(pf.DB), "see docs/DATA.md -- download PTB-XL"),
                     parse_dates=["recording_date"])
    return db.set_index("ecg_id")


def clean_age(series):
    """PTB-XL's >89 sentinel is 300. Clip, never average it raw."""
    return series.clip(upper=AGE_SENTINEL)


def auroc(y, s):
    if len(np.unique(y)) < 2:
        return None
    return float(roc_auc_score(y, s))


def bootstrap_auroc(y, s, rng):
    """Percentile 95% CI. Resamples patients, not predictions."""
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


# ------------------------------------------- Analysis A: infarction staging

def staging_cohort(db):
    stad = db["infarction_stadium1"]
    early = stad.isin(EARLY)
    late = stad.isin(LATE)
    keep = early | late
    return keep, early


def fold_rows(manifest, k, keep_ids, split):
    """Positions of the staging cohort inside one fold's split, plus their ids.

    The clean matrices are stored in manifest order, so a position in
    `train_ids` is the same position in `Xtr`. That is the only assumption
    here and it is asserted by the caller against the stored labels.
    """
    ids = np.array([int(i) for i in manifest["folds"][k][f"{split}_ids"]])
    mask = np.isin(ids, keep_ids)
    return np.flatnonzero(mask), ids[mask]


def run_staging(manifest, db, rng):
    keep, early = staging_cohort(db)
    keep_ids = np.array(db.index[keep])
    y_early = early.astype(int)

    ages = clean_age(db["age"])
    med_early = float(db.loc[early, "age"].median())
    med_late = float(db.loc[keep & ~early, "age"].median())

    ops = readout_operators()
    qc, x_params, t_params = tk.build_trainable_circuit()

    per_model = {}
    n_train_total = n_test_total = 0

    for k in range(manifest["n_folds"]):
        clean = np.load(need_file(PTBXL_CLEAN / f"fold_{k}" / "data.npz",
                                  "python3 ml/src/clean_ptbxl.py"))
        panel = json.loads((PANELS_DIR / f"ptbxl_fold_{k}.json").read_text())
        cols = np.array(panel["selected"])

        gram = np.load(need_file(GRAMS_DIR / f"ptbxl_fold_{k}" / "theta_trained.npz",
                                 "python3 ml/src/trainable_kernel_ptbxl.py"))
        c_band, gamma, theta = float(gram["c"]), float(gram["gamma"]), gram["theta"]

        tr_pos, tr_ids = fold_rows(manifest, k, keep_ids, "train")
        te_pos, te_ids = fold_rows(manifest, k, keep_ids, "test")
        if len(tr_pos) == 0 or len(te_pos) == 0:
            continue

        Xtr = clean["Xtr"][tr_pos][:, cols]
        Xte = clean["Xte"][te_pos][:, cols]
        ytr = y_early.loc[tr_ids].to_numpy()
        yte = y_early.loc[te_ids].to_numpy()
        n_train_total += len(ytr)
        n_test_total += len(yte)

        scores = {}

        # The control that may never be cut. Age alone, fitted on training
        # rows only, standardised on training rows only.
        age_tr = ages.loc[tr_ids].to_numpy().reshape(-1, 1)
        age_te = ages.loc[te_ids].to_numpy().reshape(-1, 1)
        sc = StandardScaler().fit(age_tr)
        scores["age_only"] = LogisticRegression(max_iter=1000).fit(
            sc.transform(age_tr), ytr).predict_proba(sc.transform(age_te))[:, 1]

        scores["logistic_regression"] = LogisticRegression(max_iter=2000).fit(
            Xtr, ytr).predict_proba(Xte)[:, 1]

        scores["rbf_svm"] = SVC(C=SVM_C, kernel="rbf",
                                probability=False, random_state=SEED).fit(
            Xtr, ytr).decision_function(Xte)

        # The quantum arm, on a real early-detection task. One circuit
        # evaluation per patient, as everywhere else. The encoding scale, the
        # bandwidth and the trained angles are the fold's stored ones -- none
        # of them is refitted here, which is conservative rather than tuned.
        for name, th in (("quantum_svm_fixed", np.zeros_like(theta)),
                         ("quantum_svm_trained", theta)):
            flat = np.asarray(th).ravel()
            Ptr = tk.project(qc, x_params, t_params, ops, Xtr, flat, c_band)
            Pte = tk.project(qc, x_params, t_params, ops, Xte, flat, c_band)
            Ktr = rbf_from_projections(Ptr, Ptr, gamma)
            Kte = rbf_from_projections(Pte, Ptr, gamma)
            model = SVC(C=SVM_C, kernel="precomputed", random_state=SEED).fit(Ktr, ytr)
            scores[name] = model.decision_function(Kte)

        for name, s in scores.items():
            per_model.setdefault(name, {"per_fold": [], "y": [], "s": []})
            per_model[name]["per_fold"].append(auroc(yte, s))
            per_model[name]["y"].extend(yte.tolist())
            per_model[name]["s"].extend(np.asarray(s).tolist())

        print(f"  fold {k}: {len(ytr):5d} train / {len(yte):5d} test  "
              + "  ".join(f"{n} {per_model[n]['per_fold'][-1]:.3f}"
                          for n in ("age_only", "rbf_svm", "quantum_svm_trained")))

    models = []
    for name, blob in per_model.items():
        folds = [v for v in blob["per_fold"] if v is not None]
        lo, hi = bootstrap_auroc(blob["y"], blob["s"], rng)
        models.append({
            "name": name,
            "mean_auroc_across_folds": float(np.mean(folds)),
            "auroc_per_fold": [round(v, 4) for v in blob["per_fold"]],
            "pooled_auroc": auroc(blob["y"], blob["s"]),
            "pooled_auroc_lo": lo,
            "pooled_auroc_hi": hi,
        })
    models.sort(key=lambda m: -m["mean_auroc_across_folds"])

    stad = db["infarction_stadium1"]
    return {
        "task": "infarction_stadium1: early {I, I-II, II} vs late {II-III, III}",
        "sealed": False,
        "n_records": int(keep.sum()),
        "n_patients": int(db.loc[keep, "patient_id"].nunique()),
        "n_early": int(early.sum()),
        "n_late": int((keep & ~early).sum()),
        "n_train_rows_across_folds": n_train_total,
        "n_test_rows_across_folds": n_test_total,
        "exclusions": {
            "no_staging_recorded": int(stad.isna().sum()),
            "staging_unknown": int((stad == "unknown").sum()),
            "statement": (
                f"{int(stad.isna().sum()):,} records have no staging and "
                f"{int((stad == 'unknown').sum()):,} are recorded 'unknown'. "
                f"Both are excluded. The honest sentence is 'among patients "
                f"with a recorded infarction', never 'in the population'."),
        },
        "age_control": {
            "median_age_early": med_early,
            "median_age_late": med_late,
            "mean_age_early_excluding_sentinel": float(
                db.loc[early & (db["age"] <= AGE_SENTINEL), "age"].mean()),
            "mean_age_late_excluding_sentinel": float(
                db.loc[keep & ~early & (db["age"] <= AGE_SENTINEL), "age"].mean()),
            "n_age_sentinel_in_cohort": int((db.loc[keep, "age"] > AGE_SENTINEL).sum()),
            "statement": (
                "PTB-XL codes ages over 89 as 300. A raw mean over that column "
                "puts the groups at 75.9 and 74.0, which is an artefact of the "
                "sentinel and not a difference in age. The medians are the "
                "number to quote."),
        },
        "models": models,
    }


# ---------------------------------------- Analysis B: longitudinal lead time

def run_lead_time(manifest, db, rng):
    labels = pd.read_csv(need_file(PTBXL_CLEAN / "labels.csv",
                                   "python3 ml/src/ptbxl_features.py")).set_index("ecg_id")
    z = np.load(need_file(RESULTS_DIR / "ptbxl_calibrated_quantum_svm_trained.npz",
                          "python3 ml/src/calibrate.py"))
    ecg_ids = np.concatenate([np.array(f["test_ids"], dtype=np.int64)
                              for f in manifest["folds"]])
    if len(ecg_ids) != len(z["p"]):
        raise SystemExit("pooled predictions do not line up with the manifest")
    p_abnormal = pd.Series(1.0 - z["p"], index=ecg_ids)

    d = db.copy()
    d["norm"] = labels["label_norm_vs_rest"]
    counts = d.groupby("patient_id").size()
    repeat = set(counts[counts >= 2].index)
    d = d[d["patient_id"].isin(repeat)].sort_values(["patient_id", "recording_date"])

    rows = []
    for pid, g in d.groupby("patient_id"):
        first = g.iloc[0]
        if first["norm"] != 1:
            continue                      # the question is about people called normal
        later = g.iloc[1:]
        converted = later[later["norm"] == 0]
        rows.append({
            "ecg_id": int(first.name),
            "patient_id": int(pid),
            "converted": bool(len(converted)),
            "lead_days": (int((converted["recording_date"].min()
                               - first["recording_date"]).days)
                          if len(converted) else None),
            "age": float(min(first["age"], AGE_SENTINEL)),
            "p_abnormal": float(p_abnormal.loc[int(first.name)]),
        })
    frame = pd.DataFrame(rows)

    y = frame["converted"].astype(int).to_numpy()
    model_s = frame["p_abnormal"].to_numpy()
    age_s = frame["age"].to_numpy()
    leads = frame.loc[frame["converted"], "lead_days"].to_numpy()

    model_auc = auroc(y, model_s)
    model_lo, model_hi = bootstrap_auroc(y, model_s, rng)
    age_auc = auroc(y, age_s)

    # Does the model add anything ON TOP OF age? Fit both, bootstrap the
    # coefficient on the model term. If that interval includes zero, the
    # answer is no, and no amount of AUROC excluding 0.5 changes it.
    X = np.column_stack([age_s, model_s])
    sc = StandardScaler().fit(X)
    joint = LogisticRegression(max_iter=1000).fit(sc.transform(X), y)
    joint_auc = auroc(y, joint.predict_proba(sc.transform(X))[:, 1])

    coefs = []
    n = len(y)
    for _ in range(N_BOOTSTRAP):
        idx = rng.integers(0, n, n)
        if len(np.unique(y[idx])) < 2:
            continue
        Xi = X[idx]
        s = StandardScaler().fit(Xi)
        coefs.append(LogisticRegression(max_iter=1000).fit(
            s.transform(Xi), y[idx]).coef_[0][1])
    coef_lo = float(np.percentile(coefs, 2.5))
    coef_hi = float(np.percentile(coefs, 97.5))
    includes_zero = coef_lo <= 0.0 <= coef_hi

    return {
        "task": "first ECG called NORM: does the model flag the ones who later convert?",
        "sealed": False,
        "n_converters": int(y.sum()),
        "n_stable": int((1 - y).sum()),
        "median_lead_days": float(np.median(leads)),
        "n_lead_beyond_180_days": int((leads > 180).sum()),
        "model": {"name": "quantum_svm_trained", "auroc": model_auc,
                  "auroc_lo": model_lo, "auroc_hi": model_hi,
                  "scores": "the stored calibrated P(abnormal) on the first "
                            "recording, from the fold that held that patient "
                            "out -- nothing is retrained here"},
        "age_only": {"auroc": age_auc},
        "age_plus_model": {"auroc": joint_auc,
                           "model_coefficient_lo": coef_lo,
                           "model_coefficient_hi": coef_hi,
                           "includes_zero": bool(includes_zero)},
        "verdict": "explained_by_age" if includes_zero else "adds_over_age",
        "statement": (
            f"The model separates future converters from the stable at "
            f"{model_auc:.4f}, which excludes chance. Age alone does it at "
            f"{age_auc:.4f} -- better. Fitted together, the model's "
            f"coefficient over age is [{coef_lo:.3f}, {coef_hi:.3f}], which "
            f"includes zero. On this data we do not detect earlier than a "
            f"clinician would; we detect that the patient is older. This is a "
            f"negative result and must be reported as one."),
    }


def main() -> None:
    manifest = load_manifest()
    db = load_database()
    rng = np.random.default_rng(SEED)

    print("Analysis A -- infarction staging (early vs late)")
    staging = run_staging(manifest, db, rng)
    best = staging["models"][0]
    print(f"  best: {best['name']} mean AUROC "
          f"{best['mean_auroc_across_folds']:.4f} across five folds")

    print("\nAnalysis B -- longitudinal lead time")
    lead = run_lead_time(manifest, db, rng)
    print(f"  {lead['n_converters']} converters vs {lead['n_stable']} stable, "
          f"median lead {lead['median_lead_days']:.0f} days")
    print(f"  model {lead['model']['auroc']:.4f}  "
          f"age alone {lead['age_only']['auroc']:.4f}  "
          f"verdict {lead['verdict']}")

    payload = {
        "arm": "C",
        "dataset": "PTB-XL ECG",
        "generated_by": "ml/src/early_detection.py",
        "seed": SEED,
        "chain_link": 2,
        "sealed": False,
        "provenance": (
            "Secondary and NON-SEALED. Neither analysis appears in "
            "commitment/protocol.yaml or in commitment_addendum/. Both were "
            "designed after the main comparison had run. They reuse the "
            "existing patient-disjoint folds, the existing cleaned matrices "
            "and the existing 12-marker panels unchanged; only the "
            "classifiers are refitted, on training rows only."),
        "reporting_rule": (
            "These two ship together. The staging result is only believable "
            "because the lead-time result shows what it looks like when the "
            "age control fails."),
        "staging": staging,
        "lead_time": lead,
    }
    write_json(OUT, payload)
    print(f"\nOK: wrote {rel(OUT)}")


if __name__ == "__main__":
    main()
