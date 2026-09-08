"""The plain-language marker names must describe the features we actually compute.

WHY. `backend/app/plain.py` tells a judge that `V1_bp_lo` is "the share of lead
V1's energy in the slow band (0.5-4 Hz)". That sentence is only honest while
`ml/src/ptbxl_features.py` really computes band power between 0.5 and 4 Hz. If
someone re-tunes the bands, or adds an eleventh statistic, the screen keeps
confidently saying the old thing -- to a room that cannot check.

This is the same mechanism as test_glossary_plain_tier.py (wording) and
test_claims_consistency.py (numbers), applied to the vocabulary: a fact stated
in two files is a fact that will drift.

The second half of the file is the more important half. It asserts what the
plain layer may NOT say -- no diagnosis, no timeframe, no "early". Those are
the sentences an AI assistant will cheerfully add to a demo screen the night
before a presentation, and each one asserts a claim this project measured and
did not find.
"""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PLAIN = ROOT / "backend" / "app" / "plain.py"
FEATURES = ROOT / "ml" / "src" / "ptbxl_features.py"

pytestmark = pytest.mark.skipif(
    not PLAIN.exists(), reason="backend/ not present")


def _plain_module():
    """Import backend/app/plain.py without importing the FastAPI app.

    plain.py deliberately has no imports of its own, so it can be loaded on its
    own -- which is also what makes it safe to call from anywhere.
    """
    import importlib.util
    spec = importlib.util.spec_from_file_location("_plain", PLAIN)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# ---------------------------------------------------------------------------
# The vocabulary matches the extractor
# ---------------------------------------------------------------------------

def test_the_bands_match_the_extractor():
    """The Hz numbers quoted on screen are the Hz numbers in the FFT mask."""
    source = FEATURES.read_text()
    declared = re.search(r"BANDS\s*=\s*\[(.*?)\]", source, re.S)
    assert declared, "ptbxl_features.py no longer declares BANDS"

    actual = {name: (float(lo), float(hi)) for name, lo, hi in
              re.findall(r'\("([a-z_]+)",\s*([\d.]+),\s*([\d.]+)\)',
                         declared.group(1))}
    assert actual == _plain_module().BANDS_HZ, (
        f"ptbxl_features.py computes {actual} but backend/app/plain.py tells "
        f"the user {_plain_module().BANDS_HZ}. The screen is quoting band "
        f"edges the pipeline does not use.")


def test_every_statistic_the_extractor_produces_has_a_plain_sentence():
    """A marker with no sentence renders as a raw code on the demo screen."""
    source = FEATURES.read_text()
    stacked = re.search(r"np\.vstack\(\[(.*?)\]\s*\+\s*band_powers\)", source)
    assert stacked, "ptbxl_features.py no longer builds per_lead by vstack"

    # The vstack names local variables; map them to the feature-name suffixes
    # the pipeline writes out. `mn`/`mx` are the two that differ.
    rename = {"mn": "min", "mx": "max"}
    time_domain = [rename.get(n.strip(), n.strip())
                   for n in stacked.group(1).split(",") if n.strip()]

    expected = set(time_domain) | set(_plain_module().BANDS_HZ)
    described = set(_plain_module().STATISTICS)
    assert expected <= described, (
        f"ptbxl_features.py computes {sorted(expected - described)} but "
        f"backend/app/plain.py has no plain sentence for it, so it reaches "
        f"the screen as a bare code.")


def test_all_twelve_leads_are_named():
    p = _plain_module()
    assert len(p.LEADS) == 12, "PTB-XL records 12 leads"
    assert len(p.STATISTICS) * len(p.LEADS) == 120, (
        "12 leads x 10 statistics is the 120 features every doc quotes")


def test_a_marker_code_splits_on_the_first_underscore():
    """`V1_bp_lo` is lead V1, not lead `V1_bp`."""
    p = _plain_module()
    d = p.describe_marker("V1_bp_lo")
    assert d["lead"] == "V1" and d["statistic"] == "bp_lo" and d["known"]
    d = p.describe_marker("III_dom_freq")
    assert d["lead"] == "III" and d["statistic"] == "dom_freq" and d["known"]


def test_an_unknown_code_is_returned_as_itself_not_guessed():
    """A renamed feature must show as its code, never as a wrong sentence."""
    d = _plain_module().describe_marker("ZZ_wibble")
    assert d["known"] is False
    assert d["plain_name"] == "ZZ_wibble"
    assert d["measures"] is None


