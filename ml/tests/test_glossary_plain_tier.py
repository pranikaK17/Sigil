"""The plain-language sentences on screen must match the ones in the glossary.

WHY. Six people present this. `docs/GLOSSARY.md`'s plain tier is what they
rehearse from; `frontend/components/Plain.tsx` is what a judge actually reads on
the screen behind them. If those two drift, the presenter contradicts their own
demo, live, and nobody in the room can tell which one is right.

The check is deliberately loose about punctuation and about the numbers, which
are substituted at render time -- it compares the distinctive *phrases*. A
sentence can be reworded freely as long as it is reworded in both places.

This is the same mechanism as test_claims_consistency.py, applied to wording
rather than to numbers: a sentence written twice is a sentence that will drift.
"""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
GLOSSARY = ROOT / "docs" / "GLOSSARY.md"
PLAIN = ROOT / "frontend" / "components" / "Plain.tsx"

# One phrase per metric that must appear in BOTH files. Chosen to be the part
# of the sentence that carries the meaning, so a comma cannot fail the test but
# a changed claim will.
SHARED_PHRASES = {
    "auroc": ["rank the sick one higher", "chance is 50"],
    "ece": ["when we say 70%, about 70 in 100 really do"],
    "ppv": ["really do have something", "wasted follow-up"],
    "npv": ["really are clear", "wrongly reassured"],
    "coverage": ["confident wrong answer is worse than no answer"],
    "prevalence": ["actually have something"],
}


def _normalise(text):
    """Lowercase, collapse whitespace, and drop the bits that differ by design.

    Plain.tsx interpolates numbers and JSX; the glossary spells them out. Strip
    template expressions, markdown emphasis and repeated spaces so the
    comparison is about words.
    """
    # `${pair?.[0] ?? "sick"}` -> sick. The default IS the shipped wording on
    # the screening screens, so it has to survive into the comparison.
    text = re.sub(r'\$\{[^{}]*\?\?\s*"([^"]*)"[^{}]*\}', r"\1", text)
    text = re.sub(r"\$\{[^}]*\}", " ", text)      # `${Math.round(v * 100)}`
    # Quotes, backticks and + are how a TSX string is broken across lines;
    # * and | are markdown. Neither is part of the sentence.
    text = re.sub(r'[*`|"+]', " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.lower()


@pytest.fixture(scope="module")
def texts():
    if not PLAIN.exists():
        pytest.skip("frontend/ not present")
    return _normalise(GLOSSARY.read_text()), _normalise(PLAIN.read_text())


@pytest.mark.parametrize("kind", sorted(SHARED_PHRASES))
def test_the_screen_and_the_glossary_say_the_same_thing(kind, texts):
    glossary, plain = texts
    for phrase in SHARED_PHRASES[kind]:
        assert phrase in plain, (
            f"frontend/components/Plain.tsx no longer says '{phrase}' for "
            f"{kind}. If the wording changed, change docs/GLOSSARY.md's plain "
            f"tier and this test together.")
        assert phrase in glossary, (
            f"docs/GLOSSARY.md's plain tier no longer says '{phrase}' for "
            f"{kind}, but the screen still does.")


def test_every_metric_plain_renders_has_a_glossary_row():
    """A metric on screen with no rehearsed sentence is a metric someone will
    have to explain from memory, under questioning."""
    if not PLAIN.exists():
        pytest.skip("frontend/ not present")
    kinds = re.search(r"type Kind =([^;]+);", PLAIN.read_text())
    assert kinds, "Plain.tsx no longer declares a Kind union"
    rendered = set(re.findall(r'"([a-z]+)"', kinds.group(1)))
    assert rendered == set(SHARED_PHRASES), (
        f"Plain.tsx renders {sorted(rendered)} but this test covers "
        f"{sorted(SHARED_PHRASES)}. Add the new metric to docs/GLOSSARY.md's "
        f"plain tier and to SHARED_PHRASES here.")


def test_the_plain_tier_forbids_the_dangerous_paraphrases():
    """The 'Never say' column is the whole point of the tier.

    "81% accurate" for an AUROC is the single most likely thing for a nervous
    presenter to say, and it is wrong.
    """
    glossary = GLOSSARY.read_text()
    assert "## The plain tier" in glossary, (
        "docs/GLOSSARY.md has lost its plain tier; frontend/components/Plain.tsx "
        "points at it as the source of its wording.")
    for forbidden in ['"81% accurate"', "we pre-registered our results"]:
        assert forbidden in glossary, (
            f"the plain tier no longer warns against {forbidden!r}")
