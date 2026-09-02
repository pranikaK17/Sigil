"""The seal must be reproducible and must notice tampering."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "ml" / "src"))

import seal  # noqa: E402


def test_hash_is_stable_across_runs():
    a, files_a = seal.protocol_hash()
    b, files_b = seal.protocol_hash()
    assert a == b, "the same commitment/ produced two different hashes"
    assert files_a == files_b
    assert len(a) == 64


def test_protocol_is_sealed():
    _, files = seal.protocol_hash()
    assert any(f.endswith("commitment/protocol.yaml") for f in files)


def test_recorded_seal_still_matches():
    path = ROOT / "artifacts" / "results" / "seal.json"
    if not path.exists():
        pytest.skip("not sealed yet -- run ml/src/seal.py")
    import json
    with open(path) as fh:
        sealed = json.load(fh)
    digest, _ = seal.protocol_hash()
    assert sealed["hash"] == digest, (
        "commitment/ has changed since it was sealed. Restore it; do not re-seal."
    )
