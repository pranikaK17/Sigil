"""Every number we say out loud must still match the artifact it came from.

WHY THIS FILE EXISTS. Thirty-six markdown files, six people editing them, and
one day alone turned up four claims that had drifted away from the data:

  1. `README.md` said a validation run used IBM Quantum's free tier.
     `hardware.json` says `completed: false`. It had been "fixed" once already
     -- the sweep grepped the sentence used in LIMITATIONS.md and missed this
     phrasing.
  2. `~400x` for the kernel saving, which is really 480x on arm A and 4,000x
     on arm C. Two more copies of it were still live when this file was written.
  3. `PROGRESS.md` said arm B had no model scored. It had been scored for days.
  4. `DEFENCE.md` had us saying "we pre-registered" about arm C. Only arm A
     was pre-registered.

None of those were caught by review. Consistency at this scale needs a
mechanism, not diligence, so this file is the mechanism. It does two things:

  PART 1 -- binds each headline claim in `docs/PITCH.md` to the artifact that
  proves it, in both directions. If the artifact moves, the recompute fails.
  If someone edits the number in the doc, the substring check fails.

  PART 2 -- scans the repo for claims we have retired, so a dead claim cannot
  come back in a new file or a new wording.

HOW TO FIX A FAILURE. Never by loosening the test. If the artifact changed,
change `docs/PITCH.md` to match it and re-read every doc that references the
claim. If the doc is right and the artifact is stale, re-run the stage.

ADDING A CLAIM. Put it in the registry table in `docs/PITCH.md` with its
evidence file, then add a CLAIMS row here. A claim with no row here is a claim
nobody is checking.
"""

import json
import re
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
PITCH = ROOT / "docs" / "PITCH.md"
RESULTS = ROOT / "artifacts" / "results"
PANELS = ROOT / "artifacts" / "panels"
GRAMS = ROOT / "artifacts" / "grams"


# ---------------------------------------------------------------- helpers

def _json(path):
    if not path.exists():
        pytest.skip(f"{path.relative_to(ROOT)} not built yet")
    with open(path) as fh:
        return json.load(fh)


def _npz(path):
    if not path.exists():
        pytest.skip(f"{path.relative_to(ROOT)} not built yet")
    return np.load(path, allow_pickle=True)


def _panel(summary_name):
    """Mean panel overlap and mean naive-top-12 overlap, over the five folds.

    `mean_pairwise_overlap` is the share of test patients that ALL twelve
    markers get wrong together. Lower is better: it is the "they fail on the
    same person" number, which is the whole argument of link 2.
    """
    d = _json(PANELS / summary_name)
    ours = [f["mean_pairwise_overlap"] for f in d["folds"]]
    naive = [f["naive_top12_mean_overlap"] for f in d["folds"]]
    return d, float(np.mean(ours)), float(np.mean(naive))


def _diversity_gain(summary_name):
    _, ours, naive = _panel(summary_name)
    return naive / ours


def _arm(robustness, code):
    for a in robustness["arms"]:
        if a["arm"] == code:
            return a
    pytest.fail(f"robustness.json has no arm {code}")


def _sweep_at(arm_block, prevalence):
    for row in arm_block["prevalence_sweep"]["sweep"]:
        if abs(row["prevalence"] - prevalence) < 1e-12:
            return row
    pytest.fail(f"no prevalence {prevalence} in arm {arm_block['arm']}'s sweep")


def _model(metrics_name, model_name):
    d = _json(RESULTS / metrics_name)
    for m in d["models"]:
        if m["name"] == model_name:
            return m
    pytest.fail(f"{metrics_name} has no model {model_name}")


# ------------------------------------------------- PART 1: the registry
#
# id            short name, used in the test id so a failure names the claim
# says          the exact string docs/PITCH.md must still contain
# value         recomputes the number from the artifact
# expect, tol   what the doc says, and how close the artifact must be
#
# `tol` is the rounding the doc uses, not a fudge factor. A claim quoted to
# three decimals gets 5e-4; one quoted as "3.4x" gets 0.05.

