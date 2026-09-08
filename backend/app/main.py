"""
Sigil API. Reads artifacts, serves JSON, trains nothing.

    cd backend && uvicorn app.main:app --reload --port 8000

Every route returns {"ready": false, "needs": "<what to run>"} when its
artifact is missing, so the frontend can show an empty state instead of a
number somebody invented. That is CLAUDE.md rule 5, and it is the difference
between a blank panel and a lie.

Most routes take ?arm=A (gene expression, the sealed arm) or ?arm=C (PTB-XL
ECG). Unknown arms are rejected rather than silently defaulting.

Check it is working:
    curl localhost:8000/api/health
    curl localhost:8000/api/arms
"""

import io
import json
from pathlib import Path

import numpy as np
import pandas as pd
from fastapi import Body, FastAPI, File, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from .artifacts import (ARMS, ARTIFACTS, COMMITMENT, ROOT, arm_config,
                        available_arms, class_orientation, cohort, read_json,
                        read_npz, results)
import threading

from . import clinical, live, plain, replay
from .train import stream as train_stream
from .train import upload_stream

UPLOADS = ROOT / "data" / "uploads"
MAX_UPLOAD_BYTES = 200_000_000

app = FastAPI(title="Sigil API", version="1.0")

# Two front ends in development: the research dashboard on 3000 and the
# clinical workup app on 3001. Both talk to this one API. Kept explicit
# rather than "*" so the demo machine is not serving this to anything on the
# network.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000",
                   "http://localhost:3001", "http://127.0.0.1:3001"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


def not_ready(needs):
    return {"ready": False, "needs": needs}


def bad_arm(arm):
    # Listed from the arm table rather than hard-coded, so adding an arm stays
    # a one-entry change in artifacts.py.
    known = ", ".join(sorted(ARMS))
    return {"ready": False, "error": f"unknown arm {arm!r}; expected one of {known}"}


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/arms")
def arms():
    """Which arms have results on disk. The UI's arm switcher reads this."""
    found = available_arms()
    if not found:
        return not_ready("python ml/src/baselines.py")
    return {"ready": True, "arms": found, "default": found[0]["arm"]}


@app.get("/api/dataset")
def dataset(arm: str = Query("A")):
    cfg = arm_config(arm)
    if not cfg:
        return bad_arm(arm)

    manifest = read_json(ARTIFACTS / "folds" / cfg["manifest"])
    if not manifest:
        return not_ready("python ml/src/make_folds.py")

    clean = read_json(ARTIFACTS / cfg["clean_dir"] / "clean_summary.json")

    return {
        "ready": True,
        "arm": arm.upper(),
        "label": cfg["label"],
        "dataset_id": manifest.get("dataset_id"),
        "task": manifest.get("task"),
        "positive_class": manifest.get("positive_class"),
        "n_samples": manifest.get("n_samples"),
        "n_features": manifest.get("n_features"),
        "n_folds": manifest.get("n_folds"),
        "seed": manifest.get("seed"),
        "grouped": manifest.get("grouped", False),
        "group_key": manifest.get("group_key"),
        "n_groups": manifest.get("n_groups"),
        "split_source": manifest.get("split_source"),
        "folds": [
            {"k": f["k"], "n_train": len(f["train_ids"]),
             "n_calib": len(f["calib_ids"]), "n_test": len(f["test_ids"])}
            for f in manifest.get("folds", [])
        ],
        "quality": clean,
    }


@app.get("/api/seal")
def seal():
    payload = results("seal.json")
    if not payload:
        return not_ready("python ml/src/seal.py")
    # published is the honest field: a hash nobody can see is not a commitment.
    payload["published"] = bool(payload.get("url"))
    payload["ready"] = True
    return payload


@app.get("/api/protocol")
def protocol():
    path = COMMITMENT / "protocol.yaml"
    if not path.exists():
        return not_ready("commitment/protocol.yaml is missing")
    return {"ready": True, "filename": "commitment/protocol.yaml",
            "text": path.read_text()}


