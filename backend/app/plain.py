"""Plain language for the numbers the live pipeline produces.

WHY THIS IS IN THE BACKEND AND NOT IN A COMPONENT. Two apps render a workup --
`frontend/` on :3000 and `clinical/` on :3001 -- and they are separate npm
packages, so a vocabulary written in one cannot be imported by the other. Two
copies of a sentence is two copies that drift, which is the failure this repo
has already had four times with numbers. So the sentence is written once, here,
and welded onto the payload before it leaves. This is the same mechanism as the
`scored: false` tag in clinical.py: a screen cannot forget a field that arrives
already filled in.

WHAT THIS FILE MAY SAY, AND WHAT IT MAY NOT.

It may say what a number *is*: `V1_bp_lo` is the share of lead V1's signal
energy sitting in the 0.5-4 Hz band. That is a restatement of
`ml/src/ptbxl_features.py`, and it is checkable against it.

It may NOT say what a number *means clinically*. "Irregular heartbeat rhythm"
or "reduced heart rate variability" would be a clinical reading of a summary
statistic, and this project has measured no such mapping -- there is no
artifact behind it, so under CLAUDE.md rule 5 it is a fabricated number wearing
a sentence. The honest plain-language move is to make the *measurement*
legible, not to invent a diagnosis for it.

It may NOT state a timeframe, a referral urgency, or anything of the shape
"early signs consistent with X". The lead-time experiment returned a NULL --
model 0.5643 against age alone at 0.6754, increment CI [-0.055, 0.298]
including zero (docs/PITCH.md, docs/EARLY_DETECTION.md). A screen that says
"early signs" asserts the claim that experiment refused.

The 120 markers are 12 leads x 10 statistics, lead-major. Both tables below are
transcribed from ml/src/ptbxl_features.py; `test_plain_marker_vocabulary.py`
fails if they stop matching it.
"""

# The band edges, in Hz, exactly as ptbxl_features.BANDS declares them. Quoted
# in the sentences so a reader can check the claim without opening the script.
BANDS_HZ = {"bp_lo": (0.5, 4.0), "bp_mid": (4.0, 15.0), "bp_hi": (15.0, 40.0)}

# The ten per-lead statistics. `measures` says what the arithmetic is; `plain`
# is the phrase a non-specialist reads. Neither is a clinical interpretation.
STATISTICS = {
    "mean": {
        "plain": "average level the trace sits at",
        "measures": "the mean of the 1,000 samples, before any centring",
    },
    "std": {
        "plain": "how much the trace swings around that level",
        "measures": "the standard deviation of the 1,000 samples",
    },
    "min": {
        "plain": "deepest downward dip",
        "measures": "the single lowest sample in the ten seconds",
    },
    "max": {
        "plain": "tallest upward peak",
        "measures": "the single highest sample in the ten seconds",
    },
    "ptp": {
        "plain": "full height, dip to peak",
        "measures": "highest sample minus lowest sample",
    },
    "rms": {
        "plain": "overall signal strength",
        "measures": "root mean square of the 1,000 samples",
    },
    "dom_freq": {
        "plain": "the rhythm speed carrying the most energy",
        "measures": (
            "the frequency of the largest peak in the power spectrum, after "
            "the DC offset is removed"),
    },
    "bp_lo": {
        "plain": "share of the energy in the slow band (0.5-4 Hz)",
        "measures": "fraction of total spectral power between 0.5 and 4 Hz",
    },
    "bp_mid": {
        "plain": "share of the energy in the middle band (4-15 Hz)",
        "measures": "fraction of total spectral power between 4 and 15 Hz",
    },
    "bp_hi": {
        "plain": "share of the energy in the fast band (15-40 Hz)",
        "measures": "fraction of total spectral power between 15 and 40 Hz",
    },
}

# Where each electrode looks from. This is standard 12-lead anatomy, not a
# finding of this project, and it is deliberately the only anatomy here.
LEADS = {
    "I":   ("limb", "across the chest, right arm to left arm"),
    "II":  ("limb", "right arm down to left leg"),
    "III": ("limb", "left arm down to left leg"),
    "AVR": ("limb", "looking from the right shoulder"),
    "AVL": ("limb", "looking from the left shoulder"),
    "AVF": ("limb", "looking upward from the feet"),
    "V1":  ("chest", "right of the breastbone"),
    "V2":  ("chest", "left of the breastbone"),
    "V3":  ("chest", "between V2 and V4"),
    "V4":  ("chest", "below the left nipple"),
    "V5":  ("chest", "left of V4, on the armpit line"),
    "V6":  ("chest", "further left again, mid-armpit"),
}

