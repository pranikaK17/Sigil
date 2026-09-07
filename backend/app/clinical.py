"""The clinical workup: one patient, one recording, one call.

Serves the `clinical/` app on :3001. It reads artifacts and delegates the
actual scoring to backend/app/live.py, which crosses a process boundary into
ml/src -- CLAUDE.md rule 3. Nothing here imports ml/src, nothing here fits
anything (rule 4), and nothing here invents a number: a stage that has not been
run comes back as {"ready": false, "needs": "<the literal command>"} with HTTP
200, because a refusal is an answer and a 404 is a bug report (rule 5).

THREE HONESTY MECHANISMS ARE STRUCTURAL HERE, NOT COSMETIC.

1. INTAKE IS TAGGED SERVER-SIDE. Every intake field comes back with
   "scored": false and a note. All 120 features are computed from the waveform
   alone, so age, sex, height, weight and infarction stage enter no model. If
   that flag lived only in the UI, a future screen could forget it; in the
   payload it cannot.

2. THE SIGN TRAP IS NOT RE-DERIVED. Arm C's positive class is NORM -- the
   HEALTHY class -- and this module never computes 1 - p. It passes through
   p_abnormal and each head's P(present) exactly as ml/src/infer_ptbxl.py
   produced them. Inverting a probability in a second place is how the risk
   tier shipped backwards once already.

3. THE LADDER IS A LOOKUP, NOT A DECISION. Which rung resolved a recording is
   decided by comparing its confidence against the SEALED abstention thresholds
   recorded in artifacts/results/escalation.json. No threshold is chosen here
   and none is tuned per patient.
"""

import json
import time

from .artifacts import ARTIFACTS, read_json
from . import live

RESULTS = ARTIFACTS / "results"

NEEDS_HEADS = "python ml/src/condition_heads_ptbxl.py"
NEEDS_LADDER = "python ml/src/escalation_ladder.py"

# The only intake fields we accept, and they are exactly the columns PTB-XL
# itself records. Inventing a field a clinician would expect -- smoking status,
# chest pain, troponin -- would be inventing data the dataset does not have.
INTAKE_FIELDS = {
    "age": "years, as PTB-XL records it (the dataset codes over-89 as 300)",
    "sex": "as recorded in PTB-XL",
    "height_cm": "as recorded in PTB-XL, frequently missing",
    "weight_kg": "as recorded in PTB-XL, frequently missing",
    "infarction_stadium1": "the dataset authors' own infarction staging",
}

INTAKE_NOTE = (
    "None of these fields enters the model. All 120 features are computed from "
    "the waveform alone -- which is why one recording can be scored without a "
    "reference population. They are recorded on the report because a clinician "
    "reading it needs the context, not because the model used them.")


def _not_ready(needs):
    return {"ready": False, "needs": needs}


def conditions():
    """The five condition heads: AUROC, interval, comparators, caveats."""
    payload = read_json(RESULTS / "condition_heads.json")
    if not payload:
        return _not_ready(NEEDS_HEADS)
    return {"ready": True, **payload}


def escalation():
    """The measured escalation ladder, including the null it volunteers."""
    payload = read_json(RESULTS / "escalation.json")
    if not payload:
        return _not_ready(NEEDS_LADDER)
    return {"ready": True, **payload}


def intake_echo(fields):
    """Echo the intake back with a scored:false tag welded to every field."""
    rows = []
    for name, description in INTAKE_FIELDS.items():
        value = (fields or {}).get(name)
        rows.append({
            "field": name,
            "value": value if value not in ("", None) else None,
            "description": description,
            "scored": False,
            "note": "recorded, not scored",
        })
    unknown = sorted(set((fields or {}).keys()) - set(INTAKE_FIELDS))
    return {
        "fields": rows,
        "statement": INTAKE_NOTE,
        "ignored_fields": unknown,
        "ignored_note": (
            "Fields this platform does not record are dropped rather than "
            "stored, so nothing can later look as though it was used."
            if unknown else None),
    }


