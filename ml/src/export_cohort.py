"""Arm C / P2.1 — freeze a screening cohort the demo can run without computing.

Run from the repository root, takes no arguments:

    python3 ml/src/export_cohort.py

Writes:

    artifacts/cohort/ptbxl_screening.json

WHAT THIS IS FOR
----------------
The Screening demo has to survive a stage: no network, no model, no simulator,
no chance of a spinner in front of a judge. So everything it needs is frozen
here, from artifacts that already exist. Nothing is recomputed and nothing is
invented -- every probability in this file was produced by the fold that held
that patient out, during the measured run.

TWO THINGS THIS FILE DECLARES ABOUT ITSELF, because both change what the demo
means and neither is visible from the numbers alone.

1. THE COHORT IS RE-WEIGHTED, AND THAT IS DELIBERATE. PTB-XL is a referral
   population: 58.4% of its recordings are abnormal. Screening is the opposite
   situation -- you look at people who seem fine, and most of them are. A
   worklist built at 58% prevalence is not a screening worklist, and the
   "picking at random" baseline would look far better than random picking ever
   looks in a clinic.

   So the cohort is drawn at PREVALENCE 0.20, which is not a number we chose
   today: it is the top of `prevalence_sweep` in commitment/protocol.yaml,
   sealed on 2026-09-02. Re-weighting changes WHICH patients are in the file.
   It does not touch any patient's probability, which still comes from the fold
   that held them out. This is the same operation robustness.py's prevalence
   sweep performs, and like that sweep it states its own orientation.

   Both prevalences are written into the file, and the screen must show it.

2. THE POSITIVE CLASS IS THE HEALTHY ONE. Arm C's task is norm_vs_rest, so a
   stored p is P(NORM) = P(healthy). Every clinical number here is 1 - p. The
   direction is taken from common.positive_class_is_healthy() rather than
   assumed -- guessing it is how "Risk tier: High" ended up over arm C's
   healthiest patients on Day 6.

WHICH MODEL. quantum_svm_trained -- the quantum arm, because the demo is about
this platform. It is NOT the best model on arm C: pca12_rbf_svm scores 0.8314
against 0.8089. That is recorded in the file so no screen can quietly imply
otherwise.

WHAT COMES OUT. About 200 patients, each with: age, sex, the calibrated
probability, the sealed and clinical risk tiers, whether the system declines to
answer at the sealed 0.90 coverage target, the diagnostic superclasses the
cardiologist actually recorded, and a 250-point lead II trace in mV so the UI
can draw a real ECG offline. Plus three referral orderings -- the platform's,
by age alone, and random -- so the Reveal counts stored hits rather than
re-deriving a ranking in the browser.
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd

import ptbxl_features as pf
from common import (
    ARTIFACTS,
    COMMITMENT,
    RESULTS_DIR,
    SEED,
    die,
    need_file,
    positive_class_is_healthy,
    rel,
    write_json,
)

MODEL = "quantum_svm_trained"
N_COHORT = 200
TRACE_POINTS = 250          # enough to see rhythm and QRS shape at 100 Hz
TRACE_LEAD = "II"           # the rhythm lead a clinician reads first
DEMO_CAPACITY = 20          # "your clinic can review 20 today"

CLEAN = ARTIFACTS / "clean" / "ptbxl"
FOLDS = ARTIFACTS / "folds"
OUT = ARTIFACTS / "cohort" / "ptbxl_screening.json"


# --------------------------------------------------------------- the seal

def sealed(key, cast):
    """Read a value out of the sealed protocol rather than restating it here.

    A constant copied out of commitment/protocol.yaml is a constant that can
    drift away from the seal. Reading it means it cannot.
    """
    for line in (COMMITMENT / "protocol.yaml").read_text().splitlines():
        stripped = line.strip()
        if stripped.startswith(f"{key}:"):
            return cast(stripped.split(":", 1)[1].strip())
    die(f"could not read {key} from commitment/protocol.yaml")


def sealed_tiers():
    """risk_tiers: { low: 0.20, high: 0.60 } -- cuts on P(positive)."""
    raw = sealed("risk_tiers", str)
    body = raw.strip("{} ")
    out = {}
    for part in body.split(","):
        name, value = part.split(":")
        out[name.strip()] = float(value)
    if set(out) != {"low", "high"}:
        die(f"unexpected risk_tiers in the sealed protocol: {raw}")
    return out["low"], out["high"]


def sealed_prevalence():
    """The demo prevalence is the top of the sealed sweep, not a fresh choice."""
    raw = sealed("prevalence_sweep", str)
    values = [float(v) for v in raw.strip("[] ").split(",")]
    return max(values)


# ------------------------------------------------------------ the inputs

def load_pooled():
    """Pooled calibrated predictions, mapped back to ecg_id.

    The stored arrays are fold-major -- fold 0's test rows, then fold 1's, and
    so on -- NOT the row order of labels.csv. Rebuilding that order from the
    manifest and then asserting the labels match is the only thing standing
    between this file and a silently shuffled cohort.
    """
    manifest_path = need_file(FOLDS / "fold_manifest_ptbxl.json",
                              "python3 ml/src/make_folds.py")
    with open(manifest_path) as fh:
        manifest = json.load(fh)

    npz_path = need_file(RESULTS_DIR / f"ptbxl_calibrated_{MODEL}.npz",
                         "python3 ml/src/calibrate.py")
    z = np.load(npz_path)

    ecg_ids, folds = [], []
    for f in manifest["folds"]:
        ecg_ids.extend(int(i) for i in f["test_ids"])
        folds.extend([int(f["k"])] * len(f["test_ids"]))
    ecg_ids = np.array(ecg_ids, dtype=np.int64)
    folds = np.array(folds, dtype=np.int64)

    if len(ecg_ids) != len(z["p"]):
        die(f"manifest holds {len(ecg_ids)} test rows but "
            f"{rel(npz_path)} holds {len(z['p'])}. Re-run calibrate.py.")
    if not np.array_equal(folds, z["fold"]):
        die("fold labels disagree between the manifest and the stored "
            "predictions. The pooled arrays are not in fold order any more.")

    labels_path = need_file(CLEAN / "labels.csv",
                            "python3 ml/src/ptbxl_features.py")
    labels = pd.read_csv(labels_path).set_index("ecg_id")
    if not np.array_equal(z["y"], labels.loc[ecg_ids, "label_norm_vs_rest"].to_numpy()):
        die("labels.csv and the stored predictions disagree once aligned by "
            "ecg_id. Do not export a cohort until that is understood.")

    return manifest, ecg_ids, folds, z["p"].astype(float), z["y"].astype(int), labels


def abstention_threshold(target):
    """The sealed-coverage cut on |2p - 1|, as abstain.py measured it."""
    path = need_file(RESULTS_DIR / "abstention.json", "python3 ml/src/abstain.py")
    with open(path) as fh:
        payload = json.load(fh)
    for arm in payload["arms"]:
        if arm["arm"] != "C":
            continue
        for model in arm["models"]:
            if model["model"] == MODEL:
                at = model.get("at_sealed_target")
                if not at:
                    die(f"abstention.json has no sealed-target row for {MODEL}")
                return float(at["threshold"]), float(at["achieved_coverage"])
    die(f"abstention.json has no arm C entry for {MODEL}. Re-run "
        f"ml/src/abstain.py -- the artifact is stale, not broken.")


def model_auroc(name):
    path = need_file(RESULTS_DIR / "metrics_ptbxl.json",
                     "python3 ml/src/quantum_svm_ptbxl.py")
    with open(path) as fh:
        for row in json.load(fh)["models"]:
            if row["name"] == name:
                return float(row["auroc"])
    die(f"metrics_ptbxl.json has no model {name}")


# ------------------------------------------------------------ the cohort

def draw(rng, disease, healthy, n_total, prevalence, patient_of):
    """Pick the cohort at the sealed prevalence, one recording per patient.

    2,111 PTB-XL patients contribute more than one recording. Two rows for the
    same person in a worklist is a visible flaw in a clinical demo and would
    also double-count them in the Reveal, so the draw is patient-disjoint.
    """
    n_disease = int(round(n_total * prevalence))
    n_healthy = n_total - n_disease

    def take(pool, want):
        chosen, seen = [], set()
        for idx in rng.permutation(pool):
            pid = patient_of[idx]
            if pid in seen:
                continue
            seen.add(pid)
            chosen.append(int(idx))
            if len(chosen) == want:
                break
        if len(chosen) < want:
            die(f"only {len(chosen)} patient-disjoint rows available, wanted {want}")
        return chosen, seen

    picked_d, seen = take(disease, n_disease)
    # Exclude patients already drawn, so the two halves cannot share a person.
    healthy_free = np.array([i for i in healthy if patient_of[i] not in seen])
    picked_h, _ = take(healthy_free, n_healthy)
    return sorted(picked_d + picked_h)


def trace_for(rel_path):
    """250 points of lead II, in mV, from the raw record.

    Reuses ptbxl_features' reader rather than parsing WFDB a second time --
    same rule as the feature extractor and the circuit: one of each, ever.
    """
    base = f"{pf.RAW}/{rel_path}"
    n_sig, fs, n_samples, lead_names, gains, baselines = pf.read_header(base + ".hea")
    if TRACE_LEAD not in lead_names:
        die(f"{base}.hea has no lead {TRACE_LEAD}; leads are {lead_names}")
    sig = pf.read_signal(base + ".dat", n_sig, n_samples, gains, baselines)
    lead = sig[:, lead_names.index(TRACE_LEAD)]

    # Decimate by an even stride rather than resampling: the demo needs a
    # recognisable ECG, not a signal-processing result, and a stride cannot
    # invent a feature that was not there.
    step = max(1, len(lead) // TRACE_POINTS)
    thinned = lead[::step][:TRACE_POINTS]
    return [round(float(v), 4) for v in thinned], float(fs), step


def tier(p, low, high):
    return "low" if p < low else ("high" if p > high else "medium")


def main() -> None:
    manifest, ecg_ids, folds, p_pos, y_pos, labels = load_pooled()

    healthy_is_positive = positive_class_is_healthy(
        FOLDS / "fold_manifest_ptbxl.json")
    if not healthy_is_positive:
        die("arm C's positive class is no longer the healthy one. Every "
            "clinical number in this script assumes p_abnormal = 1 - p; "
            "re-read the orientation block before changing it.")

    low, high = sealed_tiers()
    prevalence = sealed_prevalence()
    target = sealed("abstention_target", float)
    threshold, achieved_coverage = abstention_threshold(target)

    p_abnormal = 1.0 - p_pos
    is_disease = (y_pos == 0)          # positive class is NORM, so 0 is disease
    confidence = np.abs(2.0 * p_pos - 1.0)
    answered = confidence >= threshold

    # pf.DB and pf.RAW are strings, not Paths -- ptbxl_features uses os.path
    # throughout. Wrap rather than assume; this exact mismatch already cost
    # an hour in infer_ptbxl.py.
    db_path = need_file(Path(pf.DB), "see docs/DATA.md -- download PTB-XL")
    db = pd.read_csv(db_path).set_index("ecg_id")
    patient_of = db.loc[ecg_ids, "patient_id"].to_numpy()

    rng = np.random.default_rng(SEED)
    picked = draw(rng, np.flatnonzero(is_disease), np.flatnonzero(~is_disease),
                  N_COHORT, prevalence, patient_of)

    print(f"Cohort: {len(picked)} recordings at prevalence {prevalence:.0%} "
          f"(source prevalence {is_disease.mean():.4f}), seed {SEED}")
    print(f"Reading {len(picked)} lead {TRACE_LEAD} traces from {pf.RAW}")

    patients, strides = [], set()
    for row in picked:
        ecg_id = int(ecg_ids[row])
        meta = db.loc[ecg_id]
        trace, fs, step = trace_for(meta["filename_lr"])
        strides.add(step)
        patients.append({
            "ecg_id": ecg_id,
            "patient_id": int(meta["patient_id"]),
            "fold": int(folds[row]),
            "age": int(meta["age"]) if pd.notna(meta["age"]) else None,
            "sex": "female" if int(meta["sex"]) == 1 else "male",
            # p_positive is P(NORM). Kept so the file reconciles with
            # calibration.json, which is defined on the positive class.
            "p_positive": round(float(p_pos[row]), 6),
            "p_abnormal": round(float(p_abnormal[row]), 6),
            "sealed_tier": tier(float(p_pos[row]), low, high),
            "clinical_tier": tier(float(p_abnormal[row]), low, high),
            "confidence": round(float(confidence[row]), 6),
            "answered": bool(answered[row]),
            "truth_abnormal": bool(is_disease[row]),
            "superclasses": str(labels.loc[ecg_id, "superclasses"]),
            "trace_mv": trace,
        })

    if len(strides) != 1:
        die(f"records were decimated by different strides {sorted(strides)}; "
            f"the traces would not share a time axis")

    order_model = [q["ecg_id"] for q in
                   sorted((r for r in patients if r["answered"]),
                          key=lambda r: (-r["p_abnormal"], r["ecg_id"]))]
    order_model_all = [q["ecg_id"] for q in
                       sorted(patients, key=lambda r: (-r["p_abnormal"], r["ecg_id"]))]
    order_age = [q["ecg_id"] for q in
                 sorted(patients, key=lambda r: (-(r["age"] or 0), r["ecg_id"]))]
    order_random = [int(e) for e in
                    np.random.default_rng(SEED).permutation(
                        [r["ecg_id"] for r in patients])]

    truth = {r["ecg_id"]: r["truth_abnormal"] for r in patients}

    def hits(order, k):
        return int(sum(truth[e] for e in order[:k]))

    reveal = {
        "capacity": DEMO_CAPACITY,
        "platform": hits(order_model, DEMO_CAPACITY),
        "platform_including_declined": hits(order_model_all, DEMO_CAPACITY),
        "age_alone": hits(order_age, DEMO_CAPACITY),
        "random": hits(order_random, DEMO_CAPACITY),
        "note": (
            "Counts of patients who really did have an abnormality, among the "
            "first 20 each strategy would review. Held-out data, real ground "
            "truth. `platform` skips the patients the system declines to "
            "answer on; `platform_including_declined` ranks them anyway, and "
            "is reported so the abstention cannot be read as cherry-picking."),
    }

    n_declined = sum(1 for r in patients if not r["answered"])
    payload = {
        "arm": "C",
        "dataset": "PTB-XL ECG",
        "model": MODEL,
        "model_auroc": model_auroc(MODEL),
        "generated_by": "ml/src/export_cohort.py",
        "seed": SEED,
        "n_patients": len(patients),
        "chain_link": 1,
        "cohort_construction": {
            "prevalence": prevalence,
            "prevalence_source": "commitment/protocol.yaml prevalence_sweep, "
                                 "sealed 2026-09-02 -- the top of the sealed sweep",
            "source_prevalence": round(float(is_disease.mean()), 4),
            "patient_disjoint": True,
            "statement": (
                f"PTB-XL is a referral population: {is_disease.mean():.1%} of "
                f"its recordings are abnormal. Screening is the opposite "
                f"situation. This cohort is drawn at the sealed "
                f"{prevalence:.0%} prevalence so the worklist behaves like a "
                f"screening worklist. Re-weighting changes which patients are "
                f"here; it does not change any patient's probability, which "
                f"still comes from the fold that held them out."),
        },
        "orientation": {
            "positive_class": manifest["positive_class"],
            "positive_class_is_healthy": True,
            "p_abnormal": "1 - p_positive",
            "note": "Arm C's positive class is NORM, the healthy class. Every "
                    "clinical number here is oriented to disease.",
        },
        "risk_tiers": {"low": low, "high": high,
                       "defined_on": "P(positive) for sealed_tier, "
                                     "P(abnormal) for clinical_tier"},
        "abstention": {
            "sealed_target_coverage": target,
            "confidence": "|2p - 1| on the calibrated probability",
            "threshold": threshold,
            "achieved_coverage_full_test_set": achieved_coverage,
            "n_declined_in_cohort": n_declined,
            "statement": "The system declines to answer on these patients "
                         "rather than returning a low-confidence number.",
        },
        "honesty": {
            "not_the_best_model": (
                f"pca12_rbf_svm scores {model_auroc('pca12_rbf_svm'):.4f} on "
                f"this arm against {MODEL}'s {model_auroc(MODEL):.4f}. The "
                f"demo uses the quantum model because the demo is about this "
                f"platform, not because it won."),
            "not_a_screening_population": (
                "PTB-XL patients were recorded because someone ordered an "
                "ECG. Nothing here establishes how the panel behaves on people "
                "who were never referred."),
        },
        "trace": {
            "lead": TRACE_LEAD,
            "n_points": TRACE_POINTS,
            "units": "mV",
            "source_hz": 100,
            "decimation_stride": strides.pop(),
            "note": "Decimated by an even stride from records100, not "
                    "resampled -- a stride cannot invent a feature.",
        },
        "orderings": {
            "by_model": order_model,
            "by_model_including_declined": order_model_all,
            "by_age": order_age,
            "random": order_random,
        },
        "reveal_at_capacity": reveal,
        "patients": patients,
    }

    write_json(OUT, payload)

    print(f"  {n_declined} of {len(patients)} declined at the sealed "
          f"{target:.0%} coverage target")
    print(f"  Reveal at capacity {DEMO_CAPACITY}: platform "
          f"{reveal['platform']}, age alone {reveal['age_alone']}, "
          f"random {reveal['random']} "
          f"(of {sum(truth.values())} abnormal in the cohort)")
    print(f"OK: wrote {rel(OUT)}")


if __name__ == "__main__":
    main()