# ---------------------------------------------------------------------------
# What the plain layer may not say
# ---------------------------------------------------------------------------

# Each of these is a sentence shape that reads well on a demo screen and
# asserts something this project either measured as false or never measured.
FORBIDDEN = {
    "early sign": "the lead-time experiment returned a null (PITCH.md)",
    "early detection of": "no per-patient early-detection claim is supported",
    "recommend follow-up": "no artifact measures a referral timeframe",
    "within 24 hours": "no artifact measures a referral timeframe",
    "consistent with": "a clinical reading of a summary statistic",
    "irregular heartbeat": "a clinical reading no artifact supports",
    "heart rate variability": "not among the 120 features",
    "stage 1": "the stage-1-vs-stage-3 comparison was never run",
    "stage 3": "the stage-1-vs-stage-3 comparison was never run",
    "this patient": "a headline describes what the model did, not the patient",
}

# "diagnosis" is allowed in exactly one direction: denying that we make one.
# A blanket ban would forbid the disclaimer, which is the sentence we most
# want on screen.
DIAGNOSIS_OK = ("not a diagnosis", "does not diagnose", "not diagnose",
                "does not map", "no such mapping")


def _shipped_sentences(p):
    """Every string this module actually puts in front of a reader.

    Scanning the file text instead would flag the docstring and the comments,
    which name the forbidden shapes precisely in order to forbid them.
    """
    out = []
    for spec in p.STATISTICS.values():
        out += [spec["plain"], spec["measures"]]
    for group, where in p.LEADS.values():
        out.append(where)
    out += list(p.LEAD_GROUPS.values())
    for spec in p.HEADLINES.values():
        out += list(spec.values())
    out += [p.MARKER_NOTE, p.OCCLUSION_NOTE, p.HEADLINE_CAVEAT]
    return [s.lower() for s in out]


def test_no_shipped_sentence_states_a_clinical_reading():
    for sentence in _shipped_sentences(_plain_module()):
        for phrase, why in FORBIDDEN.items():
            assert phrase not in sentence, (
                f"backend/app/plain.py ships {phrase!r} in: {sentence!r}. "
                f"Not allowed: {why}.")


def test_diagnosis_is_only_ever_denied_never_offered():
    for sentence in _shipped_sentences(_plain_module()):
        if "diagnos" not in sentence:
            continue
        assert any(ok in sentence for ok in DIAGNOSIS_OK), (
            f"backend/app/plain.py mentions a diagnosis affirmatively: "
            f"{sentence!r}. The model does not diagnose.")


def test_every_headline_carries_the_caveat():
    p = _plain_module()
    for key, spec in p.HEADLINES.items():
        assert set(spec) == {"verdict", "because", "next"}, (
            f"the {key!r} headline must keep all three layers")
    assert "not a diagnosis" in p.HEADLINE_CAVEAT.lower()
    assert "sooner than a clinician" in p.HEADLINE_CAVEAT.lower()


def test_the_headline_never_replaces_the_probability():
    """Layer 1 sits beside the number, it does not hide it.

    Hiding the probability is how sealed_tier and clinical_tier stopped being
    reconcilable with calibration.json in the bug fixed on Day 6.
    """
    p = _plain_module()
    payload = {"ready": True, "decision": "answer",
               "clinical_tier": "high_concern", "p_abnormal": 0.81}
    out = p.headline(payload)
    assert out["headline"]["number_shown_beside_it"] == "p_abnormal"
    assert out["p_abnormal"] == 0.81, "headline() must not touch any number"


def test_abstention_outranks_the_tier():
    """An abstained recording must not be headlined by its tier.

    The tier still exists on an abstention, and reading it out would present a
    verdict the system explicitly declined to give.
    """
    p = _plain_module()
    out = p.headline({"ready": True, "decision": "abstain",
                      "clinical_tier": "high_concern", "p_abnormal": 0.55})
    assert out["headline"]["key"] == "abstain"


# ---------------------------------------------------------------------------
# The served copy is still the clinical app's copy
# ---------------------------------------------------------------------------

# test_clinical_app.py scans clinical/*.tsx for words this dataset cannot
# support. Moving that app's prose into /api/clinical/vocabulary took it out of
# that scan's reach -- the words still render on the same screen, they just
# arrive over HTTP now. So the same guard is applied here, at the new source.
#
# "early" is the one that matters: artifacts/results/early_detection.json
# records the lead-time result as explained_by_age.
CLINICAL_BANNED = {
    "early": r"\bearl(y|ier|iest)\b",
    "test ordering": r"\b(recommend|order)(ed|s|ing)?\s+(a\s+|an\s+|more\s+|"
                     r"further\s+|additional\s+)?tests?\b",
}


