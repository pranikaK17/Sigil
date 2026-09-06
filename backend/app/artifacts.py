"""Artifact access. The backend's ONLY source of numbers.

Rules this module exists to enforce (CLAUDE.md 3, 4 and 5):

  * nothing here imports from ml/src -- the layers talk through files;
  * nothing here trains, fits or computes a metric;
  * a missing artifact returns None, and the route turns that into
    {"ready": false}. It never returns a plausible-looking placeholder.

A number that appears in the app can always be traced to a file on disk.
"""

import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
ARTIFACTS = ROOT / "artifacts"
COMMITMENT = ROOT / "commitment"

# Each arm keeps its own artifact names. The API takes ?arm=A or ?arm=C and
# everything else follows from this table, so adding an arm is one entry.
ARMS = {
    "A": {
        "label": "Gene expression (TCGA)",
        "metrics": "metrics.json",
        "manifest": "fold_manifest.json",
        "clean_dir": "clean",
        "panel": "fold_{k}.json",
        "shap": "fold_{k}.json",
        "panel_summary": "panel_summary.json",
        "kernel_summary": "kernel_summary.json",
        "gram_dir": "fold_{k}",
        "preds_prefix": "preds_",
    },
    "B": {
        "label": "Parkinson's voice",
        "metrics": "metrics_parkinsons.json",
        "manifest": "fold_manifest_parkinsons.json",
        "clean_dir": "clean/parkinsons",
        "panel": "parkinsons_fold_{k}.json",
        "shap": "parkinsons_fold_{k}.json",
        "panel_summary": "parkinsons_panel_summary.json",
        "kernel_summary": "parkinsons_kernel_summary.json",
        "gram_dir": "parkinsons_fold_{k}",
        "preds_prefix": "parkinsons_preds_",
    },
    "C": {
        "label": "PTB-XL ECG",
        "metrics": "metrics_ptbxl.json",
        "manifest": "fold_manifest_ptbxl.json",
        "clean_dir": "clean/ptbxl",
        "panel": "ptbxl_fold_{k}.json",
        "shap": "ptbxl_fold_{k}.json",
        "panel_summary": "ptbxl_panel_summary.json",
        "kernel_summary": "ptbxl_kernel_summary.json",
        "gram_dir": "ptbxl_fold_{k}",
        "preds_prefix": "ptbxl_preds_",
    },
}

DEFAULT_ARM = "A"


def arm_config(arm):
    return ARMS.get((arm or DEFAULT_ARM).upper())


def json_safe(value):
    """Replace non-finite floats with None so the payload can be serialised.

    abstain.py writes -inf as the threshold for "answer everything". JSON has
    no way to spell that, and null reads as "no number here", which is true.
    Substituting a finite stand-in would be inventing one (rule 5).
    """
    if isinstance(value, dict):
        return {k: json_safe(v) for k, v in value.items()}
    if isinstance(value, list):
        return [json_safe(v) for v in value]
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


def read_json(path):
    """Parse a JSON artifact, or None if it is not there yet."""
    path = Path(path)
    if not path.exists():
        return None
    try:
        with open(path) as fh:
            return json_safe(json.load(fh))
    except json.JSONDecodeError:
        return None


def read_npz(path):
    path = Path(path)
    if not path.exists():
        return None
    return np.load(path, allow_pickle=True)


def results(name):
    return read_json(ARTIFACTS / "results" / name)


def available_arms():
    """Arms whose metrics file actually exists. Drives the UI's arm switcher."""
    out = []
    for key, cfg in ARMS.items():
        metrics = results(cfg["metrics"])
        if metrics:
            out.append({
                "arm": key,
                "label": cfg["label"],
                "task": metrics.get("task"),
                "n_folds": metrics.get("n_folds"),
                "n_models": len(metrics.get("models", [])),
            })
    return out
