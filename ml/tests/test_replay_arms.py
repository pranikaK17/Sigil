"""Guards for the cancer and Parkinson's clinical routes (arms A and B).

Two failure modes are being prevented here, and both are one careless edit away.

THE FIRST IS ARM A LOOKING LIKE CANCER SCREENING. Its task is BRCA_vs_rest over
801 tumour samples with NO healthy controls -- it asks which organ a tumour came
from, every model returns AUROC 1.000, and docs/arm_a_audit.md reports it as a
declared saturation control.

The route DOES walk one sample end to end, because that is the demonstration
the arm exists for: the same five stages, unchanged, on a measurement that is
nothing like an ECG. What it may never do is word that walk as a risk. So the
guards below are on the WORDING rather than on the presence of a number: arm A
must declare `kind: "class_call"`, must ship the sentence saying the number is
not a chance of having cancer, and the page must render both while carrying no
risk tier at all. An earlier version of these tests banned `p_disease` from the
page outright; that banned the demo instead of the overclaim.

THE SECOND IS A REPLAY PASSING AS LIVE SCORING. artifacts/inference/ holds a
fitted bundle for arm C only. Arms A and B serve probabilities the pipeline
computed earlier; if a screen ever stops saying so, the demo is claiming a
capability that does not exist.
"""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
REPLAY = ROOT / "backend" / "app" / "replay.py"
CLINICAL_APP = ROOT / "clinical"
CANCER = CLINICAL_APP / "app" / "cancer" / "page.tsx"
PARKINSONS = CLINICAL_APP / "app" / "parkinsons" / "page.tsx"

pytestmark = pytest.mark.skipif(
    not REPLAY.exists(), reason="backend/app/replay.py not present")


def _module():
    import importlib.util
    import sys
    sys.path.insert(0, str(ROOT / "backend"))
    spec = importlib.util.spec_from_file_location("app.replay", REPLAY)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# ---------------------------------------------------------------------------
# Arm A is a control, and the route must look like one
# ---------------------------------------------------------------------------

def test_arm_a_is_flagged_saturated_and_arm_b_is_not():
    m = _module()
    assert m.REPLAY_ARMS["A"]["saturated"] is True, (
        "arm A must stay flagged saturated -- 801 tumour samples, no healthy "
        "controls, every model at AUROC 1.000")
    assert m.REPLAY_ARMS["B"]["saturated"] is False


def test_arm_a_narrative_says_there_are_no_healthy_controls():
    """The one fact that makes 'cancer screening' impossible on this arm."""
    text = _module().REPLAY_ARMS["A"]["why_not_screening"].lower()
    assert "no healthy people" in text or "no healthy controls" in text
    assert "1.000" in text or "solved problem" in text


def test_arm_a_declares_its_answer_is_a_class_call_not_a_risk():
    """The wording is served, not left to the screen.

    Arm A's probability is how strongly a sample matches the breast group.
    Every sample in the arm is already a tumour, so wording it as a chance of
    having cancer would be false -- and a screen that invents its own wording
    is exactly how that happens."""
    m = _module()
    a = m.REPLAY_ARMS["A"]["wording"]
    assert a["kind"] == "class_call"
    assert a["not_a_risk_score"], (
        "arm A must ship the sentence that says this number is not a risk")
    assert "not a chance of having cancer" in a["not_a_risk_score"].lower()
    assert "chance" not in a["probability_label"].lower(), (
        f"arm A labels its probability {a['probability_label']!r}, which reads "
        f"as a risk")
    assert m.REPLAY_ARMS["B"]["wording"]["kind"] == "risk_score", (
        "arm B has healthy controls; its number IS a risk and must say so")


def test_arm_c_is_not_replayed_here():
    """Arm C has a live path. Serving it as a replay too would give the demo
    two different answers for the same recording."""
    assert "C" not in _module().REPLAY_ARMS


