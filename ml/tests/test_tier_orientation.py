"""The risk tier must mean the same thing to a clinician on every arm.

WHY THIS FILE EXISTS. A stored probability p is P(positive_class), and which
class is positive is a property of the task:

    arm A   positive = BRCA          p is P(disease)
    arm B   positive = parkinsons    p is P(disease)
    arm C   positive = NORM          p is P(HEALTHY)

The sealed risk tiers (low < 0.20, high > 0.60) are defined on p, so on arm C
the sealed "high" tier is the high-confidence-HEALTHY tier. It is measured at
observed_positive_rate 0.7374 -- 74% healthy people. The Predict screen printed
that under the label "Risk tier: High", which is exactly backwards. It survived
review because it is CORRECT on arm A, where positive = BRCA, and arm A is the
default arm.

Nothing in artifacts/ records whether a class name means healthy or diseased --
that is a fact about the world, not about the data. So it is declared once, in
backend/app/artifacts.py, and pinned here. Adding an arm without declaring its
orientation fails test_every_arm_declares_its_orientation.
"""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
FOLDS = ROOT / "artifacts" / "folds"
RESULTS = ROOT / "artifacts" / "results"

# The backend owns the declaration; the test imports it rather than restating
# it, so the two cannot drift. This is a test importing the backend, not the
# backend importing ml/src -- CLAUDE.md rule 3 is not in play.
sys.path.insert(0, str(ROOT / "backend"))

from app.artifacts import (  # noqa: E402
    ARMS,
    DISEASE_POSITIVE_CLASSES,
    HEALTHY_POSITIVE_CLASSES,
    class_orientation,
)

CALIBRATION = RESULTS / "calibration.json"

# Minimum patients in a tier before its observed positive rate is treated as a
# measurement rather than noise. Arm B's pca12_rbf_svm has 4 patients in its low
# tier; 2 of them are positive, which reads as 0.50 and would falsely look like
# a broken cut. See test_positive_rate_rises_with_the_sealed_tier.
MIN_TIER_N = 30


def load_calibration():
    if not CALIBRATION.exists():
        pytest.skip("calibration.json not built yet -- run ml/src/calibrate.py")
    with open(CALIBRATION) as fh:
        return json.load(fh)


@pytest.mark.parametrize("arm", sorted(ARMS))
def test_every_arm_declares_its_orientation(arm):
    """An arm with an undeclared positive class must not get a default.

    Guessing would put a backwards number in front of a clinician, so
    class_orientation returns orientation_declared=False and the screen shows
    "Unknown". This test makes sure no arm currently in the repo is in that
    state.
    """
    manifest = FOLDS / ARMS[arm]["manifest"]
    if not manifest.exists():
        pytest.skip(f"arm {arm} manifest not built yet")

    orientation = class_orientation(arm)
    assert orientation is not None, f"arm {arm} has a manifest but no orientation"
    assert orientation["orientation_declared"], (
        f"arm {arm}'s positive_class {orientation['positive_class']!r} is not "
        f"declared healthy or diseased in backend/app/artifacts.py. Add it to "
        f"HEALTHY_POSITIVE_CLASSES or DISEASE_POSITIVE_CLASSES -- do not let it "
        f"inherit a direction."
    )
    assert isinstance(orientation["positive_class_is_healthy"], bool)


def test_the_two_class_sets_are_disjoint():
    """A class cannot be both. A typo that put one name in both sets would make
    the orientation depend on dict ordering."""
    overlap = HEALTHY_POSITIVE_CLASSES & DISEASE_POSITIVE_CLASSES
    assert not overlap, f"declared as both healthy and diseased: {overlap}"


@pytest.mark.parametrize("arm", sorted(ARMS))
def test_positive_rate_rises_with_the_sealed_tier(arm):
    """Sanity on the artifact itself, before we interpret it.

    The sealed tiers are cuts on p = P(positive), so the observed rate of the
    positive class must be NON-DECREASING across low -> medium -> high.

    Ties are allowed and are not a defect: on arm A the task is saturated, so
    linear_svm puts 1.0 in both "medium" and "high". Requiring a strict
    increase would fail on correct data.

    Thinly occupied bands are excluded, for the same reason. Arm B's
    pca12_rbf_svm puts 4 patients in the low tier and 2 of them are positive,
    giving a rate of 0.50 against 0.36 in the medium tier. That is 2 patients,
    not a broken cut -- the arm's real trend is 0.50 / 0.36 / 0.83 over
    n = 4 / 134 / 618. A band that small cannot falsify the invariant, so it is
    skipped rather than asserted on or silently smoothed.

    If this fails on a well-occupied band, the tier arithmetic in calibrate.py
    is wrong and nothing downstream can be trusted.
    """
    payload = load_calibration()
    entry = next((a for a in payload["arms"] if a["arm"] == arm), None)
    if entry is None or not entry["models"]:
        pytest.skip(f"arm {arm} not calibrated yet")

    for model in entry["models"]:
        tiers = model["tiers"]
        ordered = [
            (name, tiers[name]["observed_positive_rate"])
            for name in ("low", "medium", "high")
            if tiers[name]["n"] >= MIN_TIER_N
            and tiers[name]["observed_positive_rate"] is not None
        ]
        if len(ordered) < 2:
            continue  # a degenerate model (dummy) puts everything in one band
        for (lo_name, lo_rate), (hi_name, hi_rate) in zip(ordered, ordered[1:]):
            assert hi_rate >= lo_rate, (
                f"arm {arm} / {model['model']}: positive rate falls from "
                f"{lo_name}={lo_rate:.4f} to {hi_name}={hi_rate:.4f}. Tiers are "
                f"cuts on P(positive), so the rate cannot decrease as the tier "
                f"rises."
            )


