"""
Shared helpers for every pipeline script.

Nothing in here trains a model or makes a decision. It is paths, loading,
saving, and the two or three checks that every script repeats. Import it
from any script in ml/src/ with `from common import ...`.

Rule this file exists to enforce: splits come from ONE file,
artifacts/folds/fold_manifest.json. No script may make its own.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

SEED = 42

# ml/src/common.py -> ml/src -> ml -> repo root
ROOT = Path(__file__).resolve().parents[2]
DATA_RAW = ROOT / "data" / "raw"
ARTIFACTS = ROOT / "artifacts"
FOLDS_DIR = ARTIFACTS / "folds"
CLEAN_DIR = ARTIFACTS / "clean"
PANELS_DIR = ARTIFACTS / "panels"
GRAMS_DIR = ARTIFACTS / "grams"
RESULTS_DIR = ARTIFACTS / "results"
SHAP_DIR = ARTIFACTS / "shap"
COMMITMENT = ROOT / "commitment"

MANIFEST = FOLDS_DIR / "fold_manifest.json"

# Arm B, Parkinson's voice. A SEPARATE manifest, because it needs a grouped
# split: 3 recordings per subject, so splitting at row level would put the
# same voice in train and test. Group key is `id`.
MANIFEST_PARKINSONS = FOLDS_DIR / "fold_manifest_parkinsons.json"
PARKINSONS_DIR = CLEAN_DIR / "parkinsons"

# Arm C, PTB-XL ECG. A SEPARATE manifest again, and the only arm whose folds
# are NOT ours: PTB-XL ships an official 10-fold assignment (`strat_fold`) that
# the dataset authors stratified by patient. We use it unchanged. That is why
# this arm needs no seed -- there is nothing random left to seed. Group key is
# `patient_id`: 21,799 recordings come from 18,869 patients.
MANIFEST_PTBXL = FOLDS_DIR / "fold_manifest_ptbxl.json"
PTBXL_DIR = CLEAN_DIR / "ptbxl"

# Arm D, TCGA breast cancer PAM50 subtype. Gene expression like arm A and on
# the same platform, but posing a question that is actually hard: Luminal A vs
# Luminal B, the boundary that decides whether a patient is offered
# chemotherapy. Arm A exists to show the pipeline reaches 1.000 when the signal
# is there; arm D exists because a task everything solves perfectly cannot rank
# methods. See ml/src/fetch_brca.py for why arm A was not simply re-tasked.
# Grouped by `patient` -- one sample per patient today, and the manifest says
# so rather than relying on it.
MANIFEST_BRCA = FOLDS_DIR / "fold_manifest_brca.json"
BRCA_DIR = CLEAN_DIR / "brca"
BRCA_RAW = DATA_RAW / "brca"

# The task, fixed on Day 1 and sealed in commitment/protocol.yaml.
POSITIVE_CLASS = "BRCA"
TASK = "BRCA_vs_rest"
DATASET_ID = "uci_401"


def die(message: str) -> "None":
    """Stop the script with a message a non-programmer can act on.

    We fail loudly rather than substituting a default, because a silent
    default here would quietly invalidate every number downstream.
    """
    print(f"\nERROR: {message}\n", file=sys.stderr)
    raise SystemExit(1)


def need_file(path: Path, produced_by: str) -> Path:
    if not path.exists():
        die(
            f"missing input: {path.relative_to(ROOT)}\n"
            f"       Produce it first by running: {produced_by}"
        )
    return path


def load_raw() -> "tuple[np.ndarray, np.ndarray, list[str], list[str]]":
    """Read data/raw/ and return (X, y, sample_ids, feature_names).

    y is 1 for the positive class (BRCA) and 0 for everything else.
    Halts if the two CSVs disagree about which patients exist -- we never
    silently align them, because a mis-aligned label column produces a
    model that looks fine and means nothing.
    """
    import pandas as pd

    data_csv = need_file(DATA_RAW / "data.csv", "see docs/DATA.md for the download link")
    labels_csv = need_file(DATA_RAW / "labels.csv", "see docs/DATA.md for the download link")

    X_df = pd.read_csv(data_csv, index_col=0)
    y_df = pd.read_csv(labels_csv, index_col=0)

    if len(X_df) != len(y_df):
        die(f"row-count mismatch: data.csv has {len(X_df)}, labels.csv has {len(y_df)}")
    if X_df.index.has_duplicates or y_df.index.has_duplicates:
        die("duplicate sample IDs found; refusing to guess which row is which")
    if not X_df.index.equals(y_df.index):
        # Same set of IDs but a different order is recoverable; a different
        # set of IDs is not.
        if set(X_df.index) != set(y_df.index):
            die("data.csv and labels.csv describe different sets of samples")
        y_df = y_df.loc[X_df.index]

    label_col = y_df.columns[0]
    classes = y_df[label_col].astype(str)
    y = (classes == POSITIVE_CLASS).astype(int).to_numpy()

    return (
        X_df.to_numpy(dtype=np.float64),
        y,
        [str(i) for i in X_df.index],
        [str(c) for c in X_df.columns],
    )


def load_manifest() -> dict:
    need_file(MANIFEST, "python ml/src/make_folds.py")
    with open(MANIFEST) as fh:
        manifest = json.load(fh)
    if not manifest.get("folds"):
        die("fold_manifest.json contains no folds; regenerate it")
    return manifest


def fold_indices(manifest: dict, sample_ids: "list[str]", k: int):
    """Turn the sample-ID lists in the manifest into row indices for X.

    Every stage does this instead of splitting the data itself.
    """
    position = {sid: i for i, sid in enumerate(sample_ids)}
    fold = manifest["folds"][k]
    out = []
    for key in ("train_ids", "calib_ids", "test_ids"):
        try:
            out.append(np.array([position[s] for s in fold[key]], dtype=int))
        except KeyError as exc:
            die(f"fold {k} references unknown sample {exc}; manifest and data disagree")
    return tuple(out)


# ---------------------------------------------------------------------------
# Scoring. Shared so that the classical and quantum arms are scored by
# EXACTLY the same code -- if the two arms used different metric
# implementations, any difference between them could be the metric rather
# than the model, and the whole comparison would be worthless.
# ---------------------------------------------------------------------------

N_ECE_BINS = 10


def expected_calibration_error(y, p, n_bins=N_ECE_BINS):
    """Average gap between predicted probability and observed rate, in 10 bins.

    A model can rank patients perfectly and still tell a clinician "80%" for a
    group that is really 40% positive. AUROC cannot see that; this can.
    """
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    total = 0.0
    for lo, hi in zip(edges[:-1], edges[1:]):
        in_bin = (p > lo) & (p <= hi) if lo > 0 else (p >= lo) & (p <= hi)
        if in_bin.sum() == 0:
            continue
        total += in_bin.mean() * abs(y[in_bin].mean() - p[in_bin].mean())
    return float(total)


def at_fixed_rate(y, p, fixed="specificity", level=0.95):
    """Sensitivity at >=95% specificity, or specificity at >=95% sensitivity.

    Both are in the sealed secondary metrics. They answer the question a
    clinician actually asks -- "if I refuse to tolerate more than 5% false
    alarms, how many real cases do I still catch?"
    """
    from sklearn.metrics import roc_curve

    fpr, tpr, _ = roc_curve(y, p)
    spec = 1.0 - fpr
    if fixed == "specificity":
        ok = spec >= level
        return float(tpr[ok].max()) if ok.any() else 0.0
    ok = tpr >= level
    return float(spec[ok].max()) if ok.any() else 0.0


def score(y, p, threshold=0.5):
    """The sealed metric set for one pooled prediction column."""
    from sklearn.metrics import (average_precision_score, brier_score_loss,
                                 f1_score, roc_auc_score)

    yhat = (p >= threshold).astype(int)
    tp = int(((yhat == 1) & (y == 1)).sum())
    tn = int(((yhat == 0) & (y == 0)).sum())
    fp = int(((yhat == 1) & (y == 0)).sum())
    fn = int(((yhat == 0) & (y == 1)).sum())
    return {
        "auroc": float(roc_auc_score(y, p)),
        "auprc": float(average_precision_score(y, p)),
        "sensitivity": tp / (tp + fn) if tp + fn else 0.0,
        "specificity": tn / (tn + fp) if tn + fp else 0.0,
        "f1": float(f1_score(y, yhat, zero_division=0)),
        "sensitivity_at_95_specificity": at_fixed_rate(y, p, "specificity"),
        "specificity_at_95_sensitivity": at_fixed_rate(y, p, "sensitivity"),
        "ece": expected_calibration_error(y, p),
        "brier": float(brier_score_loss(y, p)),
    }


def merge_models_into_metrics(rows, manifest, panel_size, results_dir,
                              filename="metrics.json"):
    """Add or replace model rows in metrics.json without disturbing the rest.

    Every arm writes into the same file. Merging rather than overwriting is
    what lets baselines.py and quantum_svm.py run in either order, and it
    protects primary_comparison, which only significance.py may write.
    """
    out_path = results_dir / filename
    existing = {}
    if out_path.exists():
        with open(out_path) as fh:
            existing = json.load(fh)
    incoming = {r["name"] for r in rows}
    kept = [r for r in existing.get("models", []) if r["name"] not in incoming]

    write_json(out_path, {
        "task": manifest["task"],
        "n_folds": manifest["n_folds"],
        "panel_size": panel_size,
        "seed": SEED,
        "pooled_predictions": "one per patient, every patient tested exactly once",
        "models": kept + rows,
        "primary_comparison": existing.get("primary_comparison", {
            "quantum": "quantum_svm_trained",
            "classical": "rbf_svm",
            "delta_auroc": None, "delta_lo": None, "delta_hi": None,
            "verdict": None,     # significance.py writes this, nothing else may
        }),
    })
    return out_path


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as fh:
        json.dump(payload, fh, indent=2)
        fh.write("\n")


def rel(path: Path) -> str:
    """Path relative to the repo root, for printing."""
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


# --- class orientation ------------------------------------------------------
#
# Which positive classes mean "this patient is HEALTHY".
#
# A stored probability is always P(positive_class), and which class is positive
# is a property of the task, not of the model:
#
#     arm A   positive = BRCA          p is P(disease)
#     arm B   positive = parkinsons    p is P(disease)
#     arm C   positive = NORM          p is P(HEALTHY)
#
# Any analysis that reports sensitivity, PPV, or a screening yield must orient
# to the DISEASE class first, or it answers the wrong question. The prevalence
# sweep in robustness.py did exactly that: on arm C it was reporting how well we
# find healthy people at a prevalence of health.
#
# Nothing in artifacts/ records this -- it is a fact about the world, not about
# the data -- so it is declared here for ml/ and in backend/app/artifacts.py for
# the API. The two copies are DELIBERATE (CLAUDE.md rule 3 forbids the backend
# importing ml/src) and are pinned together by
# ml/tests/test_tier_orientation.py::test_ml_and_backend_agree_on_orientation.
# Adding an arm means adding its positive class to exactly one of these sets.
HEALTHY_POSITIVE_CLASSES = {"NORM"}
DISEASE_POSITIVE_CLASSES = {"BRCA", "parkinsons", "LumB"}


def positive_class_is_healthy(manifest_path) -> bool:
    """True when this arm's positive class is the healthy one.

    Fails loudly on an undeclared class rather than assuming a direction --
    guessing here puts a backwards number in front of a clinician.
    """
    with open(manifest_path) as fh:
        positive = json.load(fh).get("positive_class")
    if positive in HEALTHY_POSITIVE_CLASSES:
        return True
    if positive in DISEASE_POSITIVE_CLASSES:
        return False
    raise SystemExit(
        f"positive_class {positive!r} is not declared healthy or diseased.\n"
        f"       Add it to HEALTHY_POSITIVE_CLASSES or DISEASE_POSITIVE_CLASSES "
        f"in ml/src/common.py AND backend/app/artifacts.py -- do not let it "
        f"inherit a direction.")
