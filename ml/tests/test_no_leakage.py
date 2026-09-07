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

# AUDIT scripts are the second exception, and for the opposite reason to the
# inner-CV marker below. They are measurement instruments, not pipeline
# stages: they answer "what does this DATASET support?", which has to be
# independent of the splits we chose, and they write nothing any model reads.
# audit_arm_a.py measures every task uci_401 can pose; audit_brca_labels.py
# measures every candidate label in TCGA BRCA. Both would be WRONG to use the
# fold manifest, because a finding about the data must not inherit our folds.
#
# The rule that keeps this honest: an audit script may never write into
# artifacts/clean, artifacts/panels or artifacts/grams -- asserted below.
AUDIT_SCRIPTS = {"audit_arm_a.py", "audit_brca_labels.py"}
ALLOWED_TO_SPLIT = {"make_folds.py"} | AUDIT_SCRIPTS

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


def test_audit_scripts_feed_nothing_into_the_pipeline():
    """The audit exemption above is only safe while audits stay read-only.

    An audit script may make its own splits because it is measuring the
    dataset, not training anything. The moment one writes a cleaned matrix, a
    panel or a gram, that reasoning collapses and its self-made split would
    reach a model. So the exemption is paired with this check.
    """
    forbidden = ("artifacts/clean", "artifacts/panels", "artifacts/grams",
                 "CLEAN_DIR", "PANELS_DIR", "GRAMS_DIR", "BRCA_DIR",
                 "PARKINSONS_DIR", "PTBXL_DIR")
    offenders = []
    for name in sorted(AUDIT_SCRIPTS):
        path = SRC / name
        if not path.exists():
            continue
        for lineno, line in enumerate(path.read_text().splitlines(), 1):
            stripped = line.strip()
            if stripped.startswith("#") or not stripped:
                continue
            for token in forbidden:
                if token in stripped:
                    offenders.append(f"{name}:{lineno} touches {token}")
    assert not offenders, (
        "an audit script is writing into the pipeline's directories. Audits "
        "are exempt from the splitter rule ONLY because they are read-only "
        "measurements; if one feeds the pipeline, its self-made split reaches "
        "a model.\n  " + "\n  ".join(offenders))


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


# ---------------------------------------------------------------------------
# Grouped arms: the assertion docs/DATASETS.md:66 commissioned and never got.
#
# Everything above this line reads arm A's manifest, which has no group key at
# all -- its rows are independent samples. The two arms where leakage is
# actually POSSIBLE are B and C, because both repeat the same subject across
# rows:
#
#   arm B   756 voice recordings from 252 people, 3 phonations each
#   arm C   21,799 ECG recordings from 18,869 patients
#
# If one person's three recordings are split across train and test, the model
# can memorise that person rather than learn the disease, and every metric on
# the arm is inflated. Row-level disjointness (tested above) does NOT catch
# this: three distinct rows can be three recordings of one patient.
#
# docs/EVALUATION.md:9 cites this file as the leakage guarantee for the whole
# project. Until now that citation was only true for arm A.
# ---------------------------------------------------------------------------

FOLDS_DIR = ROOT / "artifacts" / "folds"

# manifest filename -> (groups.csv path, how a manifest id maps to a row)
#
# The two arms label rows differently and the mapping must match the pipeline
# exactly, or the test would silently compare the wrong rows and pass:
#   arm B  ml/src/clean_parkinsons.py:51  ids are "row_0" .. "row_755"
#   arm C  ml/src/clean_ptbxl.py:66       ids are ecg_ids, positioned via
#                                         features.csv's own index order
GROUPED_ARMS = {
    "fold_manifest_parkinsons.json": ("clean/parkinsons/groups.csv", "row_n"),
    "fold_manifest_ptbxl.json": ("clean/ptbxl/groups.csv", "ecg_id"),
}


def _row_positions(manifest_name, ids, n_rows):
    """Manifest id -> row position, using each arm's own convention."""
    if GROUPED_ARMS[manifest_name][1] == "row_n":
        return {f"row_{i}": i for i in range(n_rows)}
    return {sid: i for i, sid in enumerate(ids)}