CLAIMS = [
    # ---- link 1: a cheap test
    dict(id="panel_size_arm_a", says="12 markers from 20,531",
         value=lambda: _json(PANELS / "fold_0.json")["n_selected"], expect=12, tol=0),
    dict(id="candidate_pool_arm_a", says="12 markers from 20,531",
         value=lambda: _json(PANELS / "fold_0.json")["n_input"], expect=20531, tol=0),
    dict(id="candidate_pool_arm_c", says="12 from 120",
         value=lambda: _json(PANELS / "ptbxl_fold_0.json")["n_input"], expect=120, tol=0),

    # ---- link 2: the panel must not fail together. Say the arm, always.
    dict(id="diversity_gain_arm_a", says="3.4x",
         value=lambda: _diversity_gain("panel_summary.json"), expect=3.4, tol=0.05),
    dict(id="diversity_gain_arm_c", says="1.5x",
         value=lambda: _diversity_gain("ptbxl_panel_summary.json"), expect=1.5, tol=0.05),
    dict(id="diversity_gain_arm_b", says="1.2x",
         value=lambda: _diversity_gain("parkinsons_panel_summary.json"), expect=1.2, tol=0.05),

    # ---- link 3: one circuit per patient. The pairwise count is the number
    # of (patient, training patient) pairs, which is what the naive kernel
    # would actually evaluate -- not a guess.
    dict(id="circuit_evals_arm_a", says="801 vs 384,480",
         value=lambda: int(_npz(GRAMS / "fold_0" / "pqk.npz")["n_circuit_evaluations"]),
         expect=801, tol=0),
    dict(id="circuit_evals_pairwise_arm_a", says="801 vs 384,480",
         value=lambda: _pairwise("fold_0"), expect=384480, tol=0),
    dict(id="circuit_evals_arm_c", says="12,722 vs 50,888,000",
         value=lambda: int(_npz(GRAMS / "ptbxl_fold_0" / "pqk.npz")["n_circuit_evaluations"]),
         expect=12722, tol=0),
    dict(id="circuit_evals_pairwise_arm_c", says="12,722 vs 50,888,000",
         value=lambda: _pairwise("ptbxl_fold_0"), expect=50888000, tol=0),
    dict(id="saving_arm_a", says="480x", value=lambda: _saving("fold_0"), expect=480, tol=1),
    dict(id="saving_arm_c", says="4,000x",
         value=lambda: _saving("ptbxl_fold_0"), expect=4000, tol=1),

    # ---- link 4: knowing when to shut up, and what screening actually yields
    # ---- the QPU-scored experiment. A real AUROC from measured features,
    # bound tightly because it is the most quotable and most over-readable
    # number in the repository.
    dict(id="hw_score_backend", says="ibm_marrakesh",
         value=lambda: _json(RESULTS / "hardware_score_ptbxl.json")["backend"],
         expect="ibm_marrakesh", tol=None),
    dict(id="hw_score_n", says="83 patients",
         value=lambda: _json(RESULTS / "hardware_score_ptbxl.json")["n_patients"],
         expect=83, tol=0),
    dict(id="hw_score_auroc", says="0.8253",
         value=lambda: _json(RESULTS / "hardware_score_ptbxl.json")["auroc_hardware"],
         expect=0.8253, tol=0.0002),
    dict(id="hw_score_auroc_sim", says="0.8286",
         value=lambda: _json(RESULTS / "hardware_score_ptbxl.json")["auroc_simulated_same_rows"],
         expect=0.8286, tol=0.0002),
    dict(id="hw_score_prob_diff", says="0.0175",
         value=lambda: _json(RESULTS / "hardware_score_ptbxl.json")["mean_abs_probability_difference"],
         expect=0.0175, tol=0.0002),
    # The training kernel must stay simulated. If it ever isn't, the claim
    # this row guards has changed into a much bigger one.
    dict(id="hw_score_training_is_simulated", says="simulated training kernel",
         value=lambda: "simulated" in _json(
             RESULTS / "hardware_score_ptbxl.json")["training_projections"].lower(),
         expect=True, tol=None),

    # ---- the hardware validation. Narrow claim, bound to the job record.
    # If someone re-runs the QPU check and the agreement degrades, the claim
    # in LIMITATIONS.md and PITCH.md has to move with it -- that is what
    # these rows enforce.
    dict(id="hardware_backend", says="ibm_fez",
         value=lambda: _json(RESULTS / "hardware_ptbxl.json")["backend"],
         expect="ibm_fez", tol=None),
    dict(id="hardware_completed", says="Circuit validated on a real QPU",
         value=lambda: _json(RESULTS / "hardware_ptbxl.json")["completed"],
         expect=True, tol=None),
    dict(id="hardware_job_id", says="dafoa4d1ierc738nkpfg",
         value=lambda: _json(RESULTS / "hardware_ptbxl.json")["job_id"],
         expect="dafoa4d1ierc738nkpfg", tol=None),
    dict(id="hardware_n_patients", says="8 recordings",
         value=lambda: _json(RESULTS / "hardware_ptbxl.json")["n_patients"],
         expect=8, tol=0),
    dict(id="hardware_mean_diff", says="0.0153",
         value=lambda: _json(RESULTS / "hardware_ptbxl.json")["mean_abs_difference"],
         expect=0.0153, tol=0.0002),
    dict(id="hardware_shot_noise", says="0.0156",
         value=lambda: _json(RESULTS / "hardware_ptbxl.json")["shot_noise"],
         expect=0.015625, tol=1e-9),
    dict(id="hardware_within_3_sigma", says="93.8% within 3x shot noise",
         value=lambda: _json(RESULTS / "hardware_ptbxl.json")["fraction_within_3_shot_noise"],
         expect=0.938, tol=0.001),
    # The run must never acquire labels or a score. If either appears, the
    # claim has quietly become a performance claim.
    dict(id="hardware_is_not_a_score", says="not any metric",
         value=lambda: any(k in _json(RESULTS / "hardware_ptbxl.json")
                           for k in ("auroc", "accuracy", "labels", "y_true")),
         expect=False, tol=None),

    dict(id="abstention_target", says="0.90 coverage",
         value=lambda: _json(RESULTS / "abstention.json")["sealed_target"],
         expect=0.90, tol=1e-9),
    dict(id="screening_ppv_arm_c", says="PPV 0.069",
         value=lambda: _sweep_at(_arm(_json(RESULTS / "robustness.json"), "C"), 0.01)["ppv"],
         expect=0.069, tol=5e-4),
    dict(id="screened_per_case_arm_c", says="14.4 screened",
         value=lambda: _sweep_at(_arm(_json(RESULTS / "robustness.json"), "C"),
                                 0.01)["screened_per_true_case"],
         expect=14.4, tol=0.05),

    # ---- link 5: trustworthy
    dict(id="permuted_auroc_arm_a", says="0.523 / 0.426 / 0.489",
         value=lambda: _arm(_json(RESULTS / "robustness.json"),
                            "A")["label_permutation"]["permuted_auroc"],
         expect=0.523, tol=5e-4),
    dict(id="permuted_auroc_arm_b", says="0.523 / 0.426 / 0.489",
         value=lambda: _arm(_json(RESULTS / "robustness.json"),
                            "B")["label_permutation"]["permuted_auroc"],
         expect=0.426, tol=5e-4),
    dict(id="permuted_auroc_arm_c", says="0.523 / 0.426 / 0.489",
         value=lambda: _arm(_json(RESULTS / "robustness.json"),
                            "C")["label_permutation"]["permuted_auroc"],
         expect=0.489, tol=5e-4),

    # ---- the demo. Stored counts over stored orderings; test_cohort.py
    # re-derives them from the patient rows, so a row here that passes means
    # the doc, the summary and the patients all agree.
    dict(id="demo_cohort_size", says="200 held-out patients",
         value=lambda: _cohort()["n_patients"], expect=200, tol=0),
    dict(id="demo_cohort_prevalence", says="sealed 0.20",
         value=lambda: _cohort()["cohort_construction"]["prevalence"],
         expect=0.20, tol=1e-9),
    dict(id="reveal_platform", says="platform 12 · age alone 8 · random 4",
         value=lambda: _cohort()["reveal_at_capacity"]["platform"],
         expect=12, tol=0),
    dict(id="reveal_age", says="platform 12 · age alone 8 · random 4",
         value=lambda: _cohort()["reveal_at_capacity"]["age_alone"],
         expect=8, tol=0),
    dict(id="reveal_random", says="platform 12 · age alone 8 · random 4",
         value=lambda: _cohort()["reveal_at_capacity"]["random"],
         expect=4, tol=0),

    # ---- early detection. Secondary and unsealed; the age control and the
    # null are as much a claim as the positive result, so both get a row.
    dict(id="staging_rbf_svm", says="`rbf_svm` **0.6459**",
         value=lambda: _early_model("rbf_svm"), expect=0.6459, tol=5e-4),
    dict(id="staging_age_control", says="age control at **0.4884** (chance)",
         value=lambda: _early_model("age_only"), expect=0.4884, tol=5e-4),
    dict(id="staging_best", says="`logistic_regression` **0.7445**",
         value=lambda: _early_model("logistic_regression"), expect=0.7445, tol=5e-4),
    dict(id="staging_quantum", says="quantum 0.6443",
         value=lambda: _early_model("quantum_svm_trained"), expect=0.6443, tol=5e-4),
    dict(id="lead_time_model", says="model 0.5643",
         value=lambda: _early()["lead_time"]["model"]["auroc"],
         expect=0.5643, tol=5e-4),
    dict(id="lead_time_age", says="age alone **0.6754**",
         value=lambda: _early()["lead_time"]["age_only"]["auroc"],
         expect=0.6754, tol=5e-4),

    # ---- the number we volunteer before we are asked
    dict(id="best_classical_arm_c", says="0.8314",
         value=lambda: _model("metrics_ptbxl.json", "pca12_rbf_svm")["auroc"],
         expect=0.8314, tol=5e-5),
    dict(id="quantum_arm_c", says="0.8089",
         value=lambda: _model("metrics_ptbxl.json", "quantum_svm_trained")["auroc"],
         expect=0.8089, tol=5e-5),
]