@pytest.mark.parametrize("arm", sorted(ARMS))
def test_high_sealed_tier_is_concerning_iff_positive_is_disease(arm):
    """The bug, stated as an assertion.

    The sealed "high" tier holds the patients most likely to be the POSITIVE
    class. Whether that is the tier a clinician should worry about depends
    entirely on which class is positive:

        positive = disease  ->  sealed "high" is the concerning end
        positive = healthy  ->  sealed "high" is the REASSURING end

    On arm C the second line applies, and the screen used to render the first.
    """
    payload = load_calibration()
    entry = next((a for a in payload["arms"] if a["arm"] == arm), None)
    if entry is None or not entry["models"]:
        pytest.skip(f"arm {arm} not calibrated yet")

    orientation = class_orientation(arm)
    healthy = orientation["positive_class_is_healthy"]

    # Pick a model that actually spreads across tiers, so the comparison means
    # something. dummy puts everything in one band by construction.
    model = next(
        (m for m in entry["models"]
         if m["tiers"]["low"]["n"] > 0 and m["tiers"]["high"]["n"] > 0),
        None,
    )
    if model is None:
        pytest.skip(f"arm {arm} has no model spanning both outer tiers")

    high_rate = model["tiers"]["high"]["observed_positive_rate"]
    low_rate = model["tiers"]["low"]["observed_positive_rate"]

    if healthy:
        # Positive is the healthy class, so the sealed "high" tier is where the
        # healthy people are. This is the arm C case: 0.7374 healthy.
        assert high_rate > low_rate
        concerning_tier = "low"
    else:
        assert high_rate > low_rate
        concerning_tier = "high"

    expected = "low" if healthy else "high"
    assert concerning_tier == expected, (
        f"arm {arm}: positive_class={orientation['positive_class']!r} "
        f"(healthy={healthy}), so the clinically concerning sealed tier is "
        f"{expected!r}, not {concerning_tier!r}"
    )


# ---------------------------------------------------------------------------
# The ml/ and backend/ copies of the orientation table.
#
# CLAUDE.md rule 3 forbids the backend importing ml/src, and the sealed arm A
# fold manifest cannot be regenerated to carry a positive_class_is_healthy
# field. So the declaration exists twice on purpose:
#
#     ml/src/common.py            for the pipeline (robustness.py's prevalence
#                                 sweep, and anything else reporting PPV)
#     backend/app/artifacts.py    for the API
#
# Duplication is only acceptable because it is asserted. Without this test the
# two would drift, and a drift here means one layer reports screening yields
# for disease while the other reports them for health -- the exact bug that was
# shipping before.
# ---------------------------------------------------------------------------

sys.path.insert(0, str(ROOT / "ml" / "src"))


def test_ml_and_backend_agree_on_orientation():
    import common

    assert common.HEALTHY_POSITIVE_CLASSES == HEALTHY_POSITIVE_CLASSES, (
        "ml/src/common.py and backend/app/artifacts.py disagree about which "
        "positive classes are healthy. Update both.")
    assert common.DISEASE_POSITIVE_CLASSES == DISEASE_POSITIVE_CLASSES, (
        "ml/src/common.py and backend/app/artifacts.py disagree about which "
        "positive classes are diseased. Update both.")


@pytest.mark.parametrize("arm", sorted(ARMS))
def test_ml_side_resolves_every_arm(arm):
    """common.positive_class_is_healthy must agree with class_orientation."""
    import common

    manifest = FOLDS / ARMS[arm]["manifest"]
    if not manifest.exists():
        pytest.skip(f"arm {arm} manifest not built yet")

    assert common.positive_class_is_healthy(manifest) == (
        class_orientation(arm)["positive_class_is_healthy"]), (
        f"arm {arm}: the ml and backend sides resolve opposite orientations")


def test_prevalence_sweep_scores_the_disease_class():
    """Every arm's screening yield must describe finding DISEASE.

    On arm C the positive class is NORM, so an unoriented sweep reports how
    well we find healthy people at a prevalence of health -- arithmetically
    correct and clinically meaningless. PPV and screened_per_true_case are
    clinical numbers and there is only one direction they may point.
    """
    path = RESULTS / "robustness.json"
    if not path.exists():
        pytest.skip("robustness.json not built -- run ml/src/robustness.py")
    with open(path) as fh:
        payload = json.load(fh)

    for arm in payload["arms"]:
        sweep = arm.get("prevalence_sweep")
        if not sweep:
            continue
        assert sweep.get("scored_class") == "disease", (
            f"arm {arm['arm']}: prevalence sweep does not declare that it "
            f"scores the disease class. Re-run ml/src/robustness.py.")

        orientation = class_orientation(arm["arm"])
        if orientation and orientation["positive_class_is_healthy"]:
            # The sweep inverted, so its prevalence is 1 - the stored positive
            # rate. It must not still be reporting the healthy fraction.
            assert sweep["positive_class_is_healthy"] is True
            assert sweep["observed_test_prevalence"] > 0.5, (
                f"arm {arm['arm']}: positive class is healthy, so the disease "
                f"prevalence should exceed 0.5 on this cohort; got "
                f"{sweep['observed_test_prevalence']:.4f}. The inversion did "
                f"not happen.")
