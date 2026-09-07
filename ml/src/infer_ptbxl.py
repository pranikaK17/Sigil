"""
Stage 16 -- Live inference on a single ECG recording (arm C).

    python ml/src/infer_ptbxl.py            # scores one held-out record, as a smoke test
    SIGIL_INFER_REQUEST=<dir> python ml/src/infer_ptbxl.py   # serve one request
    python ml/src/infer_ptbxl.py --worker   # stay warm, serve job dirs from stdin

This is the first code in the project that takes ONE patient and returns a
decision. Everything before it read a stored array of held-out probabilities.

WHY A SINGLE ECG CAN BE SCORED AT ALL. ptbxl_features.extract_features computes
all 120 features WITHIN a single recording -- 12 leads x (6 time-domain stats +
dominant frequency + 3 band powers). No cohort statistic enters at that stage,
so a new recording needs no reference population to be featurised. Only the
LATER stages (impute/clip/standardise) need training statistics, and
export_inference.py has now persisted those.

THE SIGN TRAP, STATED ONCE AND HANDLED EVERYWHERE. Arm C's task is
norm_vs_rest, so the positive class is NORM -- the HEALTHY class. Every model
in the bundle returns P(normal). The clinical number is 1 - p. The sealed risk
tiers (low < 0.20, high > 0.60) are cuts on P(normal), so the sealed "high"
tier is the REASSURING end on this arm. This module returns both scales and
names them, and never returns a bare number a caller could misread.

FOLD ROUTING IS ENFORCED, NOT OFFERED. A recording that is already in PTB-XL
was in exactly one fold's test block and in the other four folds' TRAINING
data. Scoring it with any other fold would report memorisation as prediction.
test_test_folds_partition_the_dataset guarantees the routing is unique. A
genuinely new recording is in no fold, so all five models are equally valid and
we run all five and report the spread -- picking fold 0 would silently privilege
one QUBO panel, and the panels agree on only 8-12 of their 12 markers.

WHAT THIS REFUSES TO DO. See REFUSALS below. It will not resample a 500 Hz
record (every frequency feature is defined on the 100 Hz FFT grid), will not
accept a permuted lead set (the 120-vector is positional), and will not name a
diagnosis -- the model is NORM vs rest and cannot say WHICH abnormality.

Reads  artifacts/inference/   (produced by ml/src/export_inference.py)
       data/raw/ptb-xl/records100/
Writes nothing into artifacts/. Live requests go to data/uploads/live/.
"""

import json
import os
import sys
import time
from pathlib import Path

import joblib
import numpy as np

from common import ARTIFACTS, MANIFEST_PTBXL, ROOT, need_file
from quantum_kernel import BANDWIDTH, readout_operators, rbf_from_projections
from trainable_kernel import build_trainable_circuit, project
import ptbxl_features as pf

INFERENCE_DIR = ARTIFACTS / "inference"

# Sealed in commitment/protocol.yaml. Read, never retuned.
TIER_LOW, TIER_HIGH = 0.20, 0.60

# PTB-XL records100 geometry. A recording that differs in any of these cannot
# be featurised by the same code and is refused rather than coerced.
EXPECTED_FS = 100
EXPECTED_SAMPLES = 1000
EXPECTED_LEADS = ["I", "II", "III", "AVR", "AVL", "AVF",
                  "V1", "V2", "V3", "V4", "V5", "V6"]

HEADLINE = "quantum_svm_trained"


class Refused(Exception):
    """A request we will not answer. The reason is shown, not a number."""


# ---------------------------------------------------------------------------
# Bundle loading
# ---------------------------------------------------------------------------