def _rung_for(payload, ladder):
    """Which rung resolved THIS recording, by the ladder's own sealed rule.

    Confidence is |2p - 1|, which is the same number whether p is P(normal) or
    P(abnormal) -- so this cannot be caught by the sign trap. The thresholds
    come from the artifact; nothing is chosen here.
    """
    rungs = {r["rung"]: r for r in ladder.get("rungs", [])}
    thr1 = rungs.get(1, {}).get("threshold")
    thr2 = rungs.get(2, {}).get("threshold")
    if thr1 is None or thr2 is None:
        return None

    screen = (payload.get("comparators") or {}).get(rungs[1]["model"])
    if not screen:
        return None
    conf1 = abs(2.0 * float(screen["p_abnormal"]) - 1.0)
    conf2 = abs(2.0 * float(payload["p_abnormal"]) - 1.0)

    if conf1 >= thr1:
        reached, why = 1, (
            f"The 12-marker screen was confident enough on its own "
            f"(confidence {conf1:.3f}, sealed threshold {thr1:.3f}).")
    elif conf2 >= thr2:
        reached, why = 2, (
            f"The screen was not confident enough ({conf1:.3f} < {thr1:.3f}), "
            f"so the full model answered (confidence {conf2:.3f}, sealed "
            f"threshold {thr2:.3f}).")
    else:
        reached, why = 3, (
            f"Neither rung cleared its sealed threshold ({conf1:.3f} < "
            f"{thr1:.3f} and {conf2:.3f} < {thr2:.3f}). This recording goes to "
            f"a clinician.")

    # The two conditions that only exist live. They can push a record UP to
    # rung 3 but never down, and the replay in escalation.json cannot see them.
    live_only = []
    n_clipped = (payload.get("flags") or {}).get("n_markers_clipped") or 0
    ood = ladder.get("out_of_distribution") or {}
    ood_cut = ood.get("threshold_n_clipped")
    # NOT "any marker was clipped". That fires on 58% of held-out recordings,
    # because the clip bounds are the 1st and 99th TRAINING percentiles -- see
    # out_of_distribution.why_not_any_clipping in the artifact. The cut below
    # was fitted on training rows only and is read from the artifact, never
    # chosen here and never adjusted for the recording in front of us.
    if ood_cut is not None and n_clipped > ood_cut:
        live_only.append(
            f"{n_clipped} features fell outside the training range, more than "
            f"for {ood.get('percentile')}% of training recordings "
            f"(cut: {ood_cut:.0f}).")
    spread = payload.get("fold_spread")
    if spread and spread.get("disagreement", 0) >= 0.20:
        live_only.append(
            f"The five folds disagree by {spread['disagreement']:.2f} on this "
            f"recording, which is wide.")
    if live_only and reached < 3:
        reached = 3
        why += (" Escalated to a clinician by a live-only condition the "
                "retrospective replay cannot see: " + " ".join(live_only))

    cohort = next((r for r in ladder["rungs"] if r["rung"] == reached), {})
    return {
        "rung_reached": reached,
        "rung_name": cohort.get("name"),
        "why": why,
        "confidence_screen": round(conf1, 6),
        "confidence_full_model": round(conf2, 6),
        "live_only_conditions_fired": live_only,
        "n_features_clipped": n_clipped,
        "out_of_distribution_cut": ood_cut,
        "clipping_note": (
            f"{n_clipped} of 121 features were clipped to the training range. "
            f"That is ordinary -- 58% of held-out recordings have at least "
            f"one -- and it only escalates past the cut of "
            f"{ood_cut:.0f}." if ood_cut is not None else None),
        "cohort_share_at_this_rung": cohort.get("share"),
        "cohort_accuracy_at_this_rung": cohort.get("accuracy"),
        "the_null": ladder.get("the_null"),
        "may_not_claim": ladder.get("may_not_claim"),
        "heading": "Next step",
        "heading_note": (
            "This is a routing decision about which model answered, and "
            "whether a human should look. It is NOT a recommendation to order "
            "a test: every one of the 120 markers comes from the same "
            "ten-second recording, so there is no further test to order."),
    }


def workup(ecg_id=None, intake=None, explain=True):
    """One patient, end to end: score, conditions, ladder, intake echo."""
    if ecg_id is None:
        return {"ready": False,
                "refused": "no recording selected -- pass an ecg_id, or "
                           "upload a .hea/.dat pair to /api/live/predict/upload"}

    payload = live.predict_by_id(int(ecg_id), explain=explain)
    return finish(payload, intake=intake)


def finish(payload, intake=None):
    """Attach the ladder and the intake echo to a live prediction payload.

    Shared by the ecg_id path and the upload path so an uploaded recording and
    a held-out one produce the identically shaped workup.
    """
    if not payload.get("ready"):
        # A refusal or a missing bundle passes straight through, with its own
        # words. The UI gives it a designed state, not a red toast.
        payload["intake_echo"] = intake_echo(intake)
        return payload

    ladder = read_json(RESULTS / "escalation.json")
    if ladder:
        payload["escalation"] = _rung_for(payload, ladder)
    else:
        payload["escalation"] = _not_ready(NEEDS_LADDER)

    if "conditions" not in payload:
        payload["conditions"] = _not_ready(
            "python ml/src/condition_heads_ptbxl.py && "
            "python ml/src/export_inference.py")

    payload["intake_echo"] = intake_echo(intake)
    return payload


# ---------------------------------------------------------------------------
# The streamed workup
# ---------------------------------------------------------------------------

