"""The early-detection results, and the controls that make them mean anything.

WHY THIS FILE EXISTS. "Do you detect disease early?" is the question the whole
problem statement turns on, so it is the question we are most tempted to
overclaim on. Two things stop that, and both are asserted here:

  1. The staging result must keep its age control, and that control must keep
     FAILING -- age_only at chance is what makes 0.646 mean something.
  2. The lead-time result must keep its verdict. It is a null. If a surface
     ever quotes its 0.564 without "explained_by_age" beside it, we are
     claiming to detect disease before a clinician, which we cannot.

Neither analysis is sealed, and that must stay declared too. A secondary
result presented at the weight of a pre-registered one is exactly the mistake
this project exists not to make.
"""

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
EARLY = ROOT / "artifacts" / "results" / "early_detection.json"


@pytest.fixture(scope="module")
def early():
    if not EARLY.exists():
        pytest.skip("not run yet -- python3 ml/src/early_detection.py")
    with open(EARLY) as fh:
        return json.load(fh)


def model(payload, name):
    for m in payload["staging"]["models"]:
        if m["name"] == name:
            return m
    pytest.fail(f"staging has no model {name}")


# ------------------------------------------------------------- provenance

def test_neither_analysis_claims_to_be_sealed(early):
    assert early["sealed"] is False
    assert early["staging"]["sealed"] is False
    assert early["lead_time"]["sealed"] is False
    for phrase in ("NON-SEALED", "commitment/protocol.yaml", "commitment_addendum/"):
        assert phrase in early["provenance"], (
            f"provenance must say {phrase!r}. A secondary result that does not "
            f"declare itself secondary is a claim we did not earn.")


def test_the_two_analyses_are_bound_together(early):
    """Shipping the positive without the null is the failure mode."""
    rule = early["reporting_rule"]
    assert "together" in rule.lower()
    assert "lead-time" in rule or "lead time" in rule


# -------------------------------------------------- analysis A: staging

def test_the_staging_cohort_is_the_one_we_describe(early):
    s = early["staging"]
    assert s["n_records"] == 2182
    assert s["n_patients"] == 1967
    assert s["n_early"] == 259
    assert s["n_late"] == 1923
    assert s["n_early"] + s["n_late"] == s["n_records"]


def test_the_exclusions_are_reported_and_account_for_the_dataset(early):
    """90% of PTB-XL is excluded. Saying 'in the population' would be false."""
    ex = early["staging"]["exclusions"]
    assert ex["no_staging_recorded"] == 16187
    assert ex["staging_unknown"] == 3430
    total = ex["no_staging_recorded"] + ex["staging_unknown"] + early["staging"]["n_records"]
    assert total == 21799, f"the cohort and the exclusions do not add up: {total}"
    assert "recorded infarction" in ex["statement"]


def test_age_alone_fails_on_the_staging_task(early):
    """The control that may never be cut.

    If age_only ever rises to a real score, the staging result is age in a
    costume and every sentence about it has to change.
    """
    age = model(early, "age_only")
    assert age["mean_auroc_across_folds"] < 0.55, (
        f"age alone now scores {age['mean_auroc_across_folds']:.4f} on the "
        f"staging task. The result is no longer independent of age -- stop "
        f"quoting it until that is understood.")
    assert age["pooled_auroc_lo"] <= 0.5 <= age["pooled_auroc_hi"], (
        "age alone should straddle chance on this task")


def test_the_staging_groups_are_the_same_age(early):
    a = early["staging"]["age_control"]
    assert abs(a["median_age_early"] - a["median_age_late"]) <= 2.0, (
        f"median ages {a['median_age_early']} and {a['median_age_late']} have "
        f"drifted apart; the 'this is not age' sentence no longer holds")
    assert "sentinel" in a["statement"], (
        "the age statement must warn about PTB-XL's age=300 sentinel -- a raw "
        "mean over that column invents an age gap that is not there")


def test_the_staging_result_is_the_number_we_quote(early):
    """rbf_svm at 0.646 is the figure in PITCH.md and on the slide."""
    m = model(early, "rbf_svm")
    assert abs(m["mean_auroc_across_folds"] - 0.6459) < 0.002, (
        f"rbf_svm now means {m['mean_auroc_across_folds']:.4f}; PITCH.md says "
        f"0.646. Change both together.")
    assert all(0.5 < v < 0.8 for v in m["auroc_per_fold"])


def test_the_quantum_arm_is_reported_on_this_task_too(early):
    """It does not win here either, and the screen must be able to say so."""
    q = model(early, "quantum_svm_trained")
    best = early["staging"]["models"][0]
    assert q["mean_auroc_across_folds"] > 0.55, "the quantum arm should beat chance"
    # models[0] is sorted best-first, so this is a tautology unless the sort
    # breaks. It is here to pin the ordering the screen relies on.
    assert best["mean_auroc_across_folds"] >= q["mean_auroc_across_folds"]


# ------------------------------------------------ analysis B: the null

def test_the_lead_time_cohort_is_the_one_we_describe(early):
    l = early["lead_time"]
    assert l["n_converters"] == 193
    assert l["n_stable"] == 436
    assert abs(l["median_lead_days"] - 24.0) < 0.5
    assert l["n_lead_beyond_180_days"] == 54


def test_age_beats_the_model_on_lead_time(early):
    l = early["lead_time"]
    assert l["age_only"]["auroc"] > l["model"]["auroc"], (
        "age no longer beats the model on lead time. That would be a real "
        "finding and every sentence calling this a null has to change.")


def test_the_lead_time_verdict_is_the_null_and_says_why(early):
    l = early["lead_time"]
    joint = l["age_plus_model"]
    assert joint["model_coefficient_lo"] <= 0.0 <= joint["model_coefficient_hi"], (
        f"the model's coefficient over age is now "
        f"[{joint['model_coefficient_lo']:.3f}, {joint['model_coefficient_hi']:.3f}] "
        f"and no longer includes zero.")
    assert joint["includes_zero"] is True
    assert l["verdict"] == "explained_by_age", (
        "the verdict field is what stops a surface quoting 0.564 on its own")
    assert "negative result" in l["statement"]


def test_the_model_score_was_not_retrained(early):
    """Leakage-correct by construction: stored predictions, nothing refitted."""
    scores = early["lead_time"]["model"]["scores"]
    assert "stored" in scores and "held that patient out" in scores
    assert "nothing is retrained" in scores