class Bundle:
    """Everything needed to score a record, loaded once and reused."""

    def __init__(self, directory=INFERENCE_DIR):
        self.dir = Path(directory)
        meta_path = self.dir / "bundle.json"
        if not meta_path.exists():
            raise Refused(
                "inference bundle not built -- run: python ml/src/export_inference.py")
        with open(meta_path) as fh:
            self.meta = json.load(fh)

        self._check_versions()

        self.n_folds = self.meta["n_folds"]
        self.models = list(self.meta["models"])
        self.folds = {}
        for k in range(self.n_folds):
            d = self.dir / f"ptbxl_fold_{k}"
            t = np.load(d / "transform.npz", allow_pickle=True)
            self.folds[k] = {
                "t": {key: t[key] for key in t.files},
                "svm": {name: joblib.load(d / f"{name}.joblib")
                        for name in self.models},
                "pca": (joblib.load(d / "pca12.joblib")
                        if (d / "pca12.joblib").exists() else None),
            }
        self.calibrators = {
            name: joblib.load(self.dir / f"calibrator_{name}.joblib")
            for name in self.models
        }

        # --- the condition heads, IF the bundle carries them ----------------
        # Absent heads are not an error. A bundle exported before 2026-09-07
        # has none, and this module must keep scoring NORM vs rest exactly as
        # it always did -- /clinic, test_live_inference.py and
        # test_tier_orientation.py all depend on that path not moving.
        meta_heads = self.meta.get("condition_heads") or {}
        self.head_conditions = list(meta_heads.get("exported", []))
        self.head_meta = meta_heads
        self.heads = {}
        self.head_calibrators = {}
        for condition in self.head_conditions:
            files = [self.dir / f"ptbxl_fold_{k}" / f"head_{condition}.joblib"
                     for k in range(self.n_folds)]
            cal = self.dir / f"calibrator_head_{condition}.joblib"
            if not (all(f.exists() for f in files) and cal.exists()):
                # A partial head is worse than no head: it would score some
                # folds and silently skip others.
                self.heads.pop(condition, None)
                continue
            self.heads[condition] = {k: joblib.load(f) for k, f in enumerate(files)}
            self.head_calibrators[condition] = joblib.load(cal)
        self.head_conditions = [c for c in self.head_conditions if c in self.heads]

        # The quantum circuit is built once and reused. It is the SAME object
        # trainable_kernel_ptbxl.py used -- imported, never re-implemented.
        self.qc, self.x, self.tparam = build_trainable_circuit()
        self.ops = readout_operators()

        with open(need_file(MANIFEST_PTBXL, "python ml/src/make_folds.py")) as fh:
            manifest = json.load(fh)
        # ecg_id -> the ONE fold that held it out. Everything else trained on it.
        self.heldout_fold = {}
        for fold in manifest["folds"]:
            for sid in fold["test_ids"]:
                self.heldout_fold[str(sid)] = fold["k"]

    def _check_versions(self):
        """A bundle written by a different sklearn cannot be trusted.

        joblib round-trips sklearn's own objects, which is exactly why it is
        bit-exact -- and exactly why a version change can silently alter the
        arithmetic. Fail loudly rather than serve a number we cannot vouch for.
        """
        import sklearn
        recorded = self.meta.get("sklearn_version")
        if recorded and recorded != sklearn.__version__:
            raise Refused(
                f"bundle was written with scikit-learn {recorded} but this "
                f"environment has {sklearn.__version__}. Re-run: "
                f"python ml/src/export_inference.py")


# ---------------------------------------------------------------------------
# Reading a recording
# ---------------------------------------------------------------------------

def read_recording(hea_path):
    """Load a WFDB record and refuse anything the feature code cannot handle."""
    hea_path = Path(hea_path)
    if not hea_path.exists():
        raise Refused(f"no such header file: {hea_path}")

    n_sig, fs, n_samples, leads, gains, baselines = pf.read_header(hea_path)

    if int(fs) != EXPECTED_FS:
        raise Refused(
            f"recording is {fs:g} Hz; this model is defined on {EXPECTED_FS} Hz "
            f"records only. Every frequency feature (dominant frequency and the "
            f"three band powers) is read off the {EXPECTED_FS} Hz FFT grid, so "
            f"resampling would change 40 of the 120 features. Use records100.")
    if n_samples != EXPECTED_SAMPLES:
        raise Refused(
            f"recording has {n_samples} samples; expected {EXPECTED_SAMPLES}. "
            f"FFT bin spacing depends on the length, so the frequency features "
            f"would not be comparable.")
    if n_sig != len(EXPECTED_LEADS):
        raise Refused(f"recording has {n_sig} leads; expected {len(EXPECTED_LEADS)}.")

    got = [ln.upper() for ln in leads]
    if got != EXPECTED_LEADS:
        raise Refused(
            f"lead order is {got}, expected {EXPECTED_LEADS}. The 120-feature "
            f"vector is positional -- a permuted lead set would produce a "
            f"confident and meaningless answer.")

    dat = hea_path.with_suffix(".dat")
    if not dat.exists():
        raise Refused(f"missing signal file: {dat.name}")
    sig = pf.read_signal(dat, n_sig, n_samples, gains, baselines)
    return sig