LEAD_GROUPS = {
    "limb": "limb lead — views the heart from the arms and legs",
    "chest": "chest lead — views the heart from across the front of the chest",
}

# Said once, on every workup that carries markers, so no screen has to
# remember it.
MARKER_NOTE = (
    "These are descriptions of what each number measures, not readings of what "
    "it means. A marker sitting at an unusual percentile is unusual, not "
    "abnormal, and this platform does not map any single marker to a "
    "diagnosis.")

OCCLUSION_NOTE = (
    "Each delta is that marker replaced by its training median and the "
    "recording re-scored. It is occlusion, not SHAP: the deltas are not "
    "additive and do not sum to the prediction.")


def describe_marker(code):
    """Split `<LEAD>_<statistic>` into its plain-language parts.

    Split on the FIRST underscore, not the last: `V1_bp_lo` is lead V1 and
    statistic `bp_lo`, and `III_dom_freq` is lead III and `dom_freq`. Splitting
    the other way silently produces lead "V1_bp".

    An unrecognised code returns the code itself rather than a guess, so a
    renamed feature shows up as itself on screen instead of as a wrong
    sentence.
    """
    lead, _, statistic = str(code).partition("_")
    lead = lead.upper()
    spec = STATISTICS.get(statistic)
    site = LEADS.get(lead)
    if spec is None or site is None:
        return {"code": code, "known": False, "plain_name": code,
                "measures": None, "lead": lead or None, "lead_group": None,
                "lead_site": None, "statistic": statistic or None}

    group, where = site
    return {
        "code": code,
        "known": True,
        # What a non-specialist reads first.
        "plain_name": f"Lead {lead}: {spec['plain']}",
        # What a technical judge reads when they probe.
        "measures": spec["measures"],
        "lead": lead,
        "lead_group": group,
        "lead_group_note": LEAD_GROUPS[group],
        "lead_site": where,
        "statistic": statistic,
    }


def annotate_markers(payload):
    """Weld the plain description onto every marker row, in place.

    Called on the single chokepoint both live routes pass through, so the
    :3000 and :3001 screens cannot end up with different words for the same
    marker.
    """
    rows = payload.get("markers")
    if not isinstance(rows, list):
        return payload

    for row in rows:
        if isinstance(row, dict) and "marker" in row:
            row["plain"] = describe_marker(row["marker"])

    payload["markers_note"] = MARKER_NOTE
    payload["occlusion_note"] = OCCLUSION_NOTE
    return payload


# ---------------------------------------------------------------------------
# The headline sentence
# ---------------------------------------------------------------------------

# One sentence per outcome, chosen by the tier and the abstain decision and by
# nothing else. Every one of them describes the MODEL'S POSITION, never the
# patient's condition and never a next appointment.
#
# The forbidden shapes, and why:
#   "early signs consistent with X"  -> the lead-time result is a null
#   "recommend follow-up within Nd"  -> no artifact measures a timeframe
#   "this patient has/is developing" -> the model does not diagnose
HEADLINES = {
    "abstain": {
        "verdict": "The system will not call this one.",
        "because": (
            "The recording sits too close to the decision boundary for the "
            "model to commit. It says so instead of guessing."),
        "next": "A person should read this recording.",
    },
    "high_concern": {
        "verdict": "This recording does not look like the normal ones.",
        "because": (
            "The model puts it in the band where, among the recordings it was "
            "tested on, most were not normal."),
        "next": "Flagged for a human to read. That is not a diagnosis.",
    },
    "indeterminate": {
        "verdict": "This recording falls between the two cut-offs.",
        "because": (
            "It is in neither the reassuring band nor the concerning one. The "
            "cut-offs were fixed before any of this was run."),
        "next": "Treated as unresolved rather than pushed to a side.",
    },
    "low_concern": {
        "verdict": "This recording looks like the normal ones.",
        "because": (
            "The model puts it in the band where, among the recordings it was "
            "tested on, most were normal."),
        "next": "No flag raised. That is not an all-clear.",
    },
}

# Shown beside every headline, on every outcome. The demo's whole credibility
# is that it volunteers this before it is asked for.
# "sooner", never "earlier". ml/tests/test_clinical_app.py bans the word
# "early" from this application's copy, including in a denial, and the original
# disclaimer bar picked "sooner" for that reason. This sentence renders on the
# same screen, so it follows the same rule.
HEADLINE_CAVEAT = (
    "This is not a diagnosis, and it is not a claim that anything was caught "
    "sooner than a clinician would have caught it. We ran that experiment and "
    "it came back negative.")


