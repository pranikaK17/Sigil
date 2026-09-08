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
        "hardware": "hardware.json",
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
        "hardware": None,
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
        "hardware": "hardware_ptbxl.json",
    },
}

# Arm D (TCGA breast cancer, PAM50 Luminal A vs B) is built, scored and sitting
# in artifacts/, but it is NOT served. It is parked as future work, on purpose.
#
# Its label is produced by the PAM50 expression classifier, so predicting it
# from expression is partly circular -- the "ground truth" is an algorithm
# reading the same numbers the model reads. That is a defensible arm only if it
# is framed as panel compression and carries that caveat on every surface, and
# it does not yet: it has no addendum entry, no data card, and no PITCH.md
# registry row. Serving an arm the switcher can reach, whose numbers no claims
# test is checking, is the exact failure this repo has already hit twice.
#
# To re-enable: finish docs/brca_label_audit.md's open decision, add arm D to
# commitment_addendum/, write docs/data_card_brca.md, add its registry and
# CLAIMS rows, then restore the block below.
#
# ARM_D_PARKED = {
#     "label": "Breast cancer subtype (TCGA)",
#     "metrics": "metrics_brca.json",
#     "manifest": "fold_manifest_brca.json",
#     "clean_dir": "clean/brca",
#     "panel": "brca_fold_{k}.json",
#     "shap": "brca_fold_{k}.json",
#     "panel_summary": "brca_panel_summary.json",
#     "kernel_summary": "brca_kernel_summary.json",
#     "gram_dir": "brca_fold_{k}",
#     "preds_prefix": "brca_preds_",
# }

DEFAULT_ARM = "A"

# Which positive classes mean "this patient is HEALTHY".
#
# This is the fix for a real bug. Arm C's task is norm_vs_rest, so its positive
# class is NORM -- the healthy one. Every stored probability on arm C is
# P(normal), and the sealed risk tiers (low < 0.20, high > 0.60) are applied to
# it. So arm C's "high" tier is the HIGH-CONFIDENCE-HEALTHY tier: measured at
# observed_positive_rate 0.7374, i.e. 74% healthy people. The Predict screen was
# printing that under the label "Risk tier: High", which is exactly backwards.
# It survived because it is correct on arm A, where positive = BRCA = disease.
#
# No artifact records whether a class name means healthy or diseased -- it is a
# fact about the world, not about the data -- so it is declared here, once, and
# pinned by ml/tests/test_tier_orientation.py. Adding an arm means adding its
# positive class to exactly one of these two sets.
HEALTHY_POSITIVE_CLASSES = {"NORM"}
DISEASE_POSITIVE_CLASSES = {"BRCA", "parkinsons", "LumB"}


def arm_config(arm):
    return ARMS.get((arm or DEFAULT_ARM).upper())


def class_orientation(arm):
    """What the stored probability p actually means for this arm.

    Returns None if the arm or its manifest is missing, so the route can say
    ready:false rather than guess an orientation (rule 5). Guessing here would
    put a backwards number in front of a clinician.
    """
    cfg = arm_config(arm)
    if not cfg:
        return None
    manifest = read_json(ARTIFACTS / "folds" / cfg["manifest"])
    if not manifest:
        return None

    positive = manifest.get("positive_class")
    if positive in HEALTHY_POSITIVE_CLASSES:
        healthy = True
    elif positive in DISEASE_POSITIVE_CLASSES:
        healthy = False
    else:
        # An unknown class name. Refuse rather than assume: an arm added
        # without declaring its orientation must not silently inherit one.
        return {
            "positive_class": positive,
            "positive_class_is_healthy": None,
            "probability_means": None,
            "orientation_declared": False,
            "note": (f"positive_class {positive!r} is not declared in "
                     "HEALTHY_POSITIVE_CLASSES or DISEASE_POSITIVE_CLASSES; "
                     "clinical orientation is unknown and must not be inferred"),
        }

    return {
        "positive_class": positive,
        "positive_class_is_healthy": healthy,
        # The one sentence a screen needs in order to label p correctly.
        "probability_means": ("P(healthy) -- the clinical number is 1 - p"
                              if healthy else "P(disease)"),
        "orientation_declared": True,
        "task": manifest.get("task"),
    }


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


def cohort(name):
    """A frozen demo cohort. Lives in artifacts/cohort/, not artifacts/results/.

    Kept separate because it is not a measurement: it is a slice of measured
    predictions, re-weighted to a screening prevalence and packaged so the
    demo can run with the network unplugged. Everything in it was produced by
    ml/src/export_cohort.py from artifacts that already existed.
    """
    return read_json(ARTIFACTS / "cohort" / name)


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