def _early():
    return _json(RESULTS / "early_detection.json")


def _early_model(name):
    for m in _early()["staging"]["models"]:
        if m["name"] == name:
            return m["mean_auroc_across_folds"]
    pytest.fail(f"early_detection.json has no staging model {name}")


def _cohort():
    return _json(ROOT / "artifacts" / "cohort" / "ptbxl_screening.json")


def _pairwise(gram_dir):
    """Circuit evaluations the naive fidelity kernel would need.

    Every patient scored against every training patient, which is the pairing
    the projected kernel avoids by encoding each patient once.
    """
    z = _npz(GRAMS / gram_dir / "pqk.npz")
    n_train = int(z["K_tr"].shape[0])
    return int(z["n_circuit_evaluations"]) * n_train


def _saving(gram_dir):
    z = _npz(GRAMS / gram_dir / "pqk.npz")
    return _pairwise(gram_dir) / int(z["n_circuit_evaluations"])


@pytest.mark.parametrize("claim", CLAIMS, ids=[c["id"] for c in CLAIMS])
def test_registry_number_still_matches_its_artifact(claim):
    # tol=None marks a claim whose value is not a number -- a backend name, a
    # job ID, a boolean. Those are checked for exact equality; there is no
    # such thing as a job ID that is close enough.
    if claim["tol"] is None:
        actual, expect = claim["value"](), claim["expect"]
        assert actual == expect, (
            f"docs/PITCH.md claims {expect!r} for '{claim['id']}' but the "
            f"artifact now says {actual!r}.")
        return

    actual = float(claim["value"]())
    expect = float(claim["expect"])
    assert abs(actual - expect) <= claim["tol"], (
        f"docs/PITCH.md claims {expect} for '{claim['id']}' but the artifact "
        f"now says {actual}. Do not widen the tolerance. Either the stage was "
        f"re-run and PITCH.md must be updated, or the artifact is stale and "
        f"the stage must be re-run.")