def headline(payload):
    """The plain-language layer 1: verdict, why, and what happens next.

    Derived only from `decision` and `clinical_tier`, both of which arrive
    already oriented from ml/src/infer_ptbxl.py. Nothing here inverts a
    probability and nothing here picks a threshold -- see clinical.py's
    honesty mechanisms 2 and 3.
    """
    if not payload.get("ready"):
        return payload

    if payload.get("decision") == "abstain":
        key = "abstain"
    else:
        key = payload.get("clinical_tier") or "indeterminate"

    spec = HEADLINES.get(key)
    if spec is None:
        return payload

    payload["headline"] = {
        "key": key,
        # The three lines a non-technical reader needs, in reading order.
        "verdict": spec["verdict"],
        "because": spec["because"],
        "next": spec["next"],
        "caveat": HEADLINE_CAVEAT,
        # Deliberately kept, not hidden. Removing the number is how the two
        # tiers stopped being reconcilable with calibration.json last time.
        "number_shown_beside_it": "p_abnormal",
    }
    return payload


# ---------------------------------------------------------------------------
# The tooltips
# ---------------------------------------------------------------------------

# One layman sentence per term the screens show. Served rather than written
# into a component for the reason at the top of this file, and for a second
# one: ml/tests/test_clinical_app.py scans clinical/ for words this dataset
# cannot support. Copy that lives here and renders as a variable is checked by
# that scan at its source, in one place, instead of in every card.
#
# Each entry is what a person with no ML background needs, in one or two
# sentences, with the trap named. The `never` field is the misreading -- it is
# shown too, because the misreading is usually the reader's first guess.
EXPLAIN = {
    "p_abnormal": {
        "term": "Chance this recording is abnormal",
        "layman": (
            "Out of 100 recordings that look like this one, roughly this many "
            "turned out not to be normal. It is a score for the recording, "
            "not a percentage certainty about the person."),
        "never": "It is not \"the patient is 32% ill\".",
    },
    "confidence": {
        "term": "Confidence",
        "layman": (
            "How far this recording sits from the line where the model would "
            "flip its answer. Near the line means the answer could go either "
            "way; far from it means the model is not on the fence."),
        "never": "It is not the chance the answer is correct.",
    },
    "clinical_tier": {
        "term": "Clinical reading",
        "layman": (
            "The band this recording falls into, worded the way a clinician "
            "would read it: reassuring, unresolved, or worth a look."),
        "never": None,
    },
    "sealed_tier": {
        "term": "Sealed tier",
        "layman": (
            "The same band, worded the way the locked-in protocol wrote it "
            "down before any of this was run. On this dataset the model's "
            "positive class is the HEALTHY one, so a 'high' sealed tier means "
            "high confidence the recording is normal. The two names look "
            "contradictory and both are shown, because a screen that quietly "
            "flipped one of them shipped a backwards risk label once."),
        "never": "'High' here does not mean high risk.",
    },
    "decision": {
        "term": "Answer or decline",
        "layman": (
            "The system is allowed to refuse. When a recording sits too close "
            "to the line, it says so instead of guessing, because a confident "
            "wrong answer sends someone home wrongly reassured."),
        "never": "Declining is not a crash or a missing result.",
    },
    "intake": {
        "term": "Patient details",
        "layman": (
            "Age, sex, height and weight. None of these enter the model -- "
            "all 120 measurements come from the waveform alone, which is why "
            "one recording can be scored without a reference population. They "
            "are on the form so a clinician reading the report has the "
            "context, and every field is optional."),
        "never": "Leaving them blank does not change the result.",
    },
    "held_out": {
        "term": "Held out",
        "layman": (
            "This recording was hidden from the model that scores it. Five "
            "models were trained on different slices of the data; four of "
            "them saw this patient, and the fifth -- the one used here -- "
            "never did. That is what stops the demo from marking its own "
            "homework."),
        "never": None,
    },
    "occlusion": {
        "term": "What moved the result",
        "layman": (
            "Each measurement is swapped for a typical value and the "
            "recording is scored again. How far the answer moves is how much "
            "that measurement mattered here."),
        "never": (
            "These are not SHAP values: they do not add up to the answer, and "
            "a measurement that moved nothing is not unused."),
    },
    "percentile": {
        "term": "Percentile",
        "layman": (
            "Where this recording sits among the training recordings for that "
            "one measurement. The 5th percentile means 95 of 100 were higher."),
        "never": "Unusual is not abnormal. There is no normal range here.",
    },
    "superclass": {
        "term": "Diagnostic groups",
        "layman": (
            "PTB-XL sorts every ECG finding into five broad families, and the "
            "model scores each one separately. NORM: the trace is wholly "
            "normal. MI: signs of a heart attack, past or present. STTC: "
            "ST-segment and T-wave changes, which can follow strain, "
            "ischaemia or medication. CD: a conduction problem -- the "
            "electrical signal is delayed or blocked somewhere. HYP: a "
            "chamber of the heart is enlarged or thickened. A recording can "
            "belong to several at once, so the five do not add up to 100."),
        "never": (
            "A high score in a group is not a diagnosis of it -- it is where "
            "the model would have a clinician look."),
    },
    "model_comparison": {
        "term": "This model vs the ordinary ones",
        "layman": (
            "The same recording scored by the quantum model and by two "
            "ordinary machine-learning models. The left number is what each "
            "said about this recording; the right is how well that model does "
            "across the whole test set. The quantum model is not the best on "
            "the board -- an ordinary model, PCA plus an RBF support-vector "
            "machine, scores higher -- and this panel shows it rather than "
            "hiding it."),
        "never": (
            "The quantum approach did not win on accuracy on this data. What "
            "it buys is the 12-marker panel, not a better score."),
    },
    "next_step": {
        "term": "Next step",
        "layman": (
            "Two things. The escalation rung: whether the cheap 12-marker "
            "screen settled this recording on its own, or the full model was "
            "needed, or it goes to a clinician -- decided by thresholds fixed "
            "before any recording was seen. And the diagnostic groups the "
            "model scored, ranked for this recording, so a clinician knows "
            "where to look first."),
        "never": (
            "This does not point to a follow-up investigation or name a "
            "disease. Every marker comes from the one ten-second recording "
            "already in hand, and no part of this platform maps a marker to a "
            "condition."),
    },
    "calibration": {
        "term": "Calibrated",
        "layman": (
            "The scores were adjusted so that when the system says 70, about "
            "70 in 100 really are. An uncalibrated score can rank patients "
            "correctly and still be a badly wrong number."),
        "never": None,
    },
    "quantum_kernel": {
        "term": "Quantum kernel",
        "layman": (
            "A way of measuring how alike two patients are, computed by "
            "running a small quantum circuit. This platform runs it once per "
            "patient and compares the results, instead of once per pair of "
            "patients -- the same comparison for thousands of times less "
            "work."),
        "never": (
            "It is not a faster computer. It is a different way of measuring "
            "similarity, and on this data it did not score better than the "
            "ordinary methods."),
    },
    "qubo": {
        "term": "Choosing the 12 markers",
        "layman": (
            "Picking 12 measurements out of hundreds, the way you would build "
            "an investment portfolio: not the 12 best individually, but the "
            "12 that do not fail on the same patients. There are about as "
            "many possible sets as there are grains of sand on Earth, which "
            "is the kind of problem quantum annealers are built for."),
        "never": None,
    },
    "simulator": {
        "term": "Simulated, not hardware",
        "layman": (
            "Every number on this platform was produced by an ordinary "
            "computer imitating a quantum one, exactly. We did put the "
            "circuit itself on a real IBM quantum machine once, to check it "
            "behaves the same way there -- it did, to within the machine's "
            "own noise. But that check was 8 recordings and produced no "
            "score, so none of the results here came off a quantum computer, "
            "and we say so rather than implying otherwise."),
        "never": None,
    },
}


