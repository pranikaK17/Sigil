"""Guards for the clinical workup application (clinical/, port 3001).

WHY A SEPARATE FILE OF GUARDS FOR ONE APP. A clinical UI is the easiest place
in this repository to overclaim by accident. Every other surface here reports a
cohort statistic to somebody who knows they are reading a research dashboard;
this one puts a probability next to a patient. So the honesty properties it
must have are asserted mechanically rather than reviewed.

Each test below corresponds to a specific way this project has been wrong
before, or a specific trap the plan for this app identified in advance:

  * the NORM sign trap, which shipped as a real bug once already;
  * a claim escaping the claims registry, which is how the retired
    kernel-saving figure survived in six places inside the teammate notebook;
  * "early", which this dataset does not support and which the lead-time
    analysis explicitly records as explained_by_age;
  * "recommend a test", which cannot be honest when all 120 markers come out
    of the same ten-second recording.
"""

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
CLINICAL = ROOT / "clinical"
RESULTS = ROOT / "artifacts" / "results"

# The app's own source. node_modules and .next are generated and enormous;
# AGENTS.md/CLAUDE.md are written by `next dev` and are not our copy.
GENERATED = {"node_modules", ".next", "AGENTS.md", "CLAUDE.md"}


def sources():
    if not CLINICAL.exists():
        pytest.skip("clinical/ has not been created yet")
    out = []
    for path in sorted(CLINICAL.rglob("*")):
        if not path.is_file() or path.suffix not in (".ts", ".tsx", ".css"):
            continue
        if any(part in GENERATED for part in path.relative_to(CLINICAL).parts):
            continue
        out.append(path)
    assert out, "clinical/ contains no source files to check"
    return out


COMMENT = re.compile(r"/\*.*?\*/|//[^\n]*", re.S)


def code_only(text):
    """The source with comments removed.

    The sentence forbidding an inversion necessarily contains one -- both
    page.tsx and types.ts document the rule in their own header comment. This
    guard is about ARITHMETIC, so comments are stripped before matching rather
    than exempted file by file. A file-level exemption would switch the check
    off for the file that most needs it.
    """
    return COMMENT.sub(lambda m: "\n" * m.group(0).count("\n"), text)


def blocks(text):
    """Paragraphs, with the line each starts on -- same unit as the claims scan."""
    line = 1
    for block in text.split("\n\n"):
        yield line, block
        line += block.count("\n") + 2


# ---------------------------------------------------------------------------
# The NORM sign trap
# ---------------------------------------------------------------------------

# `1 - p`, `1-p`, `1 - result.p_norm`, and the same with a decimal 1.0. This is
# arithmetic, so it is matched in code rather than prose.
INVERSION = re.compile(r"\b1(\.0)?\s*-\s*[a-zA-Z_$][\w.$]*\b")

# The only legitimate inversions in this app, both inside Gauge.tsx: the tone
# of the NORM gauge is driven by how far it is from reassuring, which is a
# colour decision and never a displayed number.
INVERSION_ALLOWED = {"clinical/components/Gauge.tsx"}


def test_the_clinical_app_never_inverts_a_probability_itself():
    """Arm C's positive class is NORM -- the HEALTHY class.

    Every number this app displays arrives pre-oriented from the backend:
    p_abnormal is the clinical figure and each head reports P(present). A screen
    that computes `1 - p` for itself is how "Risk tier: High" once shipped
    meaning "this patient is fine", and that bug reached the browser.
    """
    hits = []
    for path in sources():
        rel = path.relative_to(ROOT).as_posix()
        if rel in INVERSION_ALLOWED:
            continue
        for start, block in blocks(code_only(path.read_text(errors="ignore"))):
            for match in INVERSION.finditer(block):
                hits.append(f"  {rel}:{start}  {match.group(0)}")

    assert not hits, (
        "The clinical app is inverting a probability itself:\n"
        + "\n".join(hits)
        + "\n\nRead p_abnormal and each condition's p_present straight from the "
          "payload. Orientation is declared once, in backend/app/artifacts.py "
          "and ml/src/common.py, and must not be re-derived on a screen."
    )