@pytest.mark.parametrize("claim", CLAIMS, ids=[c["id"] for c in CLAIMS])
def test_pitch_still_states_the_number(claim):
    text = PITCH.read_text()
    assert claim["says"] in text, (
        f"docs/PITCH.md no longer contains '{claim['says']}' for "
        f"'{claim['id']}'. PITCH.md is the single source of truth: if the "
        f"claim changed, change it here and in this test together.")


def test_the_seal_hash_in_the_pitch_is_the_recorded_seal():
    sealed = _json(RESULTS / "seal.json")["hash"]
    prefix = re.search(r"`([0-9a-f]{8,})…", PITCH.read_text())
    assert prefix, "docs/PITCH.md no longer quotes a seal hash prefix"
    assert sealed.startswith(prefix.group(1)), (
        f"docs/PITCH.md quotes seal {prefix.group(1)}… but seal.json holds "
        f"{sealed[:12]}…. commitment/ must not change after sealing.")


def test_the_replay_tolerance_backs_the_demo_claim():
    """PITCH.md says the demo reproduces the pipeline to 6.35e-08.

    That figure is printed by a run, not stored, so what is pinned here is the
    assertion behind it: the test must still fail at a tolerance no looser
    than the quoted number's order of magnitude. Loosening PROB_TOL would let
    the claim survive a demo that had drifted.
    """
    src = (ROOT / "ml" / "tests" / "test_live_inference.py").read_text()
    m = re.search(r"^PROB_TOL\s*=\s*([0-9.e-]+)", src, re.M)
    assert m, "test_live_inference.py no longer defines PROB_TOL"
    assert float(m.group(1)) <= 1e-6, (
        "PROB_TOL has been loosened. The 6.35e-08 replay claim in PITCH.md "
        "rests on this assertion being tight.")


@pytest.mark.parametrize("arm,metrics", [("A", "metrics.json"),
                                         ("B", "metrics_parkinsons.json"),
                                         ("C", "metrics_ptbxl.json")])
def test_quantum_is_not_the_best_model_on_any_arm(arm, metrics):
    """The say/don't-say table forbids "quantum is more accurate".

    If that ever became true we would want to know deliberately, not discover
    it on a slide. This test failing is good news that needs a doc change.

    Parameterised over ALL THREE arms, not just arm C. Every screen carries a
    global arm switcher, so "a classical model leads" is a sentence served over
    all three -- the same reasoning that made "Pre-registered verdict" a bug on
    arms B and C. Arm C alone was the original coverage and it was too narrow.
    """
    d = _json(RESULTS / metrics)
    best = max(d["models"], key=lambda m: m["auroc"])
    assert not best["name"].startswith("quantum"), (
        f"{best['name']} now leads arm {arm} at {best['auroc']:.4f}. PITCH.md, "
        f"docs/verdict.md and the defence script all assume a classical model "
        f"leads. Update them deliberately.")