@app.get("/api/results")
def get_results(arm: str = Query("A")):
    cfg = arm_config(arm)
    if not cfg:
        return bad_arm(arm)
    metrics = results(cfg["metrics"])
    if not metrics:
        return not_ready("python ml/src/baselines.py")
    metrics["ready"] = True
    metrics["arm"] = arm.upper()
    metrics["label"] = cfg["label"]
    # Without this, a screen cannot tell whether a high p means a sick patient
    # or a healthy one -- and on arm C it means healthy.
    metrics["orientation"] = class_orientation(arm)
    return metrics


@app.get("/api/panel/{fold}")
def panel(fold: int, arm: str = Query("A")):
    cfg = arm_config(arm)
    if not cfg:
        return bad_arm(arm)
    payload = read_json(ARTIFACTS / "panels" / cfg["panel"].format(k=fold))
    if not payload:
        return not_ready("python ml/src/qubo_select.py")
    payload["ready"] = True
    payload["summary"] = read_json(ARTIFACTS / "panels" / cfg["panel_summary"])
    return payload


@app.get("/api/quantum/{fold}")
def quantum(fold: int, arm: str = Query("A")):
    cfg = arm_config(arm)
    if not cfg:
        return bad_arm(arm)

    summary = read_json(ARTIFACTS / "grams" / cfg["kernel_summary"])
    if not summary:
        return not_ready("python ml/src/quantum_kernel.py")

    per_fold = next((f for f in summary.get("folds", []) if f["fold"] == fold), None)

    # A thumbnail of the kernel, not the whole matrix. Arm C's gram is
    # 4000x4000 -- serving it whole would be a 128 MB response that no browser
    # is going to plot anyway.
    # From the arm table, not an "A or else" branch -- that branch sent every
    # arm that was not A to arm C's gram files.
    heatmap = None
    g = read_npz(ARTIFACTS / "grams" / cfg["gram_dir"].format(k=fold) / "pqk.npz")
    if g is not None:
        K = g["K_tr"]
        n = min(60, K.shape[0])
        step = max(1, K.shape[0] // n)
        heatmap = np.round(K[::step, ::step][:n, :n], 4).tolist()

    return {"ready": True, "arm": arm.upper(), "fold": fold,
            "config": summary, "fold_stats": per_fold, "kernel_preview": heatmap}


@app.get("/api/predictions")
def predictions(arm: str = Query("A"), model: str = Query("rbf_svm")):
    """Per-patient {y, p} for the threshold slider. Test rows only."""
    cfg = arm_config(arm)
    if not cfg:
        return bad_arm(arm)
    d = read_npz(ARTIFACTS / "results" / f"{cfg['preds_prefix']}{model}.npz")
    if d is None:
        return not_ready(f"no predictions for {model} on arm {arm.upper()}")
    return {
        "ready": True, "arm": arm.upper(), "model": model,
        "n": int(len(d["y"])),
        "y": d["y"].astype(int).tolist(),
        "p": np.round(d["p"], 6).tolist(),
        "fold": d["fold"].astype(int).tolist(),
        # p is P(positive_class). On arm C positive_class is NORM, so p is
        # P(healthy) and the clinical number is 1 - p. Shipping the array
        # without this is how the tier inversion reached the screen.
        "orientation": class_orientation(arm),
    }


@app.get("/api/verdict")
def verdict(arm: str = Query("A")):
    """The sealed decision rule's outcome, including any declared deviation."""
    cfg = arm_config(arm)
    if not cfg:
        return bad_arm(arm)
    metrics = results(cfg["metrics"])
    if not metrics or not metrics.get("primary_comparison"):
        return not_ready("python ml/src/significance.py")
    return {
        "ready": True, "arm": arm.upper(),
        "primary_comparison": metrics["primary_comparison"],
        "substitute_comparison": metrics.get("substitute_comparison"),
        "confidence_intervals": metrics.get("confidence_intervals"),
    }


# --- routes whose artifacts do not exist yet ------------------------------
# Written now so the frontend can call them and get an honest empty state
# rather than a 404 it has to special-case.

def arm_slice(payload, arm):
    """Pull one arm's entry out of an artifact that stores a list of arms.

    Returns None when the suite ran but not for this arm, which the routes
    turn into ready:false rather than showing another arm's numbers.
    """
    entries = payload.get("arms")
    if not isinstance(entries, list):
        return payload
    return next((e for e in entries if str(e.get("arm", "")).upper() == arm.upper()), None)


@app.get("/api/robustness")
def robustness(arm: str = Query("A")):
    cfg = arm_config(arm)
    if not cfg:
        return bad_arm(arm)
    payload = results("robustness.json")
    if not payload:
        return not_ready("the robustness suite has not been run")
    entry = arm_slice(payload, arm)
    if entry is None:
        return not_ready(f"the robustness suite has not been run for arm {arm.upper()}")
    return {"ready": True, "arm": arm.upper(),
            "settings": {k: v for k, v in payload.items() if k != "arms"},
            "result": entry}


@app.get("/api/abstention")
def abstention(arm: str = Query("A")):
    """Coverage/accuracy trade-off when the model is allowed to say 'unsure'."""
    cfg = arm_config(arm)
    if not cfg:
        return bad_arm(arm)
    payload = results("abstention.json")
    if not payload:
        return not_ready("python ml/src/abstain.py")
    entry = arm_slice(payload, arm)
    if entry is None:
        return not_ready(f"abstention has not been run for arm {arm.upper()}")
    return {"ready": True, "arm": arm.upper(),
            "settings": {k: v for k, v in payload.items() if k != "arms"},
            "result": entry}


@app.get("/api/early")
def early():
    """The two early-detection analyses. Arm C only, and NOT sealed.

    Both are secondary: neither appears in commitment/protocol.yaml nor in
    commitment_addendum/. The payload says so itself, and the screen must
    repeat it -- a positive result presented at the same weight as a
    pre-registered one is the mistake this project exists to avoid.
    """
    payload = results("early_detection.json")
    if not payload:
        return not_ready("python ml/src/early_detection.py")
    return {"ready": True, **payload}


@app.get("/api/screening/cohort")
def screening_cohort(traces: bool = Query(True)):
    """The frozen screening worklist. Arm C only, and it says so.

    No compute, no model, no network -- every field was written by
    ml/src/export_cohort.py from stored predictions. This is the route the
    demo runs on, so it must never do work that can fail on stage.

    `traces=false` drops the 250-point waveforms, which are ~95% of the
    payload. The worklist and the Reveal do not need them; the patient card
    does.
    """
    payload = cohort("ptbxl_screening.json")
    if not payload:
        return not_ready("python ml/src/export_cohort.py")

    if not traces:
        payload = dict(payload)
        payload["patients"] = [
            {k: v for k, v in row.items() if k != "trace_mv"}
            for row in payload["patients"]
        ]
        payload["trace"] = dict(payload["trace"], omitted=True)

    return {"ready": True, **payload}


@app.get("/api/bandwidth")
def bandwidth(arm: str = Query("A")):
    """The encoding-scale sweep behind the kernel's chosen c."""
    cfg = arm_config(arm)
    if not cfg:
        return bad_arm(arm)
    payload = results("bandwidth.json")
    if not payload:
        return not_ready("python ml/src/bandwidth.py")
    return {"ready": True, "arm": arm.upper(), **payload}


@app.get("/api/scaling")
def scaling(arm: str = Query("A")):
    """Wall-clock cost as the circuit widens. The near-term-hardware argument."""
    cfg = arm_config(arm)
    if not cfg:
        return bad_arm(arm)
    payload = results("scaling.json")
    if not payload:
        return not_ready("python ml/src/scaling.py")
    entry = arm_slice(payload, arm)
    if entry is None:
        return not_ready(f"scaling has not been run for arm {arm.upper()}")
    return {"ready": True, "arm": arm.upper(),
            "settings": {k: v for k, v in payload.items() if k != "arms"},
            "result": entry}


@app.get("/api/vqc")
def vqc(arm: str = Query("A")):
    """The variational classifier arm: circuit shape and per-fold scores."""
    cfg = arm_config(arm)
    if not cfg:
        return bad_arm(arm)
    payload = results("vqc.json")
    if not payload:
        return not_ready("python ml/src/vqc.py")
    entry = arm_slice(payload, arm)
    if entry is None:
        return not_ready(f"the VQC has not been run for arm {arm.upper()}")
    return {"ready": True, "arm": arm.upper(),
            "settings": {k: v for k, v in payload.items() if k != "arms"},
            "result": entry}


@app.get("/api/hardware")
def hardware(arm: str = Query("A")):
    """Whether a real-QPU run was attempted on THIS arm, and what came back.

    Arm-keyed on purpose. Only arm C has run on a device (ibm_fez); serving
    that record on arm A's or arm B's screen would claim a hardware run for
    data that never left the simulator, which is the same class of error as
    the tier inversion -- a true number rendered against the wrong arm.
    """
    cfg = arm_config(arm)
    if not cfg:
        return bad_arm(arm)

    name = cfg.get("hardware")
    if not name:
        # No script exists for this arm. Say that, rather than falling back to
        # another arm's file or implying the run is merely pending.
        return {
            "ready": True, "arm": arm.upper(),
            "attempted": False, "completed": False,
            "reason": "no hardware run has been written for this arm",
            "note": ("Only the ECG arm has been run on a real device. This "
                     "arm's quantum components are simulated exactly, and no "
                     "figure here came from hardware."),
        }

    payload = results(name)
    if not payload:
        return not_ready("venv-hw/bin/python ml/src/hardware_run_ptbxl.py")
    return {"ready": True, "arm": arm.upper(), **payload}


@app.get("/api/hardware/score")
def hardware_score(arm: str = Query("C")):
    """Patients scored from features MEASURED on a QPU. Arm C only.

    A different and stronger claim than /api/hardware, which reports the
    8-recording circuit validation. This one carries a real AUROC -- which is
    exactly why the response ships its own qualifiers: the training kernel is
    simulated, it is one fold, and the interval is wide enough to cover the
    whole classical board. A caller that renders the number without them is
    rendering a claim we do not make.
    """
    cfg = arm_config(arm)
    if not cfg:
        return bad_arm(arm)
    if arm.upper() != "C":
        return {
            "ready": True, "arm": arm.upper(), "completed": False,
            "reason": "only the ECG arm has been scored on a quantum processor",
        }

    payload = results("hardware_score_ptbxl.json")
    if not payload or payload.get("status") != "complete":
        return not_ready("venv-hw/bin/python ml/src/hardware_score_ptbxl.py")

    return {
        "ready": True, "arm": "C", "completed": True, **payload,
        "qualifiers": [
            "The training kernel is simulated. Only the test patients were measured.",
            "One fold, not five.",
            f"{payload['n_patients']} patients of 4,356 in the test set.",
            "The interval is about +/-0.09 -- wide enough to cover the whole "
            "classical scoreboard. It supports 'consistent with our simulator' "
            "and nothing stronger.",
        ],
    }


@app.get("/api/shap/{fold}")
def shap(fold: int, arm: str = Query("A")):
    """Per-marker SHAP for one fold OF THE REQUESTED ARM.

    This route used to ignore `arm` and always read arm A's file, so the
    Predict screen showed gene-expression explanations while labelled as ECG.
    The filename now comes from the arm table, and an arm with no SHAP file
    gets an honest ready:false rather than another arm's markers.
    """
    cfg = arm_config(arm)
    if not cfg:
        return bad_arm(arm)
    payload = read_json(ARTIFACTS / "shap" / cfg["shap"].format(k=fold))
    if not payload:
        return not_ready(f"SHAP has not been run for arm {arm.upper()} "
                         f"(python ml/src/shap_panel.py)")
    return {"ready": True, **payload}


@app.get("/api/calibration")
def calibration(arm: str = Query("A")):
    """Reliability and risk tiers for the requested arm only."""
    cfg = arm_config(arm)
    if not cfg:
        return bad_arm(arm)
    payload = results("calibration.json")
    if not payload:
        return not_ready("python ml/src/calibrate.py")
    entry = arm_slice(payload, arm)
    if entry is None:
        return not_ready(f"calibration has not been run for arm {arm.upper()}")
    # Sealed settings (risk_tiers, tiers_source) stay at the top level because
    # they are global and the Predict screen reads them there. `result` adds
    # the per-arm slice this route previously failed to filter to.
    settings = {k: v for k, v in payload.items() if k != "arms"}
    return {"ready": True, "arm": arm.upper(), **settings, "result": entry,
            "orientation": class_orientation(arm)}


@app.post("/api/ingest/profile")
async def ingest_profile(file: UploadFile = File(...)):
    """Deliverable 1/5: take a user's CSV and report what is actually in it.

    This PROFILES and stores the file. It does not train on it and does not
    touch artifacts/. Training a user's upload would mean fitting inside the
    backend, which rule 4 forbids; instead the response ends with the exact
    pipeline command a member would run, and the file is written where that
    command expects to find it.

    Everything reported here is measured from the upload. Nothing is guessed.
    """
    name = Path(file.filename or "upload.csv").name
    if not name.lower().endswith(".csv"):
        return {"ready": False, "error": "expected a .csv file"}

    raw = await file.read()
    if len(raw) > MAX_UPLOAD_BYTES:
        return {"ready": False,
                "error": f"file is larger than {MAX_UPLOAD_BYTES // 1_000_000} MB"}

    try:
        frame = pd.read_csv(io.BytesIO(raw))
    except Exception as exc:
        return {"ready": False, "error": f"could not parse as CSV: {exc}"}

    if frame.empty:
        return {"ready": False, "error": "the file parsed but has no rows"}

    UPLOADS.mkdir(parents=True, exist_ok=True)
    saved = UPLOADS / name
    saved.write_bytes(raw)

    numeric = frame.select_dtypes(include="number")
    missing = int(frame.isna().sum().sum())

    # A column is a plausible label if it takes exactly two values. We list
    # candidates rather than picking one -- guessing the target of somebody
    # else's dataset is exactly the kind of silent default rule 5 rules out.
    candidates = []
    for col in frame.columns:
        values = frame[col].dropna().unique()
        if len(values) == 2:
            counts = frame[col].value_counts()
            minority = int(counts.min())
            candidates.append({
                "column": col,
                "values": [str(v) for v in sorted(values, key=str)],
                "counts": {str(k): int(v) for k, v in counts.items()},
                "minority_fraction": round(minority / len(frame), 4),
            })

    return {
        "ready": True,
        "filename": name,
        "stored_at": str(saved.relative_to(ROOT)),
        "n_rows": int(len(frame)),
        "n_columns": int(frame.shape[1]),
        "n_numeric_columns": int(numeric.shape[1]),
        "missing_cells": missing,
        "missing_fraction": round(missing / (frame.shape[0] * frame.shape[1]), 6),
        "columns_preview": [str(c) for c in frame.columns[:24]],
        "label_candidates": candidates,
        "usable": bool(candidates) and numeric.shape[1] >= 12,
        "notes": [
            "Profiled only. No model was trained on this file and no artifact was changed.",
            "The panel stage needs at least 12 numeric feature columns.",
            "A binary column is required as the label; pick one from label_candidates.",
        ],
        "next_command": f"python ml/src/make_folds.py  # after pointing DATA at {saved.name}",
    }


@app.get("/api/train")
def train(arm: str = Query("A")):
    """Live Train -- a REDUCED run, streamed. The one exception to rule 4.

    Fewer rows, fewer folds, a hard timeout, and nothing written to artifacts/.
    Every event carries demo: true and the final one reports the cached figure
    beside the live one, so a demo run can never be mistaken for the result.
    """
    return StreamingResponse(
        train_stream(arm),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.get("/api/ingest/train")
def ingest_train(file: str = Query(...), label: str = Query(...)):
    """Deliverable 5: fit a model to the CSV the user uploaded, streamed.

    Same fence as /api/train -- reduced configuration, hard deadline, demo:true
    on every event, nothing written to artifacts/. It differs in one way that
    matters and that the stream states in full: an uploaded file has no sealed
    fold manifest, so this is a single stratified hold-out rather than the
    protocol. The result is a real held-out AUROC on the user's data and is not
    comparable to the sealed arms.

    `file` is the name returned by /api/ingest/profile. Only the bare filename
    is used, so the parameter cannot walk out of data/uploads/.
    """
    path = UPLOADS / Path(file).name

    async def guarded():
        # A stream cannot return {"ready": false}: the response has already
        # begun. A missing file is emitted as an error event instead.
        async for chunk in upload_stream(path, label):
            yield chunk

    return StreamingResponse(
        guarded(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


# ---------------------------------------------------------------------------
# Live single-ECG inference (arm C).
#
# The first routes in this app that answer a question about ONE patient rather
# than reporting a cohort statistic. They still obey rule 4 -- nothing here
# fits anything. The fitted models were produced offline by
# ml/src/export_inference.py, and only the ml/src subprocess ever opens them;
# see backend/app/live.py for why this crosses a process boundary rather than
# importing ml/src (rule 3).
# ---------------------------------------------------------------------------

@app.on_event("startup")
def _prewarm_inference():
    """Load the inference bundle at boot, in a thread, so the first click is fast.

    In a thread because a cold start imports qiskit and unpickles five folds of
    models -- doing that inline would make `uvicorn` look hung for two minutes
    on a machine that is about to be demoed. Failure is fine and silent: every
    live call falls back to the cold path on its own.
    """
    threading.Thread(target=live.prewarm, daemon=True).start()


@app.post("/api/live/reset")
def live_reset():
    """Drop the warm worker; the next prediction starts a fresh one.

    You will demo more than once, and after a run that went strangely the
    honest move is to restart the thing rather than explain it.
    """
    return live.reset()


@app.get("/api/live/status")
def live_status():
    """Is the inference bundle built, and what does it contain?"""
    return live.status()


@app.get("/api/live/records")
def live_records(fold: int = Query(None), limit: int = Query(50),
                 q: str = Query(None)):
    """Held-out recordings a demo can pick, each with the fold that held it out."""
    return live.records(fold=fold, limit=limit, query=q)


@app.get("/api/live/waveform/{ecg_id}")
def live_waveform(ecg_id: int):
    """The 12-lead ECG trace for one held-out recording, for on-screen preview.

    Reads the recording, scores nothing. The clinical app shows this before a
    clinician commits to running the pipeline.
    """
    return live.waveform(ecg_id)


# ---------------------------------------------------------------------------
# The clinical workup app (clinical/, port 3001).
#
# One patient at a time, rather than a cohort statistic. These routes read
# artifacts and delegate scoring to the same ml/src subprocess as /api/live --
# nothing here trains (rule 4) and nothing here imports ml/src (rule 3).
# ---------------------------------------------------------------------------

@app.get("/api/clinical/conditions")
def clinical_conditions():
    """The five condition heads, with their AUROCs, intervals and caveats.

    Four of the five are NOT sealed, and the payload says so in three places,
    because a gauge screenshotted on its own has to carry its own caveat.
    """
    return clinical.conditions()


@app.get("/api/clinical/escalation")
def clinical_escalation():
    """The measured escalation ladder, including the null it volunteers."""
    return clinical.escalation()


# ---------------------------------------------------------------------------
# The cancer and Parkinson's clinical routes (arms A and B).
#
# These REPLAY stored predictions -- artifacts/inference/ holds a fitted bundle
# for arm C only, so A and B cannot score raw new input. Every payload says so.
# ---------------------------------------------------------------------------

@app.get("/api/replay/overview")
def replay_overview(arm: str = Query(...)):
    """What this arm is, in plain words, plus its headline numbers."""
    return replay.overview(arm)


@app.get("/api/replay/subjects")
def replay_subjects(arm: str = Query(...), limit: int = Query(12),
                    model: str = Query(replay.HEADLINE_MODEL)):
    """Held-out subjects a demo can walk, with the fold that held each out."""
    return replay.subjects(arm, limit=limit, model=model)


@app.get("/api/replay/subject")
def replay_subject(arm: str = Query(...), index: int = Query(...),
                   model: str = Query(replay.HEADLINE_MODEL)):
    """One held-out subject: stored probability, tier, decision, comparators."""
    return replay.replay(arm, index, model=model)


@app.get("/api/replay/pipeline")
def replay_pipeline(arm: str = Query(...)):
    """The stages this arm's pipeline ran, with measured numbers per stage."""
    return replay.pipeline(arm)


@app.get("/api/replay/input")
def replay_input(arm: str = Query(...), index: int = Query(...)):
    """The twelve marker values this subject's model actually read."""
    return replay.subject_input(arm, index)


@app.get("/api/replay/panel")
def replay_panel(arm: str = Query(...)):
    """The QUBO panel-selection story for one arm -- link 2 of the pitch."""
    return replay.panel(arm)


@app.get("/api/clinical/vocabulary")
def clinical_vocabulary():
    """Layman explanations, the classical/quantum split, and what the result
    does and does not mean.

    Static copy, served rather than hard-coded into a component, because two
    apps render it and because ml/tests/test_clinical_app.py scans clinical/
    for words this dataset cannot support. Copy checked at one source beats
    copy checked in nine cards.
    """
    return plain.vocabulary()


@app.post("/api/clinical/workup")
def clinical_workup(ecg_id: int = Query(...), explain: bool = Query(True),
                    intake: dict | None = Body(None)):
    """One patient, one recording, the whole workup in one call.

    Returns the live prediction, the five condition probabilities, which rung
    of the escalation ladder resolved this recording, and the intake echoed
    back with a server-side scored:false tag on every field.
    """
    return clinical.workup(ecg_id=ecg_id, intake=intake, explain=explain)


@app.post("/api/clinical/workup/upload")
async def clinical_workup_upload(hea: UploadFile = File(...),
                                 dat: UploadFile = File(...),
                                 explain: bool = Query(True)):
    """The same workup, for a recording this project has never seen.

    Identical shape to /api/clinical/workup so the clinical app has one
    renderer and cannot drift into showing an upload differently from a
    held-out record. Intake is not accepted here: a multipart form and a JSON
    body do not mix cleanly, and the intake is echoed with scored:false either
    way, so nothing is lost but a round trip.
    """
    payload = live.predict_upload(hea.filename, await hea.read(),
                                  dat.filename, await dat.read(),
                                  explain=explain)
    return clinical.finish(payload)


@app.get("/api/clinical/stream")
def clinical_stream(ecg_id: int = Query(...), intake: str = Query(None)):
    """The same workup, streamed, with MEASURED stage timings.

    GET rather than POST, matching /api/train: EventSource cannot POST. The
    milliseconds are measured inside the inference process; nothing here
    animates a bar it cannot time.
    """
    # EventSource can only issue a GET, so the intake travels as a JSON string
    # in the query. It is echoed back with scored:false on every field exactly
    # as the POST path does -- the flag is applied server-side either way, so
    # the transport cannot change what the payload admits to.
    fields = None
    if intake:
        try:
            fields = json.loads(intake)
        except ValueError:
            fields = None
    if not isinstance(fields, dict):
        fields = None

    return StreamingResponse(clinical.stream(ecg_id=ecg_id, intake=fields),
                             media_type="text/event-stream")


@app.post("/api/clinical/batch")
def clinical_batch(ecg_ids: list[int] = Body(...),
                   explain: bool = Query(False)):
    """A short worklist, scored one recording at a time behind the warm worker."""
    return clinical.batch(ecg_ids, explain=explain)


@app.post("/api/live/predict/upload")
async def live_predict_upload(hea: UploadFile = File(...),
                              dat: UploadFile = File(...),
                              explain: bool = Query(True)):
    """Score an ECG recording this project has never seen.

    Takes the WFDB pair a recorder actually produces: the .hea header and the
    .dat signal. The pair is written to data/uploads/live/ and handed to the
    same ml/src/infer_ptbxl.py subprocess that scores a held-out record, so an
    upload and a known record travel the identical path.

    An uploaded recording is in NO fold, so all five models score it and the
    response carries fold_spread. That spread is the honest part: the five
    QUBO panels agree on only 8-12 of their 12 markers, so how much the answer
    moves between folds is information, not noise to average away.

    A recording we will not score comes back as
    {"ready": false, "refused": "<reason>"} with HTTP 200 -- a refusal is an
    answer, not a server error. The reasons are the inference code's own: wrong
    sample rate, wrong sample count, wrong lead count or lead ORDER, or a dead
    lead. None of them is re-implemented here.
    """
    hea_bytes = await hea.read()
    dat_bytes = await dat.read()
    return live.predict_upload(hea.filename, hea_bytes,
                               dat.filename, dat_bytes, explain=explain)


@app.post("/api/live/predict")
def live_predict(ecg_id: int = Query(...), explain: bool = Query(True)):
    """Score one held-out PTB-XL recording, end to end from its waveform.

    Routing is not a choice: the recording is scored by the single fold that
    held it out. The other four folds trained on it, so any other answer would
    be reporting memorisation as prediction.

    The response reports P(abnormal) as the clinical number. The raw model
    output is P(NORM) -- the positive class on this arm is the HEALTHY one.
    """
    return live.predict_by_id(ecg_id, explain=explain)
