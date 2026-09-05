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

import numpy as np
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from .artifacts import (ARTIFACTS, COMMITMENT, arm_config, available_arms,
                        read_json, read_npz, results)
from .train import stream as train_stream

app = FastAPI(title="Egreen Quanta API", version="1.0")

# The frontend runs on 3000 in development. Kept explicit rather than "*" so
# the demo machine is not serving this to anything on the network.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["GET"],
    allow_headers=["*"],
)


def not_ready(needs):
    return {"ready": False, "needs": needs}


def bad_arm(arm):
    return {"ready": False, "error": f"unknown arm {arm!r}; expected A or C"}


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
    heatmap = None
    gram_dir = "fold_{k}" if arm.upper() == "A" else "ptbxl_fold_{k}"
    g = read_npz(ARTIFACTS / "grams" / gram_dir.format(k=fold) / "pqk.npz")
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

@app.get("/api/robustness")
def robustness(arm: str = Query("A")):
    payload = results("robustness.json")
    if not payload:
        return not_ready("the robustness suite has not been run")
    return {"ready": True, **payload}


@app.get("/api/shap/{fold}")
def shap(fold: int, arm: str = Query("A")):
    payload = read_json(ARTIFACTS / "shap" / f"fold_{fold}.json")
    if not payload:
        return not_ready("SHAP was cut from this build; see docs/verdict.md")
    return {"ready": True, **payload}


@app.get("/api/calibration")
def calibration(arm: str = Query("A")):
    payload = results("calibration.json")
    if not payload:
        return not_ready("calibration was cut from this build")
    return {"ready": True, **payload}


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
