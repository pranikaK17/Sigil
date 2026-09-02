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