@pytest.mark.parametrize("arm,metrics", [("B", "metrics_parkinsons.json"),
                                         ("C", "metrics_ptbxl.json")])
def test_where_the_sealed_rule_fires_the_ranking_is_reported_with_it(arm, metrics):
    """The sealed rule names ONE comparator, and it fires on two arms.

    Passing it is not the same as being the best model. On both arms where it
    fires, the best classical model beats the quantum arm by a margin whose
    interval EXCLUDES ZERO -- so the honest sentence is "classical won and we
    can prove it", not "quantum nearly won".

    This test pins that pairing: if an arm's sealed verdict is
    quantum_advantage, then best_classical_context must still record a
    classical model ahead. If that ever stops being true it is a real result
    and PITCH.md, verdict.md and DEMO_SCRIPT.md all have to change on purpose.
    """
    d = _json(RESULTS / metrics)
    pc = d["primary_comparison"]
    if pc.get("verdict") != "quantum_advantage":
        pytest.skip(f"sealed rule does not fire on arm {arm}")

    ctx = d["best_classical_context"]
    assert ctx["beats_quantum"] is True, (
        f"arm {arm}: the sealed rule fires AND no classical model leads. That "
        f"is a genuine advantage claim and it may not be shipped until "
        f"PITCH.md, docs/verdict.md and docs/DEMO_SCRIPT.md are rewritten "
        f"deliberately.")

    gap = ctx["quantum_minus_best_classical"]
    assert gap["delta_hi"] < 0, (
        f"arm {arm}: the quantum-minus-best-classical interval "
        f"[{gap['delta_lo']:.4f}, {gap['delta_hi']:.4f}] no longer excludes "
        f"zero, so PITCH.md may no longer say classical wins significantly "
        f"on this arm.")


def test_pitch_carries_the_sealed_result_for_every_arm_it_fires_on():
    """A sealed pass with no registry row is a result nobody rehearsed.

    Arm B's sealed rule fired for a day with the registry mentioning only
    arm C, while the scoreboard's global arm switcher served arm B's numbers
    to anyone who clicked. Found during the all-arms verification.
    """
    pitch = PITCH.read_text()
    missing = []
    for arm, metrics in [("B", "metrics_parkinsons.json"),
                         ("C", "metrics_ptbxl.json")]:
        d = _json(RESULTS / metrics)
        if d["primary_comparison"].get("verdict") != "quantum_advantage":
            continue
        delta = d["primary_comparison"]["delta_auroc"]
        if f"{delta:+.4f}".lstrip("+") not in pitch.replace("−", "-"):
            missing.append(f"arm {arm} (+{delta:.4f})")
    assert not missing, (
        f"the sealed rule fires on {missing} but PITCH.md's registry does not "
        f"carry the number. Add a row with its ranking context -- the sealed "
        f"result and the ranking are never reported apart.")


def test_the_arm_a_seal_covers_only_arm_a():
    """Arms B and C are recorded post-hoc and are hashed separately.

    Merging the addendum into commitment/ would break arm A's hash and launder
    a record into the credibility of a pre-registration. seal.py globs all of
    commitment/, so a stray file there is enough to do it.
    """
    files = _json(RESULTS / "seal.json")["files"]
    assert sorted(files) == [
        "commitment/fold_manifest.json",
        "commitment/protocol.yaml",
    ], (f"commitment/ now seals {files}. Nothing may be added to commitment/ "
        f"after Day 1 -- the arms addendum lives in commitment_addendum/ and "
        f"is hashed with `seal.py --addendum`.")


# --------------------------------------------- PART 2: retired claims
#
# Files that RECORD what was wrong, by design. Rule 8 requires the work log to
# say what broke, so scanning it for the broken claim finds only the record of
# the fix. Everything else in the repo is scanned.

HISTORICAL_RECORDS = {
    "documentation.md",     # the work log; rule 8 requires it to name the bug
    "PROGRESS_V2.md",       # "numbers seen, as they land" quotes the old value
    "Core-build-plain.md",  # the original day-by-day plan, annotated as history
}

SCANNED_SUFFIXES = {".md", ".py", ".ts", ".tsx", ".ipynb"}
SKIP_DIRS = {"node_modules", "venv", ".next", "__pycache__", ".git",
             "artifacts", "data", ".pytest_cache"}

