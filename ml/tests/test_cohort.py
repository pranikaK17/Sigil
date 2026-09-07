"""The demo cohort must be recomputable from itself, and honest about itself.

WHY THIS FILE EXISTS. `artifacts/cohort/ptbxl_screening.json` is the only
artifact a judge will actually look at, and it is the one artifact that is
CONSTRUCTED rather than measured: the patients in it are drawn at the sealed
0.20 prevalence rather than PTB-XL's own 0.584. That construction is legitimate
-- it is the same re-weighting robustness.py's prevalence sweep performs, and
it changes which patients are present, never any patient's probability -- but
it is exactly the kind of step that turns into a fabricated number if nobody is
watching.

So every summary in the file is re-derived here from the per-patient rows. If
`reveal_at_capacity` ever disagrees with the patients it claims to count, this
fails.
"""

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
COHORT = ROOT / "artifacts" / "cohort" / "ptbxl_screening.json"
CAPACITY = 20


@pytest.fixture(scope="module")
def cohort():
    if not COHORT.exists():
        pytest.skip("no cohort yet -- run ml/src/export_cohort.py")
    with open(COHORT) as fh:
        return json.load(fh)


def test_one_row_per_patient(cohort):
    """Two recordings from the same person would double-count them in the Reveal."""
    rows = cohort["patients"]
    ecg_ids = [r["ecg_id"] for r in rows]
    patient_ids = [r["patient_id"] for r in rows]
    assert len(set(ecg_ids)) == len(rows), "duplicate ecg_id in the cohort"
    assert len(set(patient_ids)) == len(rows), (
        "the same patient appears twice. 2,111 PTB-XL patients have more than "
        "one recording; the draw must stay patient-disjoint.")
    assert cohort["n_patients"] == len(rows)


def test_the_stated_prevalence_is_the_prevalence_in_the_file(cohort):
    rows = cohort["patients"]
    observed = sum(r["truth_abnormal"] for r in rows) / len(rows)
    stated = cohort["cohort_construction"]["prevalence"]
    assert abs(observed - stated) < 0.005, (
        f"the file says it was drawn at {stated} but holds {observed:.4f}")


def test_the_construction_is_declared_not_hidden(cohort):
    """A re-weighted cohort that does not say so is a fabricated population."""
    c = cohort["cohort_construction"]
    assert c["source_prevalence"] > c["prevalence"], (
        "the source prevalence should exceed the demo prevalence -- PTB-XL is "
        "a referral population")
    for key in ("prevalence_source", "statement"):
        assert c[key] and len(c[key]) > 20, f"{key} does not explain itself"
    assert "sealed" in c["prevalence_source"], (
        "the demo prevalence must come from commitment/protocol.yaml, not from "
        "a number someone picked to make the Reveal look good")


def test_clinical_numbers_are_oriented_to_disease(cohort):
    """Arm C's positive class is NORM. Every clinical field must be 1 - p."""
    assert cohort["orientation"]["positive_class"] == "NORM"
    assert cohort["orientation"]["positive_class_is_healthy"] is True
    low, high = cohort["risk_tiers"]["low"], cohort["risk_tiers"]["high"]
    for r in cohort["patients"]:
        assert abs(r["p_abnormal"] - (1.0 - r["p_positive"])) < 1e-6
        expected = ("low" if r["p_abnormal"] < low
                    else "high" if r["p_abnormal"] > high else "medium")
        assert r["clinical_tier"] == expected, (
            f"ecg_id {r['ecg_id']}: clinical tier {r['clinical_tier']} does "
            f"not follow from p_abnormal {r['p_abnormal']}")


def test_the_declined_are_the_least_confident(cohort):
    """'System declines to answer' must be the sealed rule, not a hand-picked set."""
    threshold = cohort["abstention"]["threshold"]
    declined = [r for r in cohort["patients"] if not r["answered"]]
    answered = [r for r in cohort["patients"] if r["answered"]]
    assert declined, "nobody is declined; link 4 has nothing to show"
    assert all(r["confidence"] < threshold for r in declined)
    assert all(r["confidence"] >= threshold for r in answered)
    assert cohort["abstention"]["n_declined_in_cohort"] == len(declined)


def test_every_ordering_covers_the_cohort(cohort):
    ids = {r["ecg_id"] for r in cohort["patients"]}
    answered = {r["ecg_id"] for r in cohort["patients"] if r["answered"]}
    orderings = cohort["orderings"]
    assert set(orderings["by_model"]) == answered, (
        "by_model must rank exactly the patients the system answers on")
    for key in ("by_model_including_declined", "by_age", "random"):
        assert set(orderings[key]) == ids, f"{key} does not cover the cohort"
        assert len(orderings[key]) == len(ids), f"{key} repeats a patient"


def test_the_reveal_counts_what_it_says_it_counts(cohort):
    """Re-derive the headline of the demo from the rows underneath it."""
    truth = {r["ecg_id"]: r["truth_abnormal"] for r in cohort["patients"]}
    o = cohort["orderings"]
    reveal = cohort["reveal_at_capacity"]
    k = reveal["capacity"]
    assert k == CAPACITY

    def hits(order):
        return sum(truth[e] for e in order[:k])

    for field, order in (("platform", o["by_model"]),
                         ("platform_including_declined",
                          o["by_model_including_declined"]),
                         ("age_alone", o["by_age"]),
                         ("random", o["random"])):
        assert reveal[field] == hits(order), (
            f"reveal_at_capacity.{field} says {reveal[field]} but the stored "
            f"ordering yields {hits(order)}")


def test_the_platform_beats_the_baselines_it_is_shown_against(cohort):
    """The demo's whole claim, asserted.

    If this fails the demo is not dishonest -- it is just no longer a
    demonstration. Change the script and the screen together, do not silence it.
    """
    r = cohort["reveal_at_capacity"]
    assert r["platform"] > r["age_alone"] >= r["random"], (
        f"platform {r['platform']}, age {r['age_alone']}, random {r['random']}")


def test_abstention_is_not_doing_the_work(cohort):
    """Skipping the hard cases must not be what makes the platform look good.

    Ranking the declined patients anyway should barely move the count -- they
    sit near p = 0.5, so they were never going to be in the top 20.
    """
    r = cohort["reveal_at_capacity"]
    assert abs(r["platform"] - r["platform_including_declined"]) <= 1, (
        "the platform's score depends on which patients it refused to score. "
        "That is cherry-picking, whatever the sealed rule says.")


def test_the_traces_are_real_and_drawable(cohort):
    trace_cfg = cohort["trace"]
    assert trace_cfg["lead"] == "II"
    for r in cohort["patients"]:
        t = r["trace_mv"]
        assert len(t) == trace_cfg["n_points"], f"ecg_id {r['ecg_id']}"
        assert all(isinstance(v, float) for v in t)
        # Real ECG in mV. A flat line means the reader failed silently.
        assert max(t) - min(t) > 0.05, f"ecg_id {r['ecg_id']} is flat"
        assert max(abs(v) for v in t) < 20.0, f"ecg_id {r['ecg_id']} is not in mV"


def test_the_file_says_it_is_not_the_best_model(cohort):
    """The demo runs the quantum arm. It must not imply the quantum arm won."""
    honesty = cohort["honesty"]
    assert "pca12_rbf_svm" in honesty["not_the_best_model"]
    assert "referred" in honesty["not_a_screening_population"]