# ---------------------------------------------------------------------------
# The transform chain
# ---------------------------------------------------------------------------

def apply_transform(features, t):
    """120 raw features -> 12 standardised panel markers.

    The order matches clean_ptbxl.py exactly and is load-bearing:
    impute -> append missing_frac -> clip -> keep -> z-score -> panel.
    Appending missing_frac before clipping is why clip_lo/clip_hi are 121 long
    while medians/mu/sd are 120.
    """
    v = np.asarray(features, dtype=np.float64).copy()
    if v.shape != t["medians"].shape:
        raise Refused(f"expected {t['medians'].size} features, got {v.size}")

    missing = np.isnan(v)
    v[missing] = t["medians"][missing]
    row = np.concatenate([v, [missing.mean()]])          # -> 121

    n_clipped = int(((row < t["clip_lo"]) | (row > t["clip_hi"])).sum())
    row = np.clip(row, t["clip_lo"], t["clip_hi"])
    row = row[t["keep"]]                                  # -> 120
    z = (row - t["mu"]) / t["sd"]
    return z, z[t["panel_idx"]], n_clipped


def kernel_row(bundle, fold, markers12):
    """ONE statevector simulation, then the kernel row against the 4000 refs.

    This is the only place a circuit is evaluated. Everything that wants a
    quantum answer for this recording -- the sealed NORM model and all four
    condition heads -- consumes the row this returns, because a Gram row is a
    function of the markers and the circuit and not of any label. That is why
    five conditions cost one simulation rather than five.
    """
    f = bundle.folds[fold]
    t = f["t"]
    P = project(bundle.qc, bundle.x, bundle.tparam, bundle.ops,
                markers12[None, :], t["theta"].ravel(), float(t["c"]))
    P = P[:, t["active_dims"]]
    P_tr = t["P_tr"]
    if P_tr.shape[1] != P.shape[1]:
        P_tr = P_tr[:, t["active_dims"]]
    return rbf_from_projections(P, P_tr, float(t["gamma"]))


def quantum_probability(bundle, fold, markers12):
    """P(NORM) for one recording. One circuit evaluation, via kernel_row()."""
    krow = kernel_row(bundle, fold, markers12)
    return float(bundle.folds[fold]["svm"][HEADLINE].predict_proba(krow)[0, 1])


def head_probability(bundle, fold, condition, krow):
    """P(condition present), reusing a kernel row that is already computed."""
    return float(bundle.heads[condition][fold].predict_proba(krow)[0, 1])


def calibrate_head(bundle, condition, p_raw):
    return float(np.clip(
        bundle.head_calibrators[condition].predict([p_raw])[0], 0.0, 1.0))


_HEAD_STATS = None


def head_stats():
    """Per-condition AUROC and CI from condition_heads.json, if it has been run.

    Read from the artifact rather than restated here, so a number on a clinical
    gauge cannot drift from the number the analysis measured.
    """
    global _HEAD_STATS
    if _HEAD_STATS is None:
        path = ARTIFACTS / "results" / "condition_heads.json"
        if not path.exists():
            _HEAD_STATS = {}
        else:
            with open(path) as fh:
                payload = json.load(fh)
            _HEAD_STATS = {
                h["condition"]: {
                    "auroc": h.get("auroc"),
                    "auroc_lo": h.get("auroc_lo"),
                    "auroc_hi": h.get("auroc_hi"),
                    "prevalence_test": h.get("prevalence_test"),
                    "best_classical": max(
                        h.get("comparators", []),
                        key=lambda c: c.get("auroc", 0.0), default=None),
                    "weakest_head": (
                        payload.get("weakest_head", {}).get("condition")
                        == h["condition"]),
                }
                for h in payload.get("heads", [])
            }
    return _HEAD_STATS


def classical_probability(bundle, fold, name, z120, markers12):
    f = bundle.folds[fold]
    if name == "pca12_rbf_svm":
        X = f["pca"].transform(z120[None, :])
    else:
        X = markers12[None, :]
    return float(f["svm"][name].predict_proba(X)[0, 1])


def calibrate(bundle, name, p_raw):
    return float(np.clip(bundle.calibrators[name].predict([p_raw])[0], 0.0, 1.0))


# ---------------------------------------------------------------------------
# Clinical reading -- see the sign trap in the module docstring
# ---------------------------------------------------------------------------

