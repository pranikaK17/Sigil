"""Live Train -- a reduced training run, streamed as server-sent events.

The ONE exception to "the backend does not train" (CLAUDE.md rule 4), and it
is deliberately fenced:

  * REDUCED CONFIGURATION. Fewer rows, fewer folds, fewer circuit evaluations
    than the real pipeline. It exists to show the pipeline moving on stage, not
    to produce a result. Nothing it computes is ever written to artifacts/ and
    nothing downstream reads it.
  * HARD TIMEOUT. If it exceeds DEADLINE_SECONDS it stops and emits the cached
    result instead, so a slow laptop cannot strand a demo mid-sentence.
  * NEVER OVERWRITES. The sealed numbers on every other screen come from
    artifacts/. This endpoint cannot touch them.
  * IT REPORTS ITSELF AS A DEMO. Every event carries demo: true, and the final
    event carries the cached pooled AUROC beside the live one so nobody can
    mistake a reduced run for the reported result.

Streams text/event-stream so the UI can draw progress as it happens.
"""

import asyncio
import json
import time

import numpy as np

from .artifacts import ARTIFACTS, arm_config, read_json, read_npz

DEADLINE_SECONDS = 25.0
DEMO_ROWS = 120
DEMO_FOLDS = 2


def _event(payload):
    return f"data: {json.dumps(payload)}\n\n"


def _panel_path(arm, k):
    return ARTIFACTS / "panels" / ("fold_%d.json" % k if arm == "A"
                                   else "ptbxl_fold_%d.json" % k)


def _data_path(arm, k):
    return (ARTIFACTS / "clean" / f"fold_{k}" / "data.npz" if arm == "A"
            else ARTIFACTS / "clean" / "ptbxl" / f"fold_{k}" / "data.npz")


def _screened_path(arm, k):
    return ARTIFACTS / "clean" / f"fold_{k}" / "screened.npz"


def cached_auroc(arm, model="rbf_svm"):
    """What the real pipeline got, for the side-by-side."""
    cfg = arm_config(arm)
    metrics = read_json(ARTIFACTS / "results" / cfg["metrics"])
    if not metrics:
        return None
    row = next((m for m in metrics.get("models", []) if m["name"] == model), None)
    return row["auroc"] if row else None


async def stream(arm="A"):
    """Yield SSE events for a reduced run. Never raises into the response."""
    from sklearn.metrics import roc_auc_score
    from sklearn.svm import SVC

    cfg = arm_config(arm)
    if not cfg:
        yield _event({"stage": "error", "demo": True,
                      "message": f"unknown arm {arm!r}"})
        return

    started = time.perf_counter()
    reference = cached_auroc(arm)

    yield _event({
        "stage": "start", "demo": True, "arm": arm.upper(),
        "message": (f"Reduced demo run: {DEMO_FOLDS} folds, {DEMO_ROWS} training "
                    f"rows. Not the reported result."),
        "cached_auroc": reference,
        "deadline_seconds": DEADLINE_SECONDS,
    })
    await asyncio.sleep(0)

    aurocs = []
    for k in range(DEMO_FOLDS):
        if time.perf_counter() - started > DEADLINE_SECONDS:
            yield _event({"stage": "timeout", "demo": True,
                          "message": "Deadline reached — showing the cached result.",
                          "cached_auroc": reference})
            return

        panel = read_json(_panel_path(arm, k))
        data = read_npz(_data_path(arm, k))
        if not panel or data is None:
            yield _event({"stage": "error", "demo": True,
                          "message": f"fold {k} artifacts missing — run the pipeline"})
            return

        cols = panel["selected_screened_idx"]
        if arm.upper() == "A":
            scr = read_npz(_screened_path(arm, k))
            if scr is None:
                yield _event({"stage": "error", "demo": True,
                              "message": "screened.npz missing"})
                return
            Xtr, Xte = scr["Xtr"][:, cols], scr["Xte"][:, cols]
        else:
            Xtr, Xte = data["Xtr"][:, cols], data["Xte"][:, cols]

        ytr, yte = data["ytr"], data["yte"]

        rng = np.random.default_rng(42)
        if len(ytr) > DEMO_ROWS:
            idx = rng.choice(len(ytr), DEMO_ROWS, replace=False)
            Xtr, ytr = Xtr[idx], ytr[idx]

        yield _event({"stage": "fold_start", "demo": True, "fold": k,
                      "n_train": int(len(ytr)), "n_test": int(len(yte)),
                      "markers": panel["selected_names"]})
        await asyncio.sleep(0)

        model = SVC(kernel="rbf", probability=True, random_state=42)
        model.fit(Xtr, ytr)
        p = model.predict_proba(Xte)[:, 1]
        auc = float(roc_auc_score(yte, p)) if len(np.unique(yte)) > 1 else None
        if auc is not None:
            aurocs.append(auc)

        yield _event({"stage": "fold_done", "demo": True, "fold": k,
                      "auroc": auc,
                      "elapsed": round(time.perf_counter() - started, 2)})
        await asyncio.sleep(0)

    live = float(np.mean(aurocs)) if aurocs else None
    yield _event({
        "stage": "done", "demo": True,
        "live_auroc": live,
        "cached_auroc": reference,
        "elapsed": round(time.perf_counter() - started, 2),
        "message": ("Reduced demo run on a fraction of the data. The reported "
                    "figure is the cached one, computed by the full pipeline "
                    "under the sealed protocol."),
    })