def _served_copy(p):
    """Every string /api/clinical/vocabulary puts on the clinical screen."""
    out = list(_shipped_sentences(p))
    for entry in p.EXPLAIN.values():
        out += [entry["term"], entry["layman"]]
        if entry.get("never"):
            out.append(entry["never"])
    out += [p.PIPELINE["note"], p.PIPELINE["verdict"], p.PIPELINE["hardware"]]
    for stage in p.PIPELINE["stages"]:
        out += [stage["name"], stage["what"]]
        if stage.get("why_quantum"):
            out.append(stage["why_quantum"])
    out += list(p.SCREENING_MEANING.values())
    return [s.lower() for s in out]


@pytest.mark.parametrize("label", sorted(CLINICAL_BANNED))
def test_served_copy_obeys_the_clinical_apps_banned_words(label):
    pattern = re.compile(CLINICAL_BANNED[label], re.I)
    hits = [s for s in _served_copy(_plain_module()) if pattern.search(s)]
    assert not hits, (
        f"backend/app/plain.py serves {label!r} to the clinical app, which "
        f"ml/tests/test_clinical_app.py forbids in that app's own sources. "
        f"Moving the copy to the backend does not move it off the screen.\n\n"
        + "\n".join(f"  {s[:160]}" for s in hits))


def test_the_pipeline_split_is_stated_not_blurred():
    """Exactly two stages are quantum, and each says why.

    CLAUDE.md: 'Only two stages are quantum. Everything else is ordinary
    Python.' A panel that quietly relabels a third stage as quantum is the
    overclaim this card exists to prevent.
    """
    p = _plain_module()
    quantum = [s for s in p.PIPELINE["stages"] if s["kind"] == "quantum"]
    assert len(quantum) == 2, (
        f"{len(quantum)} stages are labelled quantum; the pipeline has two")
    for stage in quantum:
        assert stage.get("why_quantum"), (
            f"stage {stage['n']} claims to be quantum without saying why")
    assert {s["kind"] for s in p.PIPELINE["stages"]} == {"classical", "quantum"}


def test_the_pipeline_card_volunteers_the_loss():
    """The verdict must say the quantum arm did not win on accuracy.

    PITCH.md: 'Quantum did not win on accuracy, and we say so before we are
    asked.' A card explaining the quantum steps without that line is the
    single easiest place in this app to leave a judge with the wrong
    impression.
    """
    verdict = _plain_module().PIPELINE["verdict"].lower()
    assert "did not" in verdict and "accurate" in verdict, verdict
    # hardware_ptbxl.json now records a COMPLETED run (ibm_fez). The card may
    # say so -- it is true and worth saying -- but the claim it must never
    # leave behind is that the numbers came from it. The run had 8 unlabelled
    # recordings and produced no score.
    hardware = _plain_module().PIPELINE["hardware"].lower()
    assert "no number on this screen came from quantum hardware" in hardware, (
        "the card must deny that these numbers came off a device")
    assert "produced no score" in hardware, (
        "a completed hardware run is the single easiest thing on this screen "
        "to over-read; the card must say it yielded no score")


def test_the_progress_stages_agree_with_the_pipeline_card():
    """The run-progress stepper and the "which part is quantum" card must label
    the same steps the same way.

    backend/app/clinical.py's STAGES carries a `kind` per stage; plain.py's
    PIPELINE carries one per step. If a quantum step in one is classical in the
    other, the screen contradicts itself mid-demo.
    """
    clinical = ROOT / "backend" / "app" / "clinical.py"
    if not clinical.exists():
        pytest.skip("backend/ not present")
    src = clinical.read_text()
    block = re.search(r"STAGES = \[(.*?)\n\]", src, re.S)
    assert block, "clinical.py no longer defines STAGES as a list"
    kinds = re.findall(r'"(read_recording|extract_120_features|'
                       r'quantum_kernel_and_heads|calibrate_and_decide|'
                       r'occlusion)",\s*"(classical|quantum)"', block.group(1))
    assert kinds, "STAGES entries no longer carry a kind"
    stage_kind = dict(kinds)
    assert stage_kind.get("quantum_kernel_and_heads") == "quantum"
    assert stage_kind.get("extract_120_features") == "classical"
    # Exactly one streamed stage is quantum, matching CLAUDE.md's "only two
    # stages are quantum" -- marker selection is the other, and it is not a
    # per-recording step.
    assert sum(1 for v in stage_kind.values() if v == "quantum") == 1


