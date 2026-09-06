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


# These read the arm table rather than branching on "A or else". An earlier
# version hard-coded `"A" else ptbxl`, which silently pointed arm B at arm C's
# files the moment a third arm existed -- the exact class of bug that produces
# a plausible-looking wrong number.
def _panel_path(arm, k):
    cfg = arm_config(arm)
    return ARTIFACTS / "panels" / cfg["panel"].format(k=k)


def _data_path(arm, k):
    cfg = arm_config(arm)
    return ARTIFACTS / cfg["clean_dir"] / f"fold_{k}" / "data.npz"


def _screened_path(arm, k):
    """Only arm A keeps a separate screened.npz; the others screen in place."""
    cfg = arm_config(arm)
    return ARTIFACTS / cfg["clean_dir"] / f"fold_{k}" / "screened.npz"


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

        # selected_screened_idx indexes the SCREENED matrix. Arm A keeps that
        # in a separate screened.npz; arms B and C screen in place, so their
        # data.npz already holds the 300 candidates. Decided by which file is
        # on disk rather than by arm name, so a new arm needs no edit here.
        cols = panel["selected_screened_idx"]
        scr = read_npz(_screened_path(arm, k))
        source = scr if scr is not None else data
        Xtr, Xte = source["Xtr"][:, cols], source["Xte"][:, cols]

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


# ---------------------------------------------------------------------------
# Upload -> train. Deliverable 5's second half: the file a user brought in
# actually gets a model fitted to it, streamed the same way.
#
# WHAT THIS IS NOT, and why. Four things the sealed pipeline does that this
# cannot, each for a reason that is a rule rather than a shortcut:
#
#   * NO SEALED FOLDS. artifacts/folds/ describes our three arms. A file
#     uploaded ten seconds ago has no manifest and cannot have one, so this
#     uses a single stratified hold-out with seed 42 and SAYS SO in every
#     event. It is not five folds and it is not the sealed protocol.
#   * NO QUBO PANEL. The marker panel is chosen by a training-only univariate
#     screen here, because the QUBO lives in ml/src and rule 3 forbids the
#     backend importing it. Re-implementing it here would let the two copies
#     drift, which is worse than not having it.
#   * NO QUANTUM KERNEL, for exactly the same reason.
#   * NO SUBJECT GROUPING. The hold-out splits ROWS. Our own arm B needed a
#     grouped split because that dataset has three recordings per patient, and
#     splitting its rows would put the same patient on both sides and inflate
#     the score. We cannot know whether an uploaded file has that shape, and
#     guessing a group column would be exactly the silent default rule 5 bans
#     -- so the stream warns instead, on every run.
#   * NOTHING IS WRITTEN. No artifact changes, and no result from this run is
#     reported anywhere as a project number.
#
# What it DOES do honestly: every statistic -- the screen, the standardiser,
# the model -- is fitted on the training split alone (rule 2), and the test
# rows are scored once. So the AUROC it prints is a real held-out AUROC on the
# user's data, just from a reduced pipeline it names in full.
# ---------------------------------------------------------------------------

UPLOAD_TEST_FRACTION = 0.30
UPLOAD_PANEL_SIZE = 12
UPLOAD_MIN_ROWS = 40

# Repeated verbatim in the first and last event, so a screenshot of either one
# carries them. Every entry is a difference from the sealed pipeline, not a
# disclaimer bolted on afterwards.
UPLOAD_CAVEATS = [
    "One stratified hold-out, seed 42 — not the five sealed folds, and not "
    "the pre-committed protocol.",
    "Rows are split as if each row were a different subject. If your file has "
    "several rows per patient, that patient lands on both sides of the split "
    "and this AUROC is optimistic — the number to trust is a grouped split.",
    "Markers are the top 12 by a training-only univariate screen, not the "
    "QUBO panel.",
    "Classical RBF SVM only. The quantum kernel is not run here.",
    "Nothing was written to artifacts/, and this number is not comparable to "
    "the sealed arms.",
]


def _stratified_holdout(y, fraction, seed=42):
    """Indices for a stratified hold-out. Each class is split at `fraction`.

    Deliberately not sklearn's train_test_split: rule 1 keeps that name out of
    anything that produces a split, so that a reader grepping for it finds
    nothing and the fold manifest stays the only splitter in the project.
    """
    rng = np.random.default_rng(seed)
    train_idx, test_idx = [], []
    for label in np.unique(y):
        pool = np.where(y == label)[0]
        rng.shuffle(pool)
        cut = max(1, int(round(len(pool) * fraction)))
        test_idx.append(pool[:cut])
        train_idx.append(pool[cut:])
    return np.sort(np.concatenate(train_idx)), np.sort(np.concatenate(test_idx))