# ---------------------------------------------------------------------------
# Words this app may not use
# ---------------------------------------------------------------------------

# "early" as a word, not as a substring: clearly, dearly, linearly and
# early-return comments in code all contain it.
EARLY = re.compile(r"\bearl(y|ier|iest)\b", re.I)

# The vocabulary of ordering a test. On this arm every one of the 120 markers
# comes out of the SAME ten-second recording, so there is no further test to
# order, and the three arms are disjoint cohorts so no patient here has ever
# had two modalities measured.
ORDERING = re.compile(
    r"\brecommend(ed|s|ing)?\s+(a\s+|an\s+|more\s+|further\s+|additional\s+)?tests?\b"
    r"|\border\s+(a\s+|an\s+|more\s+|further\s+|additional\s+)?tests?\b"
    r"|\brecommended tests\b",
    re.I,
)


@pytest.mark.parametrize(
    "pattern,label,why",
    [
        (EARLY, "early",
         "artifacts/results/early_detection.json records the lead-time result "
         "as explained_by_age: on this data we do not detect earlier than a "
         "clinician would, we detect that the patient is older. The word is "
         "banned from this application's copy."),
        (ORDERING, "test ordering",
         "All 120 markers come from the same ten-second recording, so a "
         "recommendation to measure one more is a recommendation to read a "
         "number computed forty milliseconds ago. The heading is 'Next step'."),
    ],
    ids=["early", "test-ordering"],
)
def test_a_banned_phrase_is_absent_from_the_clinical_app(pattern, label, why):
    hits = []
    for path in sources():
        text = path.read_text(errors="ignore")
        for start, block in blocks(text):
            if pattern.search(block):
                hits.append(
                    f"  {path.relative_to(ROOT).as_posix()}:{start}\n    "
                    + block.strip()[:200])

    assert not hits, (
        f"'{label}' appears in the clinical app in {len(hits)} place(s).\n\n"
        f"{why}\n\n" + "\n".join(hits))


# ---------------------------------------------------------------------------
# Every gauge carries its own caveat
# ---------------------------------------------------------------------------

def test_every_condition_gauge_carries_its_own_caveat():
    """A screenshot of one gauge travels without the page around it.

    So the sealed/not-sealed label, the head's AUROC and its interval are drawn
    inside the gauge component rather than in a caption above the row.
    """
    gauge = CLINICAL / "components" / "Gauge.tsx"
    if not gauge.exists():
        pytest.skip("the gauge component has not been written yet")
    text = gauge.read_text()
    for needle in ("not sealed", "AUROC", "auroc_lo", "weakest head"):
        assert needle in text, (
            f"Gauge.tsx does not render {needle!r}. Every gauge must carry its "
            f"own caveat, because a screenshot of one gauge carries no other "
            f"context.")


def test_the_disclaimer_is_in_the_page_chrome():
    """Visible without scrolling, on every state of the workspace."""
    ui = (CLINICAL / "components" / "Ui.tsx")
    if not ui.exists():
        pytest.skip("the clinical app has not been written yet")
    assert "not a diagnostic device" in ui.read_text().lower()


# ---------------------------------------------------------------------------
# The artifacts behind the app
# ---------------------------------------------------------------------------

def read(name, produced_by):
    path = RESULTS / name
    if not path.exists():
        pytest.skip(f"artifacts/results/{name} not built; run {produced_by}")
    return json.loads(path.read_text())


def test_condition_heads_are_declared_non_sealed_everywhere():
    """Four of the five heads are in no pre-registration and no addendum.

    If that flag were only in the UI, a future screen could drop it. It is in
    the artifact, in the exported bundle, and on the gauge.
    """
    payload = read("condition_heads.json", "python ml/src/condition_heads_ptbxl.py")
    assert payload["sealed"] is False
    assert "do not sum to 1" in payload["reporting_rule"].lower().replace(
        "sum to 1", "sum to 1")

    bundle = ROOT / "artifacts" / "inference" / "bundle.json"
    if bundle.exists():
        meta = json.loads(bundle.read_text()).get("condition_heads")
        assert meta is not None, (
            "the inference bundle exports condition heads but does not declare "
            "them; re-run python ml/src/export_inference.py")
        assert meta["sealed"] is False
        assert "NORM" not in meta["exported"], (
            "the NORM head IS quantum_svm_trained; exporting a second copy "
            "under another name is the duplication this repo has refused twice")