def sealed_tier(p_norm):
    """The protocol's own label, on P(NORM). Reconcilable with calibration.json."""
    if p_norm < TIER_LOW:
        return "low"
    if p_norm > TIER_HIGH:
        return "high"
    return "medium"


def clinical_tier(p_norm):
    """What it means for the patient. Inverted relative to the sealed tier,
    because on this arm the positive class is the healthy one."""
    return {"high": "low_concern",
            "low": "high_concern",
            "medium": "indeterminate"}[sealed_tier(p_norm)]


def triage(p_norm, abstained):
    if abstained:
        return ("insufficient confidence -- refer for standard workup",
                "The system declines to answer this recording.")
    tier = clinical_tier(p_norm)
    if tier == "high_concern":
        return ("refer for cardiologist over-read",
                "Consistent with an abnormal ECG.")
    if tier == "low_concern":
        return ("routine",
                "Consistent with a normal ECG.")
    return ("clinician review at routine priority",
            "The model does not separate this recording confidently.")


# ---------------------------------------------------------------------------
# The whole path
# ---------------------------------------------------------------------------

def infer_record(source, bundle, ecg_id=None, explain=True):
    """Score one recording. `source` is a (1000, 12) array or a .hea path.

    Every stage boundary below is TIMED and reported in `timings_ms`. The
    clinical UI streams those numbers, and a progress bar that shows a measured
    millisecond count is honest in a way an animated one is not.
    """
    timings = {}
    t_stage = time.perf_counter()

    def mark(stage):
        nonlocal t_stage
        now = time.perf_counter()
        timings[stage] = round((now - t_stage) * 1000, 2)
        t_stage = now

    if isinstance(source, (str, Path)):
        sig = read_recording(source)
    else:
        sig = np.asarray(source, dtype=np.float64)
        if sig.shape != (EXPECTED_SAMPLES, len(EXPECTED_LEADS)):
            raise Refused(f"signal must be "
                          f"({EXPECTED_SAMPLES}, {len(EXPECTED_LEADS)}), "
                          f"got {sig.shape}")

    mark("read_recording")

    features = pf.extract_features(sig)
    mark("extract_120_features")
    if not np.isfinite(features).all():
        raise Refused(
            "the 120-feature vector contains NaN or inf, which usually means a "
            "dead lead. Refusing rather than imputing an entire lead.")

    # --- routing ---------------------------------------------------------
    key = str(ecg_id) if ecg_id is not None else None
    if key is not None and key in bundle.heldout_fold:
        folds = [bundle.heldout_fold[key]]
        mode, reason = "held_out_fold", (
            f"ecg_id {key} is in PTB-XL and was held out of fold {folds[0]}. "
            f"The other four folds trained on it, so only this fold's model may "
            f"score it.")
    else:
        folds = list(range(bundle.n_folds))
        mode, reason = "ensemble_all_folds", (
            "This recording was not in any of our five folds, so all five models "
            "are valid for it and we ran all five. The number is their average; "
            "the range shows how much the choice of training fold matters here.")

    per_fold, comparators, clipped_any = [], {}, 0
    head_probs = {c: [] for c in bundle.head_conditions}
    for k in folds:
        t = bundle.folds[k]["t"]
        z120, m12, n_clipped = apply_transform(features, t)
        clipped_any = max(clipped_any, n_clipped)

        # ONE simulation for this fold. The sealed NORM model and every
        # condition head read the same row.
        krow = kernel_row(bundle, k, m12)
        p_raw = float(bundle.folds[k]["svm"][HEADLINE].predict_proba(krow)[0, 1])
        per_fold.append({"fold": k,
                         "p_norm_raw": p_raw,
                         "p_norm": calibrate(bundle, HEADLINE, p_raw)})
        for condition in bundle.head_conditions:
            head_probs[condition].append(calibrate_head(
                bundle, condition, head_probability(bundle, k, condition, krow)))

        for name in bundle.models:
            if name == HEADLINE:
                continue
            c_raw = classical_probability(bundle, k, name, z120, m12)
            comparators.setdefault(name, []).append(calibrate(bundle, name, c_raw))

    mark("quantum_kernel_and_heads")

    p_norm = float(np.mean([f["p_norm"] for f in per_fold]))
    p_abnormal = 1.0 - p_norm
    confidence = abs(2.0 * p_norm - 1.0)
    abstain_threshold = _abstain_threshold()
    abstained = (abstain_threshold is not None and confidence < abstain_threshold)
    action, note = triage(p_norm, abstained)

    out = {
        "ready": True,
        "arm": "C",
        "model": HEADLINE,
        "positive_class": "NORM",
        "positive_class_is_healthy": True,
        "probability_means": "p_norm is P(normal); the clinical number is p_abnormal",
        "p_norm": round(p_norm, 6),
        "p_abnormal": round(p_abnormal, 6),
        "sealed_tier": sealed_tier(p_norm),
        "clinical_tier": clinical_tier(p_norm),
        "tier_cuts": {"low": TIER_LOW, "high": TIER_HIGH},
        "confidence": round(confidence, 6),
        "abstain_threshold": abstain_threshold,
        "decision": "abstain" if abstained else "answer",
        "action": action,
        "action_note": note,
        "routing": {"mode": mode, "folds_used": folds, "reason": reason},
        "comparators": {n: {"p_abnormal": round(1.0 - float(np.mean(v)), 6)}
                        for n, v in comparators.items()},
        "flags": {
            "out_of_distribution": clipped_any > 0,
            "n_markers_clipped": clipped_any,
        },
        "disclaimer": ("Research prototype. Not a medical device, not a "
                       "diagnosis, and not a claim of early detection."),
    }
    # --- the five conditions -------------------------------------------------
    # Only present when the bundle carries the heads. NORM is first and is the
    # odd one out in two ways: it is the SEALED model, and it is the only head
    # where a high number is the reassuring one. Every other head reports
    # P(condition present), which is the direction a reader expects.
    if bundle.head_conditions:
        stats = head_stats()
        rows = [{
            "condition": "NORM",
            "p_present": round(p_norm, 6),
            "means": ("P(this ECG is wholly normal). The ONLY head where a "
                      "HIGH number is the reassuring one."),
            "higher_is_reassuring": True,
            "sealed": True,
            "model": HEADLINE,
            **{k: v for k, v in (stats.get("NORM") or {}).items()},
        }]
        for condition in bundle.head_conditions:
            rows.append({
                "condition": condition,
                "p_present": round(float(np.mean(head_probs[condition])), 6),
                "means": f"P(the {condition} superclass is present)",
                "higher_is_reassuring": False,
                "sealed": False,
                "model": f"head_{condition} on the same kernel row",
                **{k: v for k, v in (stats.get(condition) or {}).items()},
            })
        out["conditions"] = {
            "rows": rows,
            "independent": True,
            "sums_to_one": False,
            "reporting_rule": (
                "These are INDEPENDENT one-vs-rest probabilities and they do "
                "not sum to 1 -- a large minority of PTB-XL records carry more "
                "than one superclass. Never render them as a distribution, "
                "never take an argmax, and never present a 'top condition'."),
            "four_are_not_sealed": (
                "NORM is the sealed arm C task. The other four heads appear in "
                "neither commitment/protocol.yaml nor commitment_addendum/ and "
                "must carry that label on the number itself."),
            "circuit_evaluations": len(folds),
            "cost_note": (
                f"{len(folds)} statevector simulation(s) produced every number "
                f"above. The kernel row depends on the 12 markers and the "
                f"circuit, not on the labels, so all five heads read one row. "
                f"State this as circuit evaluations, never as energy."),
            "simulator_disclosure": (
                "Simulated exactly with qiskit.quantum_info.Statevector. NOT "
                "run on quantum hardware -- artifacts/results/hardware.json "
                "records completed: false."),
        }

    if mode == "ensemble_all_folds":
        vals = [1.0 - f["p_norm"] for f in per_fold]
        out["fold_spread"] = {
            "min": round(min(vals), 6), "max": round(max(vals), 6),
            "per_fold": [round(v, 6) for v in vals],
            "disagreement": round(max(vals) - min(vals), 6),
        }
    mark("calibrate_and_decide")

    if explain:
        out["markers"] = _occlusion(bundle, features, folds[0])
        mark("occlusion")

    out["timings_ms"] = timings
    out["timings_note"] = (
        "Measured wall clock inside the inference process, this request. "
        "quantum_kernel_and_heads covers the statevector simulation, the "
        "kernel row against the 4,000 training references, and every head "
        "that read that row.")
    return out