@pytest.mark.skipif(not CANCER.exists(), reason="/cancer route not built")
def test_the_cancer_route_carries_no_risk_tier():
    """The route may show the number. It may not band it as risk.

    The sealed tiers exist for arms where a high score means concern. On arm A
    a high score only means the sample looks like the breast group, so a tier
    rendered here would be a risk claim the data cannot support -- the same
    shape as the arm C tier inversion this project already shipped once."""
    src = CANCER.read_text()
    # Strip comments: the header explains at length why these are absent, and
    # naming them there is the point.
    code = re.sub(r"/\*.*?\*/|//[^\n]*", "", src, flags=re.S)
    for banned in ("clinical_tier", "sealed_tier", "TIER_FRAME", "TIER_TEXT",
                   "risk tier", "Risk tier"):
        assert banned not in code, (
            f"clinical/app/cancer/page.tsx references {banned!r}. A high score "
            f"on arm A means 'looks like breast tissue', not 'high risk' -- "
            f"see docs/arm_a_audit.md.")


@pytest.mark.skipif(not CANCER.exists(), reason="/cancer route not built")
def test_the_cancer_route_words_its_answer_from_the_served_wording():
    """The page must print the backend's wording rather than its own.

    If this screen ever hard-codes a sentence about the probability, the guard
    in test_arm_a_declares_its_answer_is_a_class_call_not_a_risk stops
    protecting anything."""
    code = re.sub(r"/\*.*?\*/|//[^\n]*", "", CANCER.read_text(), flags=re.S)
    assert "wording" in code, (
        "the /cancer route never reads the served wording, so its answer is "
        "worded by the screen")
    assert "not_a_risk_score" in code, (
        "the 'this is not a chance of having cancer' sentence is served but "
        "never rendered")
    assert "probability_label" in code


@pytest.mark.skipif(not CANCER.exists(), reason="/cancer route not built")
def test_the_cancer_route_states_it_is_not_screening():
    # The sentence itself is served, not typed into the page -- so the guard
    # is in two halves: the backend must say it, and the page must render it.
    served = _module().REPLAY_ARMS["A"]["why_not_screening"].lower()
    assert "not a cancer test" in served, (
        "arm A must state plainly that it is not a cancer test")
    assert "why_not_screening" in CANCER.read_text(), (
        "the /cancer route never renders that sentence, so nothing on screen "
        "says it is not a cancer test")


@pytest.mark.skipif(not CANCER.exists(), reason="/cancer route not built")
def test_the_cancer_route_reports_the_saturation_rather_than_hiding_it():
    """The 1.000 is shown and labelled, not omitted.

    Dropping it would look tidier and would be the dishonest choice: a judge
    finding 1.000 in the artifacts after it was left off the screen is the
    worst version of this conversation."""
    src = CANCER.read_text().lower()
    assert "best_auroc" in src, "the AUROC must still be rendered"
    assert "solved task" in src or "reported as a control" in src


# ---------------------------------------------------------------------------
# The replay is never dressed up as live scoring
# ---------------------------------------------------------------------------

def test_the_replay_note_names_the_only_live_arm():
    note = _module().REPLAY_NOTE.lower()
    assert "replay" in note
    assert "not being recomputed" in note or "not live" in note
    assert "ecg arm" in note, (
        "the note must say which arm IS live, otherwise a reader assumes none "
        "of them are")


def test_the_parkinsons_route_renders_the_replay_note():
    """The voice route DOES show per-subject probabilities, so it is the one
    that has to say they were computed earlier.

    The fact is said once, quietly, next to the result -- not as a banner
    above the demo -- so this checks the served sentence is rendered rather
    than pinning an exact banner heading.

    The cancer route shows no probability at all -- its honesty line is
    "not a cancer test" instead, asserted separately above."""
    if not PARKINSONS.exists():
        pytest.skip("/parkinsons route not built")
    src = PARKINSONS.read_text()
    assert "replay_note" in src, (
        "clinical/app/parkinsons/page.tsx never renders replay_note, so "
        "nothing on screen says these probabilities were computed earlier")
    note = _module().REPLAY_NOTE.lower()
    assert "recomputed" in note or "not live" in note, (
        "REPLAY_NOTE no longer says the number is not being computed now")


