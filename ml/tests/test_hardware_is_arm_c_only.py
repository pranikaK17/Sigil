"""
The QPU run happened on arm C. It must not appear on any other arm.

WHY THIS FILE EXISTS. artifacts/results/hardware_ptbxl.json records a real,
completed run on ibm_fez. For one commit it was also mirrored into
artifacts/results/hardware.json, which /api/hardware served to EVERY arm --
so the Limitations screen reported a completed hardware run while arm A or
arm B was selected. The numbers were real; the arm was wrong.

That is the same shape as the tier inversion: a true value rendered against
data it does not describe. It is worse here, because "we ran on quantum
hardware" is the single most over-claimable sentence in the project, and
docs/LIMITATIONS.md forbids attaching it to results at all.

These tests pin the routing, not the numbers -- the numbers live in
test_claims_consistency.py.
"""

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "artifacts" / "results"


def _client():
    fastapi = pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient

    import sys
    sys.path.insert(0, str(ROOT / "backend"))
    from app.main import app
    return TestClient(app)


def test_arm_c_is_the_only_arm_that_reports_a_completed_run():
    client = _client()
    for arm in ("A", "B", "C"):
        body = client.get(f"/api/hardware?arm={arm}").json()
        completed = body.get("completed", False)
        if arm == "C":
            continue                     # arm C may or may not have run yet
        assert not completed, (
            f"/api/hardware?arm={arm} reports a completed hardware run. Only "
            f"arm C has ever been submitted to a device. Serving arm C's "
            f"record on another arm claims a QPU run for data that never "
            f"left the simulator.")


def test_no_other_arm_serves_arm_cs_backend_or_job_id():
    """The specific leak: ibm_fez and the job ID appearing off arm C."""
    hw = RESULTS / "hardware_ptbxl.json"
    if not hw.exists():
        pytest.skip("arm C has not been run on hardware")
    arm_c = json.loads(hw.read_text())
    backend, job = arm_c.get("backend"), arm_c.get("job_id")

    client = _client()
    for arm in ("A", "B"):
        body = client.get(f"/api/hardware?arm={arm}").json()
        blob = json.dumps(body)
        if backend:
            assert backend not in blob, f"arm {arm} serves arm C's device name"
        if job:
            assert job not in blob, f"arm {arm} serves arm C's job ID"


def test_arm_c_record_is_not_mirrored_into_arm_as_file():
    """hardware.json is arm A's record and must stay that way."""
    a = RESULTS / "hardware.json"
    if not a.exists():
        pytest.skip("no arm A hardware record")
    payload = json.loads(a.read_text())
    assert payload.get("arm") != "C", (
        "artifacts/results/hardware.json holds an arm C payload. That file is "
        "arm A's record; arm C writes hardware_ptbxl.json only.")
    assert not payload.get("completed"), (
        "arm A reports a completed hardware run. hardware_run.py has never "
        "successfully run -- it still targets the retired ibm_quantum channel.")


def test_the_writer_never_touches_arm_as_file():
    """Guard the source, not just the output -- the mirror was a one-liner."""
    src = (ROOT / "ml" / "src" / "hardware_run_ptbxl.py").read_text()
    writes = [ln for ln in src.splitlines()
              if "write_json" in ln and "hardware.json" in ln
              and "hardware_ptbxl.json" not in ln]
    assert not writes, (
        f"hardware_run_ptbxl.py writes arm A's hardware.json: {writes}. "
        f"Arm C writes hardware_ptbxl.json and nothing else.")