# A block is exempt if it contains any of these. The unit is the paragraph,
# not the line, because the sentence that retires a claim is almost always a
# line or two away from the quotation of it. Each rule may add its own
# exemptions in `unless`, for wordings that are legitimate only for that claim.
NEGATIONS = (
    # "never write" / "must never" / "no card says" are how the slide-deck
    # briefs (ppt.md, ppt_one_prompt.md) phrase a prohibition. Same shape as
    # "never say"; missed only because those files address a slide generator
    # rather than a speaker.
    "never say", "never write", "must never", "no card says",
    "do not say", "must not", "may not", "not completed",
    "did not", "we did not", "was attempted", "attempted and", "no job",
    "completed: false", "previously", "no longer", "is gone", "used to",
    "kept as history", "false", "corrects", "claims we may not",
)

RETIRED = [
    dict(
        id="hardware_produced_the_results",
        # THIS RULE CHANGED ON 2026-09-08, AND THE REASON MATTERS.
        #
        # It used to forbid claiming a hardware run at all, because there had
        # never been one. There has now: ibm_fez, job dafoa4d1ierc738nkpfg,
        # 8 arm C recordings. So "we validated the circuit on real hardware"
        # is TRUE and must not be flagged.
        #
        # What is still false is the upgrade of that sentence -- that the
        # RESULTS came from hardware. They did not. Every AUROC on every arm
        # is an exact statevector simulation, and the QPU run has no labels
        # and 8 patients. That is the claim this rule now guards, because it
        # is the one a tired presenter will drift into at minute seven.
        pattern=re.compile(
            r"(results|metrics|AUROC|numbers|benchmarks?|scores?|"
            r"pipeline|model)[^.\n]{0,80}"
            r"(on|using|from) (real |actual )?(quantum |IBM )+hardware"
            r"|(?<!not )(?<!never )(trained|scored|evaluated|benchmarked)"
            r"[^.\n]{0,40}on (real |actual )?(quantum|IBM)[^.\n]{0,20}hardware"
            r"|quantum hardware[^.\n]{0,40}(produced|generated)"
            r"[^.\n]{0,30}(results|numbers|metrics)",
            re.I),
        why="The QPU run validated the ENCODING on 8 unlabelled recordings "
            "(hardware_ptbxl.json). No reported metric on any arm has ever "
            "touched hardware. Say 'the circuit was validated on hardware', "
            "never 'the results were produced on hardware'.",
        # The defence script and LIMITATIONS.md both have to state the
        # distinction, which means quoting the wrong half to deny it.
        unless=("did you run", "will you run", "never say", "is false",
                "not merged", "no reported metric"),
    ),
    dict(
        id="four_hundred_x",
        pattern=re.compile(r"[~≈]?\s*400\s*[x×]", re.I),
        why="The kernel saving is 480x on arm A (801 vs 384,480) and 4,000x "
            "on arm C (12,722 vs 50,888,000). There is no single figure; "
            "quote it with its arm.",
    ),
    dict(
        id="arm_b_unscored",
        # Widened 2026-09-07. The original two patterns missed "Arm B has no
        # model scored", which sat in the teammate notebook for a day after
        # arm B was scored -- in the same file that now prints arm B's
        # scoreboard two sections later. Match the CLAIM, not one phrasing of
        # it: "no model(s) scored", "has no metrics", "there is no
        # metrics_parkinsons.json".
        pattern=re.compile(
            r"no model has been scored"
            r"|arm B[^.\n]{0,60}not (yet )?been scored"
            r"|arm B[^.\n]{0,40}(has |have )?no models? scored"
            r"|no models? (is |are |has been |have been )?scored[^.\n]{0,30}arm B"
            r"|(there is |there's )no `?metrics_parkinsons\.json`?",
            re.I),
        why="Arm B was fully scored on 2026-09-06; metrics_parkinsons.json "
            "holds the same line-up as arms A and C, and the sealed rule "
            "FIRES on it. Say so, with its ranking (4 of 8).",
    ),
    dict(
        id="we_pre_registered",
        pattern=re.compile(r"we pre-?registered"
                           r"|(results|comparison)s? (we|were|was) pre-?registered",
                           re.I),
        why="Only arm A was pre-registered. Arms B and C are a post-hoc "
            "record in commitment_addendum/. Say 'the test the protocol "
            "names', or name arm A explicitly.",
        # Naming arm A is exactly the correction, so a block that names it is
        # making the right claim, not the retired one.
        unless=("arm a",),
    ),
]