def test_next_step_names_no_disease_and_recommends_no_test():
    """`_condition_next_steps` ranks the model's own condition heads. It must
    not read as a diagnosis or a test recommendation -- CLAUDE.md rule 5 and
    ml/tests/test_clinical_app.py both forbid that on this screen."""
    clinical = ROOT / "backend" / "app" / "clinical.py"
    if not clinical.exists():
        pytest.skip("backend/ not present")
    src = clinical.read_text()
    fn = re.search(r"def _condition_next_steps\(.*?\n(?=\ndef )", src, re.S)
    assert fn, "clinical.py no longer defines _condition_next_steps"
    # Past the docstring: it legitimately names the forbidden shapes in order
    # to forbid them. Also drop the "-quote-quote-" left by line-continued
    # string literals so a phrase split across two source lines still matches.
    after_doc = fn.group(0).split('"""')[-1]
    body = " ".join(after_doc.lower().replace('"', "").split())
    for banned in ("recommend a test", "order a test", "consistent with",
                   " early "):
        assert banned not in body, (
            f"_condition_next_steps says {banned!r}")
    assert "is a diagnosis" in body or "not a diagnosis" in body, (
        "the ranking must be framed as not a diagnosis")
    assert "where the model would have a clinician look" in body, (
        "the caveat framing the ranking as 'where to look', not 'what it is', "
        "must stay")


def test_model_comparison_marks_the_quantum_arm_as_not_best():
    """The ML-vs-QML panel must be able to say plainly that classical wins.

    PITCH.md: 'Quantum did not win on accuracy, and we say so before we are
    asked.' The function computes best_auroc_model; on arm C that is
    pca12_rbf_svm, and the note must not soften it."""
    clinical = ROOT / "backend" / "app" / "clinical.py"
    if not clinical.exists():
        pytest.skip("backend/ not present")
    src = clinical.read_text()
    fn = re.search(r"def model_comparison\(.*?\n(?=\ndef )", src, re.S)
    assert fn, "clinical.py no longer defines model_comparison"
    body = " ".join(fn.group(0).lower().replace('"', "").split())
    assert "best_auroc_model" in body
    assert "not the best on the board" in body, (
        "the served note must state the quantum arm is not top of the board")


def test_the_waveform_preview_scores_nothing_and_says_so():
    """/api/live/waveform must not become a second scoring path.

    It exists so a clinician can see the ECG before committing. If its note
    ever implied it produced a result, or it started loading the bundle, the
    'preview then confirm' guarantee would be gone.
    """
    infer = ROOT / "ml" / "src" / "infer_ptbxl.py"
    if not infer.exists():
        pytest.skip("ml/src not present")
    src = infer.read_text()
    fn = re.search(r"def waveform_json\(.*?\n(?=\ndef )", src, re.S)
    assert fn, "infer_ptbxl.py no longer defines waveform_json"
    body = fn.group(0)
    assert "Bundle()" not in body, (
        "waveform_json loads the model bundle; it must only read the recording")
    for banned in ("p_abnormal", "clinical_tier", "decision", "predict"):
        assert banned not in body, (
            f"waveform_json mentions {banned!r} -- it must not score")
    assert "not edited or subset before scoring" in body, (
        "the note must say the recording is scored whole -- the 'pick which "
        "leads to use' ask cannot be honoured without breaking the sealed panel")


def test_the_meaning_card_reports_the_lead_time_null():
    """The 'what it is not' panel must carry the negative result.

    Without it the card reads as a disclaimer. With it, it reads as a finding,
    which is what it is -- and it is the prepared answer to the question
    PITCH.md says will come back.
    """
    m = _plain_module().SCREENING_MEANING
    text = m["what_it_is_not"]
    assert "0.5643" in text and "0.6754" in text, (
        "the lead-time numbers are the evidence; without them this is an "
        "unsupported apology rather than a reported null")
    assert "age" in text.lower()


def test_occlusion_is_never_called_shap():
    text = PLAIN.read_text()
    assert "not SHAP" in text, (
        "plain.py must keep saying the deltas are not SHAP -- they are "
        "occlusion, they are not additive, and the distinction is one a "
        "domain judge will probe")