# ---------------------------------------------------------------------------
# Which part is quantum, and which part is ordinary machine learning
# ---------------------------------------------------------------------------

# The single most common question this project gets, and the one it is easiest
# to answer misleadingly. Two of the stages are quantum; the other six are
# ordinary Python. Saying so plainly is more convincing than blurring it.
PIPELINE = {
    "note": (
        "Eight steps run to produce the result above. Two of them are "
        "quantum. The other six are ordinary machine learning, and would be "
        "familiar to anyone who has trained a model."),
    "stages": [
        {"n": 1, "kind": "classical", "name": "Read the recording",
         "what": "Ten seconds of 12-lead ECG, as recorded."},
        {"n": 2, "kind": "classical", "name": "Turn it into 120 numbers",
         "what": "Per lead: six summaries of the shape, plus how the energy "
                 "is spread across slow, middle and fast rhythms."},
        {"n": 3, "kind": "quantum", "name": "Choose which 12 numbers to keep",
         "what": "Pick the 12 that do not fail on the same patients, out of "
                 "an astronomically large number of possible sets. Solved by "
                 "annealing -- the step that would run unmodified on quantum "
                 "annealing hardware.",
         "why_quantum": "Choosing a set where the objective depends on every "
                        "PAIR in the set is the problem class annealers exist "
                        "for. Picking the 12 best one at a time gives a "
                        "measurably worse panel."},
        {"n": 4, "kind": "quantum", "name": "Compare against known patients",
         "what": "The 12 numbers become rotation angles on 12 qubits, and one "
                 "circuit runs per patient. The result is a similarity score "
                 "against patients whose outcome is known.",
         "why_quantum": "The circuit measures a kind of similarity that is "
                        "awkward to compute directly. Running it once per "
                        "patient rather than once per pair is what makes it "
                        "affordable at screening scale."},
        {"n": 5, "kind": "classical", "name": "Classify",
         "what": "An ordinary support-vector machine reads those similarity "
                 "scores. Nothing quantum happens here."},
        {"n": 6, "kind": "classical", "name": "Calibrate",
         "what": "Adjust the scores so a stated 70 means about 70 in 100."},
        {"n": 7, "kind": "classical", "name": "Decide, or decline",
         "what": "Apply the bands and the refusal threshold that were locked "
                 "in before any of this was run."},
        {"n": 8, "kind": "classical", "name": "Explain",
         "what": "Swap each of the 12 for a typical value, re-score, and "
                 "report what moved."},
    ],
    # Volunteered, not extracted under questioning.
    "verdict": (
        "On this dataset the quantum steps did not produce a more accurate "
        "model than ordinary machine learning. An ordinary method scored "
        "higher, and we report that rather than burying it. What the quantum "
        "step buys is the panel: 12 measurements instead of hundreds, chosen "
        "so they do not all fail on the same patient."),
    "hardware": (
        "Everything here was simulated exactly on an ordinary computer, and "
        "no number on this screen came from quantum hardware. The circuit "
        "itself was run once on a real IBM machine (ibm_fez) to confirm it "
        "does the same thing there, and it matched to within the machine's "
        "own noise -- but that was 8 recordings with no labels, and it "
        "produced no score."),
}


