"""
The test that protects the project.

Leakage -- test patients influencing anything that is later used to score
them -- inflates every number and is the first thing a sharp judge probes.
These tests check the two mechanisms we rely on to prevent it:

  1. there is exactly ONE split file, and its splits are disjoint
  2. no pipeline script makes a split of its own

Run:  python -m pytest ml/tests -q
Tests that need artifacts skip cleanly if those artifacts do not exist yet,
so this suite is runnable from Day 1.
"""

import json
import re
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "ml" / "src"
MANIFEST = ROOT / "artifacts" / "folds" / "fold_manifest.json"
CLEAN = ROOT / "artifacts" / "clean"

# make_folds.py is the one script allowed to split. Everything else must not.
SPLITTERS = ["train_test_split", "StratifiedKFold", "KFold(", "ShuffleSplit"]
ALLOWED_TO_SPLIT = {"make_folds.py"}

# Opt-in marker for cross-validation confined to a fold's training rows.
# Grep for it to audit every use: grep -rn "inner-cv: training rows only" ml/src
INNER_CV_MARKER = "# inner-cv: training rows only"


def load_manifest():
    if not MANIFEST.exists():
        pytest.skip("fold_manifest.json not generated yet -- run ml/src/make_folds.py")
    with open(MANIFEST) as fh:
        return json.load(fh)


def test_only_make_folds_creates_splits():
    """No pipeline script may generate its own train/test split.

    One narrow exception, and it must be spelled out on the line itself with
    the marker `# inner-cv: training rows only`. Cross-validating *inside* a
    fold's training rows -- to score a single feature, say -- is legitimate and
    does not touch calibration or test. Splitting the dataset is not.

    The marker is deliberately awkward to type. It cannot happen by accident,
    it shows up in a diff, and a reviewer can grep for every instance in the
    repository in one command.
    """
    offenders = []
    for path in sorted(SRC.glob("*.py")):
        if path.name in ALLOWED_TO_SPLIT:
            continue
        text = path.read_text()
        # ignore comments and docstrings crudely: only flag executable-looking lines
        for lineno, line in enumerate(text.splitlines(), 1):
            stripped = line.strip()
            if stripped.startswith("#") or INNER_CV_MARKER in stripped:
                continue
            for token in SPLITTERS:
                if token in stripped:
                    offenders.append(f"{path.name}:{lineno} uses {token}")
    assert not offenders, (
        "these scripts make their own split; they must read fold_manifest.json instead.\n"
        f"If the line really is cross-validation inside training rows, mark it "
        f"`{INNER_CV_MARKER}` and say why in a comment:\n"
        + "\n".join(offenders)
    )


def test_manifest_splits_are_disjoint():
    """Inside a fold, no patient may appear in two of the three splits."""
    manifest = load_manifest()
    for fold in manifest["folds"]:
        train = set(fold["train_ids"])
        calib = set(fold["calib_ids"])
        test = set(fold["test_ids"])
        k = fold["k"]
        assert not train & calib, f"fold {k}: patients in both train and calibration"
        assert not train & test, f"fold {k}: patients in both train and test"
        assert not calib & test, f"fold {k}: patients in both calibration and test"


def test_manifest_covers_every_patient_once_per_fold():
    manifest = load_manifest()
    n = manifest["n_samples"]
    for fold in manifest["folds"]:
        total = len(fold["train_ids"]) + len(fold["calib_ids"]) + len(fold["test_ids"])
        assert total == n, f"fold {fold['k']}: {total} patient slots, expected {n}"


def test_test_folds_partition_the_dataset():
    """Across the five folds every patient is tested exactly once."""
    manifest = load_manifest()
    seen = [sid for fold in manifest["folds"] for sid in fold["test_ids"]]
    assert len(seen) == len(set(seen)), "a patient appears in two different test folds"
    assert len(seen) == manifest["n_samples"], "some patient is never tested"


def test_manifest_is_reproducible_metadata():
    manifest = load_manifest()
    assert manifest["seed"] == 42
    assert manifest["n_folds"] == len(manifest["folds"])
    assert manifest["task"] == "BRCA_vs_rest"


