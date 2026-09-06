"""
Egreen Quanta API. Reads artifacts, serves JSON, trains nothing.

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
from pathlib import Path

import numpy as np
import pandas as pd
from fastapi import FastAPI, File, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from .artifacts import (ARMS, ARTIFACTS, COMMITMENT, ROOT, arm_config,
                        available_arms, read_json, read_npz, results)
from .train import stream as train_stream
from .train import upload_stream

UPLOADS = ROOT / "data" / "uploads"
MAX_UPLOAD_BYTES = 200_000_000

app = FastAPI(title="Egreen Quanta API", version="1.0")

# The frontend runs on 3000 in development. Kept explicit rather than "*" so
# the demo machine is not serving this to anything on the network.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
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
def hardware():
    """Whether a real-QPU run was attempted, and what came back."""
    payload = results("hardware.json")
    if not payload:
        return not_ready("python ml/src/hardware_run.py")
    return {"ready": True, **payload}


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
    return {"ready": True, "arm": arm.upper(), **settings, "result": entry}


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