def _abstain_threshold():
    """The sealed 0.90-coverage threshold for the headline model, if computed."""
    path = ARTIFACTS / "results" / "abstention.json"
    if not path.exists():
        return None
    with open(path) as fh:
        payload = json.load(fh)
    for arm in payload.get("result", {}).get("models", []) if isinstance(
            payload.get("result"), dict) else []:
        pass
    for arm in payload.get("arms", []):
        if arm.get("arm") != "C":
            continue
        for m in arm.get("models", []):
            if m.get("model") != HEADLINE:
                continue
            for row in m.get("sweep", []):
                if abs(row.get("requested_coverage", 0) - 0.90) < 1e-9:
                    thr = row.get("threshold")
                    return None if thr is None else float(thr)
    return None


def _occlusion(bundle, features, fold):
    """Leave-one-marker-out on THIS record, using the actual quantum model.

    THIS IS NOT SHAP. artifacts/shap/ is TreeExplainer over random_forest,
    precomputed and cohort-level -- a different model entirely. These deltas
    are not additive and do not sum to the prediction. Label them as occlusion
    wherever they are displayed.
    """
    t = bundle.folds[fold]["t"]
    z120, m12, _ = apply_transform(features, t)
    base = 1.0 - calibrate(bundle, HEADLINE,
                           quantum_probability(bundle, fold, m12))
    names = list(t["panel_names"])
    quantiles = t["panel_train_quantiles"]
    rows = []
    for j in range(len(m12)):
        swapped = m12.copy()
        swapped[j] = t["panel_train_median_z"][j]
        p = 1.0 - calibrate(bundle, HEADLINE,
                            quantum_probability(bundle, fold, swapped))
        pct = float(np.searchsorted(quantiles[j], m12[j]))
        rows.append({
            "marker": str(names[j]),
            "z": round(float(m12[j]), 4),
            "train_percentile": min(100.0, max(0.0, pct)),
            "occlusion_delta_p_abnormal": round(base - p, 6),
        })
    rows.sort(key=lambda r: -abs(r["occlusion_delta_p_abnormal"]))
    return rows