def test_cleaning_standardised_on_training_statistics():
    """Cleaned training rows must be centred; calibration/test must not be forced to.

    If someone standardised on the whole dataset, the test block would also
    come out with mean ~0 and sd ~1. A small but nonzero drift there is the
    signature of statistics fitted on train alone.
    """
    manifest = load_manifest()
    checked = 0
    for k in range(manifest["n_folds"]):
        path = CLEAN / f"fold_{k}" / "data.npz"
        if not path.exists():
            continue
        d = np.load(path, allow_pickle=True)
        assert np.abs(d["Xtr"].mean(axis=0)).max() < 1e-8, f"fold {k}: train not centred"
        assert np.abs(d["Xtr"].std(axis=0) - 1).max() < 1e-6, f"fold {k}: train not scaled"
        assert not np.isnan(d["Xtr"]).any(), f"fold {k}: blanks left in training data"
        checked += 1
    if checked == 0:
        pytest.skip("cleaned artifacts not produced yet -- run ml/src/clean.py")


def test_screened_candidate_sets_differ_between_folds():
    """Identical candidate sets across folds would mean screening saw everything."""
    manifest = load_manifest()
    sets = []
    for k in range(manifest["n_folds"]):
        path = CLEAN / f"fold_{k}" / "screened.npz"
        if path.exists():
            # compare by name: idx is fold-local and not comparable across folds
            names = np.load(path, allow_pickle=True)["feature_names"]
            sets.append(set(str(n) for n in names))
    if len(sets) < 2:
        pytest.skip("screened artifacts not produced yet -- run ml/src/screen.py")
    assert any(a != b for i, a in enumerate(sets) for b in sets[i + 1:]), (
        "every fold selected exactly the same 300 candidates -- screening is not "
        "being done per fold, which means it saw data it should not have"
    )


def test_trained_kernel_starts_at_the_fixed_kernel():
    """theta = 0 must reproduce the fixed kernel EXACTLY.

    The trainable circuit stacks RZ/RY rotations on the fixed circuit. If those
    rotations are identity at theta = 0, the trained kernel starts where the
    fixed one ends, and "did training help?" is a fair question with a
    meaningful baseline.

    This broke once already: adding a CZ chain per trainable layer cancelled
    the base chain, because CZ is its own inverse. theta = 0 then produced an
    UNENTANGLED circuit and the alignment-before number was measuring a
    different model than the fixed arm. Nothing in the output looked wrong.
    """
    import numpy as np
    from quantum_kernel import (BANDWIDTH, build_circuit, project,
                                readout_operators)
    from trainable_kernel import (N_LAYERS, N_QUBITS, build_trainable_circuit,
                                  project as trainable_project)

    ops = readout_operators()
    X = np.random.default_rng(0).normal(size=(6, N_QUBITS))

    qc_fixed, theta_fixed = build_circuit()
    fixed = project(qc_fixed, theta_fixed, ops, X, BANDWIDTH)

    qc, x, t = build_trainable_circuit()
    zeros = np.zeros(N_LAYERS * N_QUBITS * 2)
    started = trainable_project(qc, x, t, ops, X, zeros, BANDWIDTH)

    assert np.abs(fixed - started).max() < 1e-12, (
        "the trainable circuit at theta=0 does not reproduce the fixed circuit; "
        "the trained arm's baseline is not the fixed arm")

    # theta must change THE KERNEL, not merely the projection.
    #
    # This assertion used to check the projection, and it passed while the
    # kernel was completely frozen. Single-qubit rotations after the final
    # entangler rotate each qubit's Bloch vector, so P -> P R with R
    # orthogonal. Orthogonal maps preserve Euclidean distances, and the RBF
    # kernel sees nothing but distances -- so every projection moved and the
    # kernel did not move at all. The parameters were dead and the test said
    # they were fine. Assert on the quantity that actually feeds the model.
    from quantum_kernel import VARIANCE_FLOOR, rbf_from_projections

    def kernel_of(projections):
        active = projections.var(axis=0) > VARIANCE_FLOOR
        P = projections[:, active]
        d2 = ((P[:, None, :] - P[None, :, :]) ** 2).sum(-1)
        med = float(np.median(d2[np.triu_indices_from(d2, k=1)]))
        gamma = 1.0 / med if med > 0 else 1.0
        return rbf_from_projections(P, P, gamma)

    moved = trainable_project(qc, x, t, ops, X, np.full(zeros.shape, 0.4), BANDWIDTH)
    kernel_shift = np.abs(kernel_of(moved) - kernel_of(started)).max()
    assert kernel_shift > 1e-3, (
        f"theta does not change the kernel (max shift {kernel_shift:.2e}); the "
        f"parameters are dead and training cannot do anything")