def _scan_targets():
    for path in ROOT.rglob("*"):
        if path.suffix not in SCANNED_SUFFIXES or not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.relative_to(ROOT).parts):
            continue
        if path.relative_to(ROOT).as_posix() in HISTORICAL_RECORDS:
            continue
        if path.name == "test_claims_consistency.py":
            continue          # this file necessarily quotes every dead claim
        yield path


def _readable(path):
    """The prose of a file, as paragraphs a rule can be matched against.

    Notebooks are JSON, so reading them raw gives one enormous line of escaped
    text: paragraph splitting collapses, and the NEGATIONS exemption -- which
    works because the sentence retiring a claim is a line or two away -- stops
    working entirely. So a notebook is flattened to its cell sources first.

    The notebook is scanned because it is a claims surface like any other, and
    a more dangerous one than most: it is what five teammates rehearse from.
    It was excluded until 2026-09-07, and in that gap it went on saying
    arm C's result was "pre-registered" for a full day after that exact
    sentence had been corrected in docs/DEFENCE.md and on every screen.
    Same lesson as the ~400x escape -- a claim in code comments and UI copy is
    still a claim, and so is a claim in a notebook.
    """
    text = path.read_text(errors="ignore")
    if path.suffix != ".ipynb":
        return text
    try:
        nb = json.loads(text)
    except json.JSONDecodeError:
        return text                      # malformed: scan it raw rather than skip
    return "\n\n".join("".join(c.get("source", [])) for c in nb.get("cells", []))


def _blocks(text):
    """Paragraphs, with the line number the paragraph starts on."""
    line_no = 1
    for block in text.split("\n\n"):
        yield line_no, block
        line_no += block.count("\n") + 2


def test_the_scan_reaches_the_clinical_app():
    """clinical/ is a claims surface, and an implicitly-covered one.

    It is scanned today only because _scan_targets() walks the whole
    repository. That is exactly how the notebook was covered right up until it
    was not -- one entry in SKIP_DIRS or one suffix left off the list and the
    app that puts a probability next to a patient stops being checked. So the
    coverage is asserted rather than assumed.
    """
    clinical = ROOT / "clinical"
    if not clinical.exists():
        pytest.skip("clinical/ has not been created yet")

    scanned = {p.relative_to(ROOT).as_posix() for p in _scan_targets()}
    app = {p.relative_to(ROOT).as_posix()
           for p in clinical.rglob("*")
           if p.is_file() and p.suffix in SCANNED_SUFFIXES
           and "node_modules" not in p.parts and ".next" not in p.parts}

    missed = sorted(app - scanned)
    assert not missed, (
        "these clinical app files are not reaching the retired-claim scan:\n  "
        + "\n  ".join(missed))
    assert any(p.startswith("clinical/") for p in scanned)


@pytest.mark.parametrize("rule", RETIRED, ids=[r["id"] for r in RETIRED])
def test_a_retired_claim_has_not_come_back(rule):
    hits = []
    for path in _scan_targets():
        text = _readable(path)
        if not rule["pattern"].search(text):
            continue
        for start, block in _blocks(text):
            if not rule["pattern"].search(block):
                continue
            low = block.lower()
            if any(n in low for n in NEGATIONS + rule.get("unless", ())):
                continue      # the block retires the claim rather than making it
            rel = path.relative_to(ROOT).as_posix()
            hits.append(f"  {rel}:{start}\n    " + block.strip()[:200])

    assert not hits, (
        f"Retired claim '{rule['id']}' is live again in "
        f"{len(hits)} place(s).\n\n{rule['why']}\n\n" + "\n".join(hits))


# ------------------------------------------- PART 3: the frontend surfaces
#
# Every screen carries a global arm switcher, so a sentence that is true on
# arm A is served on arms B and C too. That is how "Pre-registered verdict"
# ended up over arm C's numbers.

FRONTEND = ROOT / "frontend" / "app"


def _screens():
    if not FRONTEND.exists():
        pytest.skip("frontend/ not present")
    return sorted(FRONTEND.rglob("page.tsx"))


def test_pre_registration_labels_are_conditional_on_arm_a():
    offenders = []
    for path in _screens():
        text = path.read_text()
        if not re.search(r"pre-?registered", text, re.I):
            continue
        # The label is allowed only where the code branches on the arm.
        if 'arm === "A"' not in text:
            offenders.append(path.relative_to(ROOT).as_posix())
    assert not offenders, (
        f"{offenders} say 'pre-registered' unconditionally. Every screen has a "
        f"global arm switcher, so that sentence is served over arms B and C, "
        f"whose protocol was recorded after their results. Branch on "
        f'arm === "A" or reword.')


