"""
The QPU-scored experiment must never become the sealed result.

WHY THIS FILE EXISTS. hardware_score_ptbxl.py produces something the project
has never had: an AUROC computed from features measured on real quantum
hardware. That number is far more quotable than the 8-row circuit validation,
and it is exactly the kind of number that drifts onto the wrong slide.

Three things make it NOT the sealed comparison, and each is guarded here:

  1. Its training kernel is SIMULATED. Only the test projections were measured.
     Calling it "the pipeline on a QPU" would be false.
  2. It is one fold, a subsample of the test block, and a wide interval. The
     sealed comparison is five folds and the full test set.
  3. commitment/protocol.yaml names quantum_svm_trained against rbf_svm on
     simulated projections. Substituting a different experiment for the
     pre-registered one is the precise failure the seal exists to prevent.

These tests are structural: they pass whether or not the run has happened, and
they check routing and containment rather than values. The values are pinned in
test_claims_consistency.py once the run completes.
"""

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "artifacts" / "results"
SCORE = RESULTS / "hardware_score_ptbxl.json"

# Every metrics file the sealed comparison and the scoreboard are read from.
METRICS = ("metrics.json", "metrics_ptbxl.json", "metrics_parkinsons.json")

HARDWARE_MODEL = "quantum_svm_hardware_test"


def _score():
    if not SCORE.exists():
        pytest.skip("the QPU scoring run has not been done")
    return json.loads(SCORE.read_text())


def test_the_hardware_model_is_in_no_metrics_file():
    """The containment rule. One leak here and the scoreboard is wrong."""
    for name in METRICS:
        path = RESULTS / name
        if not path.exists():
            continue
        names = [m.get("name") for m in json.loads(path.read_text()).get("models", [])]
        assert HARDWARE_MODEL not in names, (
            f"{name} contains {HARDWARE_MODEL}. The QPU-scored experiment has a "
            f"simulated training kernel, one fold and a subsampled test set. It "
            f"is not comparable to the models on this board and must not sit "
            f"on it.")


def test_the_sealed_comparison_still_names_the_registered_models():
    """The seal names quantum_svm_trained vs rbf_svm. It must keep naming them."""
    for name in METRICS:
        path = RESULTS / name
        if not path.exists():
            continue
        pc = json.loads(path.read_text()).get("primary_comparison") or {}
        if not pc:
            continue
        assert pc.get("quantum") == "quantum_svm_trained", (
            f"{name}'s sealed comparison names {pc.get('quantum')!r}. "
            f"commitment/protocol.yaml registered quantum_svm_trained.")
        assert pc.get("classical") == "rbf_svm", (
            f"{name}'s sealed comparison names {pc.get('classical')!r}. "
            f"commitment/protocol.yaml registered rbf_svm.")


def test_the_record_declares_which_half_was_measured():
    """A reader must not have to guess what actually touched the device."""
    d = _score()
    if d.get("status") != "complete":
        pytest.skip("run still in progress")
    assert "simulated" in d["training_projections"].lower(), d["training_projections"]
    assert "measured" in d["test_projections"].lower(), d["test_projections"]
    assert "not the sealed comparison" in d["claim"].lower(), d["claim"]


def test_the_hardware_auroc_is_reported_against_the_same_patients():
    """Hardware vs the full-fold number would be a different set of people.

    The only honest comparison is hardware features against simulated features
    on identical rows, so both must be present and both must come from the
    same subsample.
    """
    d = _score()
    if d.get("status") != "complete":
        pytest.skip("run still in progress")
    assert "auroc_hardware" in d and "auroc_simulated_same_rows" in d
    assert len(d["test_row_index"]) == d["n_patients"], (
        "the row index and the patient count disagree, so it is not clear "
        "which patients the AUROC describes")


def test_the_interval_is_reported_and_is_honestly_wide():
    """A small-n result must ship its interval, and nobody may quietly drop it."""
    d = _score()
    if d.get("status") != "complete":
        pytest.skip("run still in progress")
    lo, hi = d.get("auroc_hardware_lo"), d.get("auroc_hardware_hi")
    assert lo is not None and hi is not None, "no confidence interval recorded"
    assert hi > lo, "degenerate interval"
    # Not an accuracy assertion -- a reminder encoded as a test. If a future
    # run is large enough to tighten this below 0.02, the claim it supports
    # changes and the registry rows must be revisited deliberately.
    assert hi - lo > 0.02, (
        "the interval is unexpectedly tight for this design. Re-read what the "
        "run can support before quoting it.")