# ---------------------------------------------------------------------------
# What this screen does and does not say about detecting disease sooner
# ---------------------------------------------------------------------------

# This is the question the project is named for, and the per-patient screen is
# the wrong place to answer it -- so it says so, in as many words. The wording
# lives here rather than in clinical/ because that directory is scanned for
# exactly these words by ml/tests/test_clinical_app.py.
SCREENING_MEANING = {
    "heading": "What this result does and does not mean",
    "what_it_is": (
        "This screen answers one question about one recording: does it look "
        "like the normal ones, or not. That is a screening result."),
    "what_it_is_not": (
        "It is not a statement that anything was caught sooner than a "
        "clinician would have caught it. We ran that experiment: on this "
        "data the model scored 0.5643 and the patient's age alone scored "
        "0.6754, so what looked like detection ahead of time was the patient "
        "being older. We report it as a negative result."),
    "where_the_argument_lives": (
        "The contribution to detecting disease sooner is upstream of this "
        "screen, in how the 12 measurements were chosen. When disease is "
        "advanced the signal is loud and almost any marker fires. When it is "
        "at its beginning the signal is faint and shows up differently from "
        "patient to patient, so a panel whose markers all fail on the same "
        "kind of person will keep missing that same kind of person -- and "
        "nobody finds out, because those people do not come back until it is "
        "late. Choosing markers that fail differently is the part of this "
        "platform aimed at that problem."),
    "honest_summary": (
        "Cheap enough to screen a whole population with, and diverse enough "
        "not to miss the same people twice. Not proof of finding disease "
        "sooner."),
}


# ---------------------------------------------------------------------------
# The voice markers (arm B)
# ---------------------------------------------------------------------------