@pytest.mark.parametrize("manifest_name", sorted(GROUPED_ARMS))
def test_no_subject_spans_two_splits_of_a_fold(manifest_name):
    """No subject may appear in two splits of the same fold.

    This is the check that makes arm B's and arm C's numbers meaningful. A
    failure here invalidates every metric on the arm and must stop the round --
    do not loosen it, and do not skip an arm to make the suite green.
    """
    import pandas as pd

    manifest_path = FOLDS_DIR / manifest_name
    if not manifest_path.exists():
        pytest.skip(f"{manifest_name} not generated yet -- run ml/src/make_folds.py")
    with open(manifest_path) as fh:
        manifest = json.load(fh)

    groups_rel, _ = GROUPED_ARMS[manifest_name]
    groups_path = ROOT / "artifacts" / groups_rel
    if not groups_path.exists():
        pytest.skip(f"{groups_rel} not built yet")

    group_key = manifest["group_key"]
    groups = pd.read_csv(groups_path)[group_key].to_numpy()
    assert len(groups) == manifest["n_samples"], (
        f"{groups_rel} has {len(groups)} rows but the manifest declares "
        f"{manifest['n_samples']} samples -- they were built from different data")

    # Arm C positions ecg_ids by features.csv's index order; arm B does not
    # need it. Only pay the read when the arm actually uses it.
    ids = []
    if GROUPED_ARMS[manifest_name][1] == "ecg_id":
        features = ROOT / "artifacts" / "clean" / "ptbxl" / "features.csv"
        if not features.exists():
            pytest.skip("ptbxl features.csv not built yet")
        ids = [str(v) for v in pd.read_csv(features, usecols=[0]).iloc[:, 0]]

    position = _row_positions(manifest_name, ids, manifest["n_samples"])

    for fold in manifest["folds"]:
        k = fold["k"]
        subjects = {}
        for split in ("train_ids", "calib_ids", "test_ids"):
            rows = [position[s] for s in fold[split]]
            subjects[split] = set(groups[rows].tolist())

        for a, b in (("train_ids", "calib_ids"),
                     ("train_ids", "test_ids"),
                     ("calib_ids", "test_ids")):
            shared = subjects[a] & subjects[b]
            assert not shared, (
                f"{manifest_name} fold {k}: {len(shared)} subject(s) appear in "
                f"both {a} and {b}, e.g. {sorted(shared)[:5]}. Rows are "
                f"disjoint but SUBJECTS are not -- the model can memorise the "
                f"person instead of the condition, and every metric on this arm "
                f"is inflated. Fix make_folds.py before reporting anything.")


@pytest.mark.parametrize("manifest_name", sorted(GROUPED_ARMS))
def test_grouped_manifests_declare_their_group_key(manifest_name):
    """A grouped arm that forgets to declare grouped=True would silently skip
    the check above if it were ever made conditional. Pin the metadata."""
    manifest_path = FOLDS_DIR / manifest_name
    if not manifest_path.exists():
        pytest.skip(f"{manifest_name} not generated yet")
    with open(manifest_path) as fh:
        manifest = json.load(fh)
    assert manifest.get("grouped") is True, f"{manifest_name} is not marked grouped"
    assert manifest.get("group_key"), f"{manifest_name} declares no group_key"
    assert manifest.get("n_groups", 0) > 0


def test_arm_a_has_no_group_key_and_this_is_a_limitation():
    """Arm A cannot be group-checked, and that fact is recorded, not hidden.

    Arm A's samples are labelled sample_0..sample_800 -- the TCGA barcodes are
    anonymised in the UCI extract. There is no patient identifier, so
    patient-level disjointness on arm A CANNOT be verified by any test.

    Indirect evidence is strong (ml/src/audit_arm_a.py measures a maximum
    patient-to-patient correlation of 0.811 with zero pairs above 0.95, so
    there are no duplicated or replicate samples to span a split). But indirect
    evidence is not a group key, and docs/LIMITATIONS.md says so.

    This test exists so that if someone later adds a group key to arm A, it
    fails and forces them to add arm A to GROUPED_ARMS above.
    """
    manifest = load_manifest()
    assert manifest.get("group_key") is None, (
        "arm A now has a group key -- add it to GROUPED_ARMS so it is actually "
        "checked, and update docs/LIMITATIONS.md, which currently states that "
        "patient disjointness on arm A is unverifiable.")