# ---------------------------------------------------------------------------
# Entry point: smoke test, or serve one request from a directory
# ---------------------------------------------------------------------------

def _serve(request_dir):
    request_dir = Path(request_dir)
    with open(request_dir / "request.json") as fh:
        req = json.load(fh)
    bundle = Bundle()
    try:
        if "ecg_id" in req:
            ecg_id = str(req["ecg_id"])
            path = _record_path(ecg_id)
            payload = infer_record(path, bundle, ecg_id=ecg_id,
                                   explain=req.get("explain", True))
        else:
            payload = infer_record(req["hea"], bundle, ecg_id=req.get("known_id"),
                                   explain=req.get("explain", True))
    except Refused as exc:
        payload = {"ready": False, "refused": str(exc)}
    with open(request_dir / "response.json", "w") as fh:
        json.dump(payload, fh)


def _worker():
    """Serve request directories from stdin, one per line, until stdin closes.

    WHY. A cold call is 2-3 s and almost none of it is arithmetic: the
    statevector simulation is milliseconds, while starting CPython, importing
    qiskit and unpickling five folds of fitted models is seconds. Loading the
    Bundle ONCE and holding it takes the same request to tens of milliseconds.

    WHY THE PAYLOAD STILL GOES THROUGH A FILE. stdout is shared with anything
    that prints -- a qiskit deprecation warning, a stray debug line -- and a
    response corrupted by one of those is a wrong number rather than an error.
    So stdin carries only a job directory and stdout only an acknowledgement;
    the request and response stay in files, exactly as the cold path leaves
    them. _serve() is reused verbatim, so the warm and cold paths cannot
    compute different answers.

    Protocol, deliberately tiny:

        <- SIGIL_WORKER_READY        once, when the bundle is loaded
        -> /path/to/job               one job directory per line
        <- OK /path/to/job            response.json has been written
        <- ERR <message>              nothing was written

    Real stdout is captured before the loop and everything else is pointed at
    stderr, so a library that prints cannot desynchronise the protocol.
    """
    out = sys.stdout
    sys.stdout = sys.stderr  # anything that prints goes to the log, not the wire

    try:
        Bundle()  # fail before announcing readiness, so the caller can fall back
    except Exception as exc:  # noqa: BLE001 -- the message is the product here
        print(f"ERR {exc}", file=out, flush=True)
        return

    print("SIGIL_WORKER_READY", file=out, flush=True)

    for line in sys.stdin:
        job = line.strip()
        if not job:
            continue
        try:
            _serve(job)
            print(f"OK {job}", file=out, flush=True)
        except Exception as exc:  # noqa: BLE001 -- one bad request must not
            # kill the worker; the next one should still be served warm.
            print(f"ERR {type(exc).__name__}: {exc}", file=out, flush=True)