def test_every_screen_declares_its_chain_link():
    """The badge is the mechanism that makes eleven reports read as one argument.

    A screen without one is a screen a judge cannot place. The home page is
    the exception: it *is* the chain.
    """
    missing = []
    for path in _screens():
        rel = path.relative_to(FRONTEND).as_posix()
        if rel == "page.tsx":
            continue
        if "<LinkBadge" not in path.read_text():
            missing.append(rel)
    assert not missing, (
        f"screens with no chain link: {missing}. Add "
        f"<LinkBadge n={{...}} /> under <PageHead>; the chain is defined in "
        f"frontend/components/LinkBadge.tsx and worded in docs/PITCH.md.")


def test_the_frontend_loads_nothing_from_the_network():
    """The demo runs with the WiFi off, and that has to stay true.

    A CDN script tag or a Google Fonts import is invisible on a developer's
    machine and fatal in a hall with no network. docs/FRONTEND.md mandates
    offline; this makes it mechanical. localhost is the API, which is the one
    thing that is meant to be there.
    """
    frontend = ROOT / "frontend"
    if not frontend.exists():
        pytest.skip("frontend/ not present")

    offenders = []
    for path in sorted(frontend.rglob("*")):
        if path.is_dir() or "node_modules" in path.parts or ".next" in path.parts:
            continue
        if path.suffix not in (".ts", ".tsx", ".css", ".js", ".jsx"):
            continue
        for line in path.read_text(errors="ignore").splitlines():
            # A URL in a comment loads nothing -- next-env.d.ts ships one
            # pointing at the Next docs. Only code can fetch.
            code = re.sub(r"(//|/\*|^\s*\*).*$", "", line)
            for m in re.finditer(r"https?://[^\s\"'`)]+", code):
                url = m.group(0)
                if "localhost" in url or "127.0.0.1" in url:
                    continue
                offenders.append(
                    f"{path.relative_to(ROOT).as_posix()}: {url}")

    assert not offenders, (
        "the frontend references external URLs, so it will not render with "
        "the network unplugged:\n  " + "\n  ".join(offenders))


def test_every_screen_is_reachable_from_the_nav():
    """A screen the sidebar does not list is a screen nobody will find.

    The nav is three modes — Screening (do the job), Build (make a panel),
    Evidence (prove it) — and every route has to sit in exactly one of them.
    This has already bitten once in spirit: /screening and /early existed
    before the nav mentioned them.
    """
    nav = ROOT / "frontend" / "components" / "Nav.tsx"
    if not nav.exists():
        pytest.skip("frontend/ not present")
    listed = set(re.findall(r'href:\s*"([^"]+)"', nav.read_text())) | {"/"}

    routes = set()
    for path in _screens():
        rel = path.relative_to(FRONTEND).parent.as_posix()
        routes.add("/" if rel == "." else "/" + rel)

    orphans = sorted(routes - listed)
    dangling = sorted(listed - routes)
    assert not orphans, (
        f"routes with no nav entry: {orphans}. Add each to one of the three "
        f"modes in frontend/components/Nav.tsx.")
    assert not dangling, (
        f"nav points at routes that do not exist: {dangling}.")


# --------------------------------------------- PART 4: stale artifacts
#
# The most common defect in this repo is not a bug. It is a stage that was
# never re-run after a model landed, so its artifact silently describes an
# older line-up. It has now happened three times: quantum_svm_trained missing
# from calibration.json on arm C, arm B missing from robustness.json, and
# quantum_svm_trained missing from abstention.json on arm C. Every one looked
# like a code bug and every one was a timestamp.

ARM_METRICS = {"A": "metrics.json", "B": "metrics_parkinsons.json",
               "C": "metrics_ptbxl.json"}


def _models_in(artifact, arm):
    payload = _json(RESULTS / artifact)
    for entry in payload["arms"]:
        if entry["arm"] == arm:
            return {m["model"] for m in entry["models"]}
    return None


@pytest.mark.parametrize("artifact", ["calibration.json", "abstention.json"])
@pytest.mark.parametrize("arm", sorted(ARM_METRICS))
def test_every_scored_model_reached_the_downstream_stage(artifact, arm):
    metrics_path = RESULTS / ARM_METRICS[arm]
    if not metrics_path.exists():
        pytest.skip(f"arm {arm} not scored yet")
    scored = {m["name"] for m in _json(metrics_path)["models"]}
    downstream = _models_in(artifact, arm)
    assert downstream is not None, (
        f"{artifact} has no arm {arm} at all. The stage lists every arm; the "
        f"artifact is stale. Re-run it.")
    missing = sorted(scored - downstream)
    assert not missing, (
        f"{artifact} is missing {missing} on arm {arm}. The stage's own arm "
        f"table already covers them -- the artifact simply predates the model. "
        f"Re-run it; do not go looking for a bug first.")
