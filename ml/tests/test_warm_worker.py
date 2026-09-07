"""The warm worker must be faster than the cold path and answer identically.

WHY THIS TEST EXISTS. backend/app/live.py now keeps one long-lived
`ml/src/infer_ptbxl.py --worker` process alive and hands it job directories on
stdin. That is a caching layer over a number a clinician would act on, and a
caching layer is exactly the sort of thing that quietly starts returning a
slightly different answer -- a stale bundle, a mutated array reused across
requests, a fold routed once and then remembered.

So the guarantee is not "the worker is fast". It is:

  * warm and cold produce the SAME payload, field for field, and
  * the worker survives a kill, because a demo that dies once is a demo that
    dies on stage.

Speed is asserted only as "materially faster than cold", not against a wall
time -- a threshold in milliseconds would fail on a loaded laptop and teach
everyone to skip the file.
"""

import json
import sys
import uuid
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
BUNDLE = ROOT / "artifacts" / "inference" / "bundle.json"

sys.path.insert(0, str(ROOT / "backend"))

pytestmark = pytest.mark.skipif(
    not BUNDLE.exists(),
    reason="inference bundle not built -- run: python ml/src/export_inference.py")


@pytest.fixture(scope="module")
def live():
    from app import live as module
    yield module
    module.WORKER.stop()


@pytest.fixture(scope="module")
def ecg_ids(live):
    rows = live.records(limit=3)["records"]
    assert rows, "no held-out recordings in the fold manifest"
    return [int(r["ecg_id"]) for r in rows]


def _cold(live, ecg_id):
    """Run the original one-interpreter-per-request path, bypassing the worker.

    This bypasses `live._run`, which is where the warm path also picks up the
    plain-language layer (backend/app/plain.py). In production BOTH paths go
    through `_run` -- cold is the fallback branch inside it -- so this helper
    re-applies that step. Leaving it out would compare a raw inference payload
    against a served one and report the difference as a warm/cold disagreement,
    which is a bug in the comparison, not in the worker.
    """
    job = live.LIVE_DIR / uuid.uuid4().hex
    job.mkdir(parents=True, exist_ok=True)
    with open(job / "request.json", "w") as fh:
        json.dump({"ecg_id": ecg_id, "explain": True}, fh)
    detail = live._run_cold(job)
    response = job / "response.json"
    assert response.exists(), f"cold path produced no response: {detail}"
    with open(response) as fh:
        payload = json.load(fh)
    return live.plain.annotate(payload)


def _comparable(payload):
    """Everything except the fields that are *supposed* to differ.

    timings_ms joined this list on 2026-09-07. It is wall clock measured inside
    the inference process for the clinical app's stage stream -- a stopwatch,
    not an answer. Comparing it would assert that two runs took the same number
    of milliseconds, which is not a property this project has or wants.
    Everything the stopwatch is timing is still compared, field for field.
    """
    return {k: v for k, v in payload.items()
            if k not in ("elapsed_ms", "path", "path_note",
                         "timings_ms", "timings_note")}


def test_worker_starts_and_reports_ready(live):
    assert live.WORKER.start() is True, live.WORKER.status()
    assert live.WORKER.status()["warm"] is True


def test_warm_and_cold_agree_field_for_field(live, ecg_ids):
    """The whole point. A faster answer that is a different answer is a bug."""
    ecg_id = ecg_ids[0]
    warm = live.predict_by_id(ecg_id, explain=True)
    assert warm["path"] == "warm", warm.get("path_note") or live.WORKER.status()
    cold = _cold(live, ecg_id)
    assert _comparable(warm) == _comparable(cold)


def test_repeated_warm_calls_do_not_drift(live, ecg_ids):
    """State held across requests is the failure mode a warm worker invites.

    The Bundle, the circuit object and the readout operators are now reused
    between callers. If any stage mutated one of them in place, the second
    answer for a record would differ from the first.
    """
    ecg_id = ecg_ids[0]
    first = _comparable(live.predict_by_id(ecg_id, explain=True))
    for other in ecg_ids[1:]:
        live.predict_by_id(other, explain=True)
    again = _comparable(live.predict_by_id(ecg_id, explain=True))
    assert first == again


def test_warm_is_materially_faster_than_cold(live, ecg_ids):
    warm = live.predict_by_id(ecg_ids[0], explain=True)
    cold_ms = _timed_cold(live, ecg_ids[0])
    assert warm["path"] == "warm"
    assert warm["elapsed_ms"] < cold_ms / 2, (
        f"warm {warm['elapsed_ms']} ms vs cold {cold_ms:.0f} ms -- the worker "
        f"is not buying anything, so either it is not being used or the cost "
        f"has moved into the request itself.")


def _timed_cold(live, ecg_id):
    import time
    t0 = time.perf_counter()
    _cold(live, ecg_id)
    return (time.perf_counter() - t0) * 1000


def test_a_dead_worker_is_replaced_rather_than_fatal(live, ecg_ids):
    """Kill it mid-demo and the next click must still work.

    This is the whole reason the cold path was kept rather than deleted: the
    platform degrades to slow, never to broken.
    """
    live.WORKER.stop()
    assert live.WORKER.alive() is False
    out = live.predict_by_id(ecg_ids[0], explain=True)
    assert out.get("p_abnormal") is not None, out
    assert out["path"] in ("warm", "cold")


def test_reset_drops_the_worker(live, ecg_ids):
    live.WORKER.start()
    out = live.reset()
    assert out["reset"] is True
    assert out["worker"]["warm"] is False
    # And it comes back on the next request.
    assert live.predict_by_id(ecg_ids[0], explain=True)["p_abnormal"] is not None


def test_status_reports_the_worker_honestly(live, ecg_ids):
    """A screen may say 'warm' only if the process is actually up."""
    live.WORKER.stop()
    assert live.status()["worker"]["warm"] is False
    live.WORKER.start()
    assert live.status()["worker"]["warm"] is True