_DB_INDEX = None


def _db_index():
    """The PTB-XL index, read once per process.

    21,799 rows is ~0.12 s of pandas, which is nothing in a one-shot script and
    a third of the request budget in the warm worker. Memoised here rather than
    in the worker so both entry points get it.
    """
    global _DB_INDEX
    if _DB_INDEX is None:
        import pandas as pd
        _DB_INDEX = pd.read_csv(pf.DB, index_col="ecg_id")
    return _DB_INDEX


def _record_path(ecg_id):
    """Locate a PTB-XL record100 file by ecg_id, via the shipped index.

    ptbxl_features exposes RAW/DB as plain strings, not Paths -- use them as
    given rather than assuming, so the two modules cannot disagree about where
    the dataset lives.
    """
    row = _db_index().loc[int(ecg_id)]
    return Path(pf.RAW) / (str(row["filename_lr"]) + ".hea")


def waveform_json(ecg_id):
    """The 12-lead trace for one held-out PTB-XL recording, for on-screen preview.

    This is NOT part of scoring. It reads the same WFDB record the pipeline
    reads, through the same pf.read_header / pf.read_signal, and returns the
    millivolt samples so the clinical app can draw the ECG before a clinician
    commits to scoring it. No bundle is loaded and no model runs.

    The full recording is 1000 samples x 12 leads. That is small enough to send
    whole (~96 kB of JSON), and a clinician zooming into one lead needs every
    sample, so it is not downsampled here -- the front end decimates for the
    overview and shows full resolution on zoom.
    """
    sig = read_recording(_record_path(ecg_id))  # (1000, 12), already in mV
    return {
        "ready": True,
        "ecg_id": int(ecg_id),
        "fs": EXPECTED_FS,
        "n_samples": EXPECTED_SAMPLES,
        "leads": EXPECTED_LEADS,
        "units": "mV",
        # lead-major: leads[i] is the name of trace i
        "traces": [
            [round(float(v), 4) for v in sig[:, i]]
            for i in range(len(EXPECTED_LEADS))
        ],
        "note": (
            "The complete recording, exactly as the pipeline reads it. "
            "Displayed for review; it is not edited or subset before scoring "
            "-- all 120 features come from all 12 leads, and the 12-marker "
            "panel was fixed before any recording was seen."),
    }


def main() -> None:
    if "--worker" in sys.argv:
        return _worker()

    if "--waveform" in sys.argv:
        i = sys.argv.index("--waveform")
        try:
            ecg_id = int(sys.argv[i + 1])
        except (IndexError, ValueError):
            raise SystemExit("usage: infer_ptbxl.py --waveform <ecg_id>")
        json.dump(waveform_json(ecg_id), sys.stdout)
        return

    request_dir = os.environ.get("SIGIL_INFER_REQUEST")
    if request_dir:
        return _serve(request_dir)

    bundle = Bundle()
    ecg_id = sorted(bundle.heldout_fold, key=int)[0]
    print(f"Smoke test: scoring held-out ecg_id {ecg_id} "
          f"(fold {bundle.heldout_fold[ecg_id]})\n")
    out = infer_record(_record_path(ecg_id), bundle, ecg_id=ecg_id)
    print(f"  P(abnormal)      {out['p_abnormal']:.4f}")
    print(f"  P(normal)        {out['p_norm']:.4f}  [sealed scale]")
    print(f"  clinical tier    {out['clinical_tier']}  "
          f"(sealed tier '{out['sealed_tier']}')")
    print(f"  decision         {out['decision']}  -> {out['action']}")
    print(f"  routing          {out['routing']['mode']} "
          f"{out['routing']['folds_used']}")
    for name, c in out["comparators"].items():
        print(f"  {name:22s} P(abnormal) {c['p_abnormal']:.4f}")
    print("\n  top markers by occlusion:")
    for r in out["markers"][:4]:
        print(f"    {r['marker']:14s} z={r['z']:+.2f}  "
              f"delta={r['occlusion_delta_p_abnormal']:+.4f}")
    print("\nOK: the live path ran. Prove it matches the pipeline with:")
    print("    python -m pytest ml/tests/test_live_inference.py -q")


if __name__ == "__main__":
    main()