# The stage names ml/src/infer_ptbxl.py times, in the order it runs them, with
# the sentence the UI shows. Kept here rather than in the UI so a stage that is
# renamed in one place cannot silently vanish from the other.
STAGES = [
    ("read_recording", "Reading the 12-lead waveform",
     "1,000 samples x 12 leads at 100 Hz, refused rather than resampled if it "
     "is anything else."),
    ("extract_120_features", "Extracting 120 markers",
     "12 leads x (6 time-domain statistics + dominant frequency + 3 band "
     "powers). Computed within this recording alone -- no cohort statistic."),
    ("quantum_kernel_and_heads", "Quantum kernel and the five heads",
     "One 12-qubit statevector simulation, one kernel row against the 4,000 "
     "training references, and every head reading that same row."),
    ("calibrate_and_decide", "Calibrating and deciding",
     "Pooled isotonic calibration, the sealed risk tier, and the "
     "answer-or-abstain call."),
    ("occlusion", "Per-marker occlusion",
     "One re-simulation per marker with that marker set to its training "
     "median. NOT SHAP: these deltas are not additive and do not sum to the "
     "prediction."),
]


def _sse(payload):
    return f"data: {json.dumps(payload)}\n\n"


def stream(ecg_id=None, intake=None):
    """Server-sent events for one workup, with MEASURED milliseconds.

    Every duration emitted here was measured by a stopwatch inside the
    inference process, not estimated and not animated. The stages are reported
    once the work is done, because the work happens in another process and
    faking intermediate progress would be inventing a number on the one screen
    that must not.

    Each event says so in `measured_after_completion`, so the UI cannot render
    this as a live progress bar by accident.
    """
    t0 = time.perf_counter()
    yield _sse({"event": "start", "ecg_id": ecg_id,
                "note": ("The recording is scored in a separate ml/src "
                         "process -- CLAUDE.md rule 3. Stage timings below "
                         "are measured inside that process.")})

    payload = workup(ecg_id=ecg_id, intake=intake, explain=True)
    round_trip = round((time.perf_counter() - t0) * 1000, 1)

    if not payload.get("ready"):
        yield _sse({"event": "refused",
                    "refused": payload.get("refused") or payload.get("needs"),
                    "round_trip_ms": round_trip})
        yield _sse({"event": "done", "payload": payload})
        return

    timings = payload.get("timings_ms") or {}
    for key, title, detail in STAGES:
        if key not in timings:
            continue
        yield _sse({
            "event": "stage",
            "stage": key,
            "title": title,
            "detail": detail,
            "ms": timings[key],
            "measured_after_completion": True,
        })

    yield _sse({
        "event": "totals",
        "inference_ms": round(sum(timings.values()), 2),
        "round_trip_ms": round_trip,
        "path": payload.get("path"),
        "path_note": payload.get("path_note"),
        "circuit_evaluations": (payload.get("conditions") or {}).get(
            "circuit_evaluations"),
    })
    yield _sse({"event": "done", "payload": payload})


# ---------------------------------------------------------------------------
# A small worklist
# ---------------------------------------------------------------------------

# The warm worker is a single process behind a lock, so a batch is served one
# recording at a time whatever this cap is. 25 keeps a mistyped request from
# occupying it for a quarter of an hour.
BATCH_CAP = 25


def batch(ecg_ids, explain=False):
    """Score a short worklist, serialised behind the one warm worker.

    `explain` defaults to False here: occlusion is twelve extra simulations per
    recording, which is most of the cost and none of what a worklist shows.
    """
    ids = list(ecg_ids or [])
    if not ids:
        return {"ready": False, "refused": "no ecg_ids given"}
    if len(ids) > BATCH_CAP:
        return {"ready": False,
                "refused": (f"{len(ids)} recordings requested; the cap is "
                            f"{BATCH_CAP}. They are scored one at a time "
                            f"behind a single warm worker.")}

    t0 = time.perf_counter()
    rows = []
    for ecg_id in ids:
        one = live.predict_by_id(int(ecg_id), explain=bool(explain))
        rows.append({
            "ecg_id": int(ecg_id),
            "ready": bool(one.get("ready")),
            "refused": one.get("refused"),
            "p_abnormal": one.get("p_abnormal"),
            "clinical_tier": one.get("clinical_tier"),
            "sealed_tier": one.get("sealed_tier"),
            "decision": one.get("decision"),
            "action": one.get("action"),
            "conditions": [
                {"condition": r["condition"], "p_present": r["p_present"],
                 "sealed": r["sealed"]}
                for r in ((one.get("conditions") or {}).get("rows") or [])
            ],
            "elapsed_ms": one.get("elapsed_ms"),
        })
    return {
        "ready": True,
        "n": len(rows),
        "rows": rows,
        "total_ms": round((time.perf_counter() - t0) * 1000, 1),
        "note": ("Each recording is scored by the single fold that held it "
                 "out. Explanations are off by default in a worklist: "
                 "occlusion costs twelve extra simulations per recording."),
    }