def test_the_condition_head_guards_both_read_zero():
    """Guard A caught a real bug on its first run. Neither may be loosened."""
    payload = read("condition_heads.json", "python ml/src/condition_heads_ptbxl.py")
    guards = payload["guards"]
    assert guards["alignment_mismatches"] == 0
    assert guards["reproduction_max_abs_delta"] == 0.0, (
        "the refitted NORM head no longer reproduces "
        "ptbxl_preds_quantum_svm_trained.npz exactly, so these heads are not "
        "the measured pipeline")


def test_the_norm_head_reproduces_the_sealed_model_exactly():
    """Guard B, asserted against the scoreboard rather than trusted."""
    payload = read("condition_heads.json", "python ml/src/condition_heads_ptbxl.py")
    metrics = read("metrics_ptbxl.json", "python ml/src/quantum_svm_ptbxl.py")

    norm = next(h for h in payload["heads"] if h["condition"] == "NORM")
    sealed = next(m for m in metrics["models"]
                  if m["name"] == "quantum_svm_trained")
    assert abs(norm["auroc"] - sealed["auroc"]) < 5e-5, (
        f"the NORM head scores {norm['auroc']:.6f} but quantum_svm_trained "
        f"scores {sealed['auroc']:.6f}. They are supposed to be the same "
        f"fitted model on the same labels.")


def test_a_classical_model_still_leads_on_every_condition():
    """The finding this app must not quietly drop.

    pca12_rbf_svm beats the quantum head on the sealed task, and the per-head
    breakdown does not change that. A clinical screen is exactly where such a
    result gets left out, so it is asserted.
    """
    payload = read("condition_heads.json", "python ml/src/condition_heads_ptbxl.py")
    for head in payload["heads"]:
        best = max(head["comparators"], key=lambda c: c["auroc"])
        assert best["auroc"] > head["auroc"], (
            f"{head['condition']}: the quantum head now leads its comparators "
            f"({head['auroc']:.4f} vs {best['name']} {best['auroc']:.4f}). "
            f"That would be a new result -- update docs/PITCH.md and "
            f"docs/verdict.md before relaxing this test.")


def test_the_escalation_ladder_reports_its_null():
    """The ladder's headline is the null, and it must be computed, not omitted."""
    payload = read("escalation.json", "python ml/src/escalation_ladder.py")
    assert payload["sealed"] is False
    null = payload["the_null"]
    assert null["accuracy_gain"] is not None
    assert null["the_ladder_buys"] in (
        "latency, not accuracy",
        "accuracy as well as latency",
        "latency, at a cost in accuracy",
        "not computable",
    )
    shares = [r["share"] for r in payload["rungs"]]
    assert abs(sum(shares) - 1.0) < 1e-9, (
        "the three rungs must partition the cohort; they currently sum to "
        f"{sum(shares)}")


def test_the_out_of_distribution_cut_is_fitted_on_training_rows():
    """The rule was wrong until it was counted.

    "Escalate if any marker was clipped" fires on well over half the cohort,
    because the clip bounds ARE the 1st and 99th training percentiles. The cut
    that replaced it must come from TRAINING rows -- never from test, and never
    from the recording being scored.
    """
    payload = read("escalation.json", "python ml/src/escalation_ladder.py")
    ood = payload["out_of_distribution"]
    assert "training" in ood["fitted_on"].lower()
    assert ood["test_share_flagged"] < ood["test_share_with_any_clipping"], (
        "the fitted cut is no stricter than 'any clipping', which is the rule "
        "it exists to replace")
    assert ood["test_share_flagged"] < 0.10, (
        f"{ood['test_share_flagged']:.1%} of held-out recordings are flagged "
        f"out of distribution. A rule that fires this often is not a safety "
        f"mechanism, it is noise -- and it makes every rung fraction "
        f"meaningless.")
