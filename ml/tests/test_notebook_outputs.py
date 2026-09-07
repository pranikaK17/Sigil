"""The teammate notebook is a claims surface, and its OUTPUTS are committed.

notebooks/egreen_quanta.ipynb is what five members with limited coding
experience rehearse the pitch from, and it ships with its outputs stored, so
what a reader sees is whatever was true the last time somebody ran it. That
makes it the same hazard as a stale artifact -- and this repo's most common
defect, four times over, has been a stale artifact that looked like a code bug.

Three real defects were found in it on 2026-09-07, all committed, all of the
same shape: a `.get(key, default)` whose key had been renamed, so a KEY ERROR
was silently rendered as a plausible-looking value.

  1. Section 9 -- the sealed verdict, the cell the entire credibility argument
     rests on -- printed "NOT COMPUTABLE: unknown" for every arm. The cell read
     pc["delta"]; the artifact key is "delta_auroc".
  2. Section 3's fold table printed train/calib/test as 0 for every arm. The
     manifest keys are train_ids / calib_ids / test_ids.
  3. The sealed comparison was run over arms A and C only. The rule FIRES on
     arm B, so the notebook reported one sealed pass when there were two.

A zero or an "unknown" reads as data, not as a bug. That is exactly the failure
this project forbids elsewhere: never silently substitute a default, and a
placeholder that looks real is worse than a blank.

These tests read the STORED outputs rather than executing the notebook, because
the defect being guarded against is committing a notebook whose outputs are
broken or stale. Executing it would test the code and pass over the artifact.
"""

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
NOTEBOOK = ROOT / "notebooks" / "egreen_quanta.ipynb"
RESULTS = ROOT / "artifacts" / "results"


def _cells():
    if not NOTEBOOK.exists():
        pytest.skip("notebooks/egreen_quanta.ipynb not present")
    return json.loads(NOTEBOOK.read_text())["cells"]


def _code_cells():
    return [c for c in _cells() if c["cell_type"] == "code"]


def _text(cell):
    """All stream and text/plain output of one cell, concatenated."""
    out = []
    for o in cell.get("outputs", []):
        if "text" in o:
            out.append("".join(o["text"]))
        data = o.get("data", {})
        if "text/plain" in data:
            out.append("".join(data["text/plain"]))
    return "\n".join(out)


def _all_output():
    return "\n".join(_text(c) for c in _code_cells())


def test_every_code_cell_was_executed():
    """An unexecuted cell ships a blank where a number should be."""
    stale = [i for i, c in enumerate(_code_cells())
             if c.get("execution_count") is None]
    assert not stale, (
        f"{len(stale)} code cell(s) in the notebook have no execution_count, so "
        f"they were never run before being committed: indices {stale}. "
        f"Re-run the notebook end to end and commit it with its outputs.")


def test_no_cell_stored_an_error():
    broken = []
    for i, c in enumerate(_code_cells()):
        for o in c.get("outputs", []):
            if o.get("output_type") == "error":
                broken.append(f"cell {i}: {o.get('ename')}: {o.get('evalue')}")
    assert not broken, (
        "The committed notebook contains cells that raised:\n  "
        + "\n  ".join(broken))


def test_the_sealed_verdict_actually_computed():
    """Section 9 is the credibility argument. It must show numbers.

    This is the exact defect that was committed: "NOT COMPUTABLE: unknown" on
    every arm, because the cell read a key the artifact does not have.
    """
    text = _all_output()
    assert "NOT COMPUTABLE" not in text, (
        "The notebook's sealed-verdict cell reports NOT COMPUTABLE. Every arm "
        "has a computed primary_comparison in artifacts/results/metrics*.json, "
        "so this is a key mismatch in the notebook, not a missing artifact. "
        "The artifact key is 'delta_auroc'.")


ARMS = {
    "A": "metrics.json",
    "B": "metrics_parkinsons.json",
    "C": "metrics_ptbxl.json",
}


@pytest.mark.parametrize("arm", sorted(ARMS))
def test_the_notebook_prints_the_sealed_delta_the_artifact_holds(arm):
    """Bind the notebook's printed numbers to artifacts/, in that direction.

    The notebook is committed with its outputs, so a re-run of the pipeline
    that moves a delta leaves the notebook quoting the old one. Same failure as
    a stale artifact, and this suite already refuses to let that reach a slide.
    """
    path = RESULTS / ARMS[arm]
    if not path.exists():
        pytest.skip(f"arm {arm} not scored yet")
    pc = json.loads(path.read_text()).get("primary_comparison") or {}
    if not pc.get("computed"):
        pytest.skip(f"arm {arm} sealed comparison not computed")

    expected = f"{pc['delta_auroc']:+.4f}"
    text = _all_output()
    assert f"delta {expected}" in text, (
        f"arm {arm}: artifacts/results/{ARMS[arm]} holds a sealed delta of "
        f"{expected}, but the notebook's stored output does not print it. "
        f"Either the pipeline was re-run and the notebook was not, or the "
        f"notebook is reading the wrong key. Re-run the notebook.")


def test_all_three_arms_reach_the_sealed_verdict_cell():
    """The rule fires on arm B as well as arm C.

    The notebook ran the sealed comparison over arms A and C only, so it
    reported one sealed pass when there are two -- the same shape as the arm B
    registry gap caught on 2026-09-06. Every screen has a global arm switcher
    and every teammate has this notebook; a sealed pass nobody has a prepared
    sentence for is the thing that loses the room.
    """
    text = _all_output()
    missing = [a for a in ("ARM A", "ARM B", "ARM C") if a not in text]
    assert not missing, (
        f"The notebook's verdict section never mentions {missing}. The sealed "
        f"rule fires on arms B and C both, and each must be reported with its "
        f"ranking.")


def test_the_fold_table_is_not_all_zeros():
    """Split sizes of 0 read as data, not as the key mismatch they were."""
    for cell in _code_cells():
        text = _text(cell)
        if "split basis" not in text:
            continue
        rows = [ln for ln in text.splitlines()
                if re.match(r"^[ABC]\s+\d", ln.strip())]
        assert rows, "the fold table printed no arm rows"
        for row in rows:
            counts = [int(x) for x in re.findall(r"\b\d+\b", row)][1:]
            assert all(c > 0 for c in counts), (
                f"fold table row has a zero split size: {row!r}. The manifest "
                f"keys are train_ids / calib_ids / test_ids; reading 'train' "
                f"with a .get(..., 0) default prints 0 and looks like data.")
        return
    pytest.skip("fold table cell not found in stored output")