def test_replay_fits_nothing_and_imports_no_ml_code():
    """CLAUDE.md rules 3 and 4: the backend does not train and does not import
    ml/src. A replay module is exactly where someone would be tempted."""
    src = REPLAY.read_text()
    # Past the module docstring and without comments: both legitimately name
    # ml/src in order to explain why nothing here imports it.
    code = src.split('"""', 2)[-1]
    code = re.sub(r"#[^\n]*", "", code)

    # Importing or executing ML code is the violation. Naming the command a
    # member should run -- "python ml/src/baselines.py" -- is the honest empty
    # state CLAUDE.md rule 5 requires, so it is not one.
    for banned in ("from sklearn", "import sklearn", "sys.path", "ml.src",
                   ".fit(", "joblib.load", "subprocess"):
        assert banned not in code, (
            f"backend/app/replay.py contains {banned!r} -- it must read "
            f"artifacts and nothing else")

    for line in code.splitlines():
        stripped = line.strip()
        if stripped.startswith(("import ", "from ")):
            assert "ml" not in stripped.split()[1].split(".")[0], (
                f"backend/app/replay.py imports ML code: {stripped!r}")


# ---------------------------------------------------------------------------
# The row-to-subject mapping is checked, never assumed
# ---------------------------------------------------------------------------

def test_pooled_refuses_when_the_fold_order_disagrees():
    """The pooled arrays are fold-major, not source order. If the manifest and
    the stored predictions disagree, a row cannot be safely named and the
    module must refuse -- the alternative is attaching the right probability to
    the wrong subject."""
    src = REPLAY.read_text()
    assert "np.array_equal(folds" in src, (
        "the fold-order check is gone; _pooled would name rows on trust")
    assert "wrong subject" in src.lower()


def test_orientation_is_read_not_hard_coded():
    """On arms A and B the positive class is the disease; on arm C it is NORM.
    Assuming either is how the tier shipped backwards once already."""
    src = REPLAY.read_text()
    assert "class_orientation" in src
    assert "positive_class_is_healthy" in src


# ---------------------------------------------------------------------------
# The numbers a route quotes come from artifacts
# ---------------------------------------------------------------------------

def test_the_shared_failure_ratio_is_computed_not_typed():
    """docs/PITCH.md forbids quoting the diversity gain unqualified. The panel
    route derives the ratio from the artifact so it cannot go stale."""
    src = REPLAY.read_text()
    fn = re.search(r"def panel\(.*", src, re.S)
    assert fn, "replay.py no longer defines panel()"
    body = fn.group(0)
    assert "naive_top12_mean_overlap" in body and "mean_pairwise_overlap" in body
    assert "3.4" not in body, (
        "the ratio must be computed from the artifact, never typed in -- it "
        "differs per arm and PITCH.md bans quoting it unqualified")
    assert "honest_caveat" in body, (
        "the 'say the arm with the number' caveat must ship with the ratio")


# ---------------------------------------------------------------------------
# The per-arm pipeline and the subject input view
# ---------------------------------------------------------------------------

def test_the_pipeline_labels_exactly_two_stages_quantum_on_both_arms():
    """CLAUDE.md: 'Only two stages are quantum. Everything else is ordinary
    Python.' A walkthrough that quietly promotes a third is the overclaim this
    card exists to prevent, and it is one edit away."""
    m = _module()
    for arm in ("A", "B"):
        p = m.pipeline(arm)
        assert p["ready"], p
        quantum = [s for s in p["stages"] if s["kind"] == "quantum"]
        assert len(quantum) == 2, (
            f"arm {arm} labels {len(quantum)} stages quantum; the pipeline has "
            f"two -- marker selection and the kernel")
        for s in quantum:
            assert s.get("why_quantum"), (
                f"arm {arm} stage {s['n']} claims to be quantum without saying "
                f"why")
        assert {s["kind"] for s in p["stages"]} == {"classical", "quantum"}