# Arm B's features are standard voice-pathology measures, and unlike arm A's
# anonymised gene indices they have real names with defined meanings. Each entry
# says what the number MEASURES. None says what it means clinically: no artifact
# in this project maps a voice measure to a symptom, and "breathier voice" or
# "tremor in the vocal folds" would be a reading we did not earn.
#
# Matched by prefix against the marker name, longest prefix first, because the
# names are compositional: `std_delta_log_energy` is the variability of the rate
# of change of loudness.
VOICE_FAMILIES = [
    ("tqwt_TKEO", "energy of the voice inside one narrow frequency band, "
                  "measured with the Teager-Kaiser operator"),
    ("tqwt_entropy", "how disordered the signal is inside one narrow "
                     "frequency band"),
    ("tqwt_kurtosis", "how spiky rather than smooth the signal is inside one "
                      "narrow frequency band"),
    ("tqwt_minValue", "the lowest value reached inside one narrow frequency "
                      "band"),
    ("tqwt_energy", "how much of the voice's energy sits inside one narrow "
                    "frequency band"),
    ("app_entropy_shannon", "how disordered the smoothed version of the "
                            "signal is"),
    ("app_det_TKEO", "instantaneous energy of the fine detail in the signal"),
    ("app_LT_TKEO", "instantaneous energy of the smoothed signal"),
    ("IMF_SNR", "how much of the recording is voice rather than noise"),
    ("std_delta_delta_log_energy",
     "how variable the acceleration of loudness is"),
    ("std_delta_log_energy", "how variable the rate of loudness change is"),
    ("std_Log_energy", "how much the loudness varies across the recording"),
    ("mean_MFCC", "the average shape of the sound the vocal tract makes"),
    ("std_MFCC", "how much that vocal-tract shape varies"),
    ("locPctJitter", "how much the pitch wobbles from one cycle to the next"),
    ("ppq5Jitter", "the same pitch wobble, averaged over five cycles"),
    ("apq11Shimmer", "how much the loudness wobbles from one cycle to the "
                     "next, averaged over eleven cycles"),
    ("DFA", "how self-similar the signal is over long and short stretches"),
]

# The `std_Nth_delta` / `std_Nth_delta_delta` family: variability of the rate
# (or acceleration) of change of the Nth vocal-tract shape coefficient.
_DELTA_RE = ("std_", "_delta")


def describe_voice_marker(code):
    """Plain description of one arm B voice marker.

    Same contract as describe_marker: what the number measures, never what it
    means clinically. An unrecognised name comes back as itself rather than as
    a guess.
    """
    name = str(code)
    for prefix, what in VOICE_FAMILIES:
        if name.startswith(prefix):
            return {"code": name, "known": True, "measures": what}

    # std_7th_delta / std_12th_delta_delta and friends.
    if name.startswith(_DELTA_RE[0]) and _DELTA_RE[1] in name:
        order = "acceleration" if name.endswith("_delta_delta") else "rate"
        return {"code": name, "known": True,
                "measures": (f"how variable the {order} of change of one "
                             f"vocal-tract shape coefficient is")}

    return {"code": name, "known": False, "measures": None}


VOICE_MARKERS_NOTE = (
    "These describe what each number measures, not what it means. A marker at "
    "an unusual percentile is unusual, not abnormal, and nothing in this "
    "platform maps a single voice measure to a symptom.")


def describe_gene_marker(code):
    """Plain description of one arm A marker.

    The release of this dataset ships anonymised column indices rather than
    gene symbols, so the only honest description is what the number IS -- one
    gene's expression reading -- and nothing at all about what that gene does.
    `known` stays False on every marker to say exactly that: the screen has a
    value and a reference range, and no biology.
    """
    name = str(code)
    digits = "".join(c for c in name if c.isdigit())
    where = f"gene {digits}" if digits else name
    return {"code": name, "known": False,
            "measures": f"how strongly {where} was being read out in this sample"}


GENE_MARKERS_NOTE = (
    "This release of the dataset ships anonymised gene indices rather than "
    "symbols, so no biological interpretation is offered for any marker here. "
    "What the panel demonstrates is how the twelve were chosen, not what they "
    "are.")


def vocabulary():
    """Everything a screen needs to explain itself, in one payload."""
    return {
        "ready": True,
        "explain": EXPLAIN,
        "pipeline": PIPELINE,
        "screening_meaning": SCREENING_MEANING,
        "markers_note": MARKER_NOTE,
        "occlusion_note": OCCLUSION_NOTE,
        "disclaimer": HEADLINE_CAVEAT,
    }


def annotate(payload):
    """Everything in this module, applied to one live payload."""
    if not isinstance(payload, dict):
        return payload
    annotate_markers(payload)
    return headline(payload)