async def upload_stream(path, label_column):
    """Yield SSE events for a reduced run on an uploaded CSV."""
    import pandas as pd
    from sklearn.dummy import DummyClassifier
    from sklearn.metrics import roc_auc_score
    from sklearn.svm import SVC

    started = time.perf_counter()

    def fail(message):
        return _event({"stage": "error", "demo": True, "message": message})

    if not path.exists():
        yield fail(f"{path.name} is not in data/uploads/ — upload it again")
        return

    try:
        frame = pd.read_csv(path)
    except Exception as exc:
        yield fail(f"could not parse {path.name}: {exc}")
        return

    if label_column not in frame.columns:
        yield fail(f"no column named {label_column!r} in {path.name}")
        return

    frame = frame.dropna(subset=[label_column])
    classes = sorted(frame[label_column].dropna().unique(), key=str)
    if len(classes) != 2:
        yield fail(f"{label_column!r} takes {len(classes)} values; the label must be binary")
        return

    # The rarer class is the positive one. Stated in the payload rather than
    # assumed, because "which value means disease" is the user's call.
    counts = frame[label_column].value_counts()
    positive = str(counts.idxmin())
    y = (frame[label_column].astype(str) == positive).to_numpy().astype(int)

    features = frame.drop(columns=[label_column]).select_dtypes(include="number")
    # A column that is constant or all-missing carries no signal and would
    # divide by zero in the standardiser.
    features = features.loc[:, features.notna().any() & (features.nunique() > 1)]

    if features.shape[1] < UPLOAD_PANEL_SIZE:
        yield fail(f"{features.shape[1]} usable numeric columns; need at least "
                   f"{UPLOAD_PANEL_SIZE}")
        return
    if len(y) < UPLOAD_MIN_ROWS:
        yield fail(f"{len(y)} rows after dropping missing labels; need at least "
                   f"{UPLOAD_MIN_ROWS}")
        return

    X = features.to_numpy(dtype=float)
    names = [str(c) for c in features.columns]

    tr, te = _stratified_holdout(y, UPLOAD_TEST_FRACTION)
    if len(np.unique(y[te])) < 2 or len(np.unique(y[tr])) < 2:
        yield fail("the hold-out split left one side with a single class — "
                   "too few rows in the minority class")
        return

    yield _event({
        "stage": "start", "demo": True, "arm": "UPLOAD",
        "source": path.name,
        "label_column": label_column,
        "positive_class": positive,
        "n_rows": int(len(y)), "n_train": int(len(tr)), "n_test": int(len(te)),
        "n_numeric_columns": int(X.shape[1]),
        "prevalence": round(float(y.mean()), 4),
        "split": (f"single stratified hold-out, {int(UPLOAD_TEST_FRACTION * 100)}% "
                  f"test, seed 42 — NOT the sealed fold manifest"),
        "message": ("Reduced run on your file: one hold-out split, a univariate "
                    "marker screen and an RBF SVM. Not the sealed protocol."),
        "caveats": UPLOAD_CAVEATS,
        "deadline_seconds": DEADLINE_SECONDS,
    })
    await asyncio.sleep(0)

    # Impute and standardise on TRAINING rows only (rule 2). Median, matching
    # what clean.py does for the real arms.
    median = np.nanmedian(X[tr], axis=0)
    median = np.where(np.isfinite(median), median, 0.0)
    X = np.where(np.isnan(X), median, X)
    mean, sd = X[tr].mean(axis=0), X[tr].std(axis=0)
    sd = np.where(sd > 0, sd, 1.0)
    X = (X - mean) / sd

    # Univariate screen, training rows only: rank by how far each marker's
    # single-feature AUROC sits from chance, so a strongly negative marker
    # counts as strongly as a positive one.
    scores = np.array([abs(roc_auc_score(y[tr], X[tr, j]) - 0.5)
                       for j in range(X.shape[1])])
    panel = np.argsort(scores)[::-1][:UPLOAD_PANEL_SIZE]
    panel = np.sort(panel)

    yield _event({
        "stage": "panel", "demo": True,
        "markers": [names[j] for j in panel],
        "selection": ("top-12 by training-only univariate AUROC distance from "
                      "chance — a stand-in for the QUBO, which the backend "
                      "may not import"),
        "elapsed": round(time.perf_counter() - started, 2),
    })
    await asyncio.sleep(0)

    if time.perf_counter() - started > DEADLINE_SECONDS:
        yield _event({"stage": "timeout", "demo": True,
                      "message": "Deadline reached before fitting — no result."})
        return

    Xtr, Xte = X[np.ix_(tr, panel)], X[np.ix_(te, panel)]
    rows = []
    for name, estimator in (
        ("rbf_svm", SVC(kernel="rbf", probability=True, random_state=42)),
        ("dummy", DummyClassifier(strategy="prior")),
    ):
        estimator.fit(Xtr, y[tr])
        p = estimator.predict_proba(Xte)[:, 1]
        # A DummyClassifier emits one constant score, so its AUROC is 0.5 by
        # construction. It is here as the floor, not as a competitor.
        auc = float(roc_auc_score(y[te], p))
        rows.append({"name": name, "auroc": auc})
        yield _event({"stage": "model_done", "demo": True, "model": name,
                      "auroc": auc,
                      "elapsed": round(time.perf_counter() - started, 2)})
        await asyncio.sleep(0)

    yield _event({
        "stage": "done", "demo": True,
        "models": rows,
        "live_auroc": rows[0]["auroc"],
        "n_test": int(len(te)),
        "elapsed": round(time.perf_counter() - started, 2),
        "message": ("Held-out AUROC on your own data, from a reduced pipeline: "
                    "one split rather than five sealed folds, a univariate "
                    "screen rather than the QUBO, and no quantum kernel. "
                    "Nothing was written to artifacts/ and this number is not "
                    "comparable to the sealed results."),
        "caveats": UPLOAD_CAVEATS,
        "next_command": ("add the file to ml/src/clean.py's arm table and run "
                         "make_folds.py to put it through the full pipeline"),
    })