def test_the_pipeline_says_its_numbers_are_from_the_scoring_run():
    """These arms have no live path. A stepped walkthrough looks exactly like a
    live run, so the screen must say the figures are not one."""
    m = _module()
    for arm in ("A", "B"):
        when = m.pipeline(arm)["measured_when"].lower()
        assert "scoring run" in when
        assert "not from a request" in when or "no live path" in when
        # A real QPU run now exists (arm C, ibm_fez). That makes this line
        # MORE load-bearing, not less: the card must still deny that these
        # numbers came off a device, and must not imply this arm was the one
        # that ran. Checked as substance, not as a fixed phrase.
        hw = m.pipeline(arm)["hardware"].lower()
        assert "no number here came from quantum hardware" in hw, hw
        assert "simulated" in hw, hw
        if "ibm" in hw:
            assert "ecg arm, not this one" in hw, (
                f"arm {arm} was never run on hardware; the ECG arm was. "
                f"Saying otherwise on this screen implies this arm's data "
                f"went to a device: {hw}")


def test_every_pipeline_stage_names_the_artifact_it_read():
    """A number on screen with no source is a number nobody can check."""
    m = _module()
    for arm in ("A", "B"):
        for s in m.pipeline(arm)["stages"]:
            assert s.get("source"), f"arm {arm} stage {s['n']} has no source"


def test_the_subject_input_view_on_arm_a_offers_values_and_no_biology():
    """Arm A's twelve values are shown; their meaning is not invented.

    The markers are anonymised column indices. A description that named a gene
    or hinted at what it does would be fabricated, so every marker on this arm
    reports known=False and the payload is flagged as not a risk score."""
    out = _module().subject_input("A", 0)
    assert out["ready"] is True, out
    assert out["is_risk_score"] is False, (
        "arm A's subject view must not be flagged as a risk score")
    assert len(out["markers"]) == 12
    for m in out["markers"]:
        assert m["known"] is False, (
            f"marker {m['marker']!r} claims a known meaning; this release "
            f"ships anonymised indices")
        assert m["measures"], "every marker must still say what it measures"
    assert "no biological interpretation" in out["note"].lower()


def test_the_subject_input_view_checks_the_label_before_showing_values():
    """The values and the probability come from different files. If they
    disagree about who this subject is, the screen would attach one person's
    measurements to another's answer."""
    src = REPLAY.read_text()
    assert 'z["yte"][row]' in src and "belong to someone" in src, (
        "the label cross-check in subject_input is gone")


def test_every_voice_marker_in_every_panel_has_a_plain_description():
    """A marker with no description renders as a bare code like
    `tqwt_TKEO_std_dec_12` on the demo screen.

    Checked against the panels actually selected, not a hand-kept list, so a
    re-run of qubo_select.py that picks a new feature family fails here rather
    than on stage.
    """
    import json
    panels = ROOT / "artifacts" / "panels"
    plain_path = ROOT / "backend" / "app" / "plain.py"
    if not plain_path.exists():
        pytest.skip("backend/app/plain.py not present")

    import importlib.util
    spec = importlib.util.spec_from_file_location("_plain", plain_path)
    plain = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(plain)

    missing = set()
    for k in range(5):
        f = panels / f"parkinsons_fold_{k}.json"
        if not f.exists():
            pytest.skip("arm B panels not built")
        for name in json.loads(f.read_text())["selected_names"]:
            if not plain.describe_voice_marker(name)["known"]:
                missing.add(name)

    assert not missing, (
        f"backend/app/plain.py has no description for {sorted(missing)}, so "
        f"they reach the voice screen as bare feature codes. Add a family to "
        f"VOICE_FAMILIES.")


def test_the_voice_descriptions_state_no_clinical_reading():
    """Same contract as the ECG markers: what the number measures, never what
    it means. 'Breathier voice' or 'vocal tremor' would be a reading no
    artifact in this project supports."""
    plain_path = ROOT / "backend" / "app" / "plain.py"
    if not plain_path.exists():
        pytest.skip("backend/app/plain.py not present")
    import importlib.util
    spec = importlib.util.spec_from_file_location("_plain", plain_path)
    plain = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(plain)

    banned = ("tremor", "breathy", "breathier", "hoarse", "slurred",
              "symptom", "severity", "parkinson")
    for _, what in plain.VOICE_FAMILIES:
        low = what.lower()
        for b in banned:
            assert b not in low, (
                f"the voice description {what!r} contains {b!r} -- that is a "
                f"clinical reading, not a description of the measurement")
    assert "not what it means" in plain.VOICE_MARKERS_NOTE.lower()
