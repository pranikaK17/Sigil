"""Live single-ECG inference, across a process boundary.

WHY A SUBPROCESS AND NOT AN IMPORT.

Scoring one ECG needs a 12-qubit statevector simulation. That code lives in
ml/src/quantum_kernel.py and ml/src/trainable_kernel.py, and CLAUDE.md rule 3
forbids the backend importing ml/src. backend/app/train.py:164 already states
the repo's position on the only other way out:

    "the QUBO lives in ml/src and rule 3 forbids the backend importing it.
     Re-implementing it here would let the two copies drift, which is worse
     than not having it. NO QUANTUM KERNEL, for exactly the same reason."

So there are three options and two are closed:

  * re-implement the simulator in backend/app/  -- the exact duplication this
    repo has already refused, on the record, in a comment. Rejected.
  * import ml/src                               -- violates rule 3 verbatim,
    and contradicts artifacts.py's own docstring. Rejected.
  * talk through a file, like every other layer boundary here. Taken.

The backend writes a request JSON, runs ml/src/infer_ptbxl.py as a separate
process, and reads the response JSON. Rule 4 also holds: this module fits
nothing. The fitted models were produced offline by ml/src/export_inference.py
and only the ml/src process ever opens them.

A cold call is roughly 2-3 s, almost all of it interpreter start plus the
qiskit import. So there is now a WARM WORKER: one long-lived
`ml/src/infer_ptbxl.py --worker` process that loads the bundle once and then
serves job directories handed to it on stdin. Same script, same _serve(), same
files -- only the interpreter start is amortised. It is still a subprocess, so
rule 3 holds exactly as before, and there is still no second simulator inside
backend/.

If the worker is unavailable for any reason -- not started, crashed, out of
sync -- every call falls back to the cold path automatically and says so in
`path`. The demo degrades to slow, never to broken.
"""

import json
import os
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path

from .artifacts import ARTIFACTS, ROOT, read_json
from . import plain

INFERENCE_DIR = ARTIFACTS / "inference"
LIVE_DIR = ROOT / "data" / "uploads" / "live"
INFER_SCRIPT = ROOT / "ml" / "src" / "infer_ptbxl.py"

# A statevector simulation is milliseconds; the interpreter and qiskit import
# are seconds. 60 s is generous and still bounded.
TIMEOUT_SECONDS = 60

NEEDS = "python ml/src/export_inference.py"


def bundle_meta():
    """Bundle metadata, or None when the bundle has not been exported yet."""
    return read_json(INFERENCE_DIR / "bundle.json")


def status():
    meta = bundle_meta()
    if not meta:
        return {"ready": False, "needs": NEEDS}
    return {
        "ready": True,
        "arm": meta.get("arm"),
        "dataset": meta.get("dataset"),
        "task": meta.get("task"),
        "positive_class": meta.get("positive_class"),
        "positive_class_is_healthy": meta.get("positive_class_is_healthy"),
        "clinical_note": meta.get("clinical_note"),
        "models": meta.get("models", []),
        "headline_model": meta.get("headline_model"),
        "best_model_on_this_arm": meta.get("best_model_on_this_arm"),
        "best_model_note": meta.get("best_model_note"),
        "n_folds": meta.get("n_folds"),
        "folds": meta.get("folds", []),
        "guards": meta.get("guards"),
        "versions": {
            "sklearn": meta.get("sklearn_version"),
            "numpy": meta.get("numpy_version"),
            "python": meta.get("python_version"),
        },
        # So a screen can say "warm" honestly rather than promising a speed
        # it is about to miss.
        "worker": WORKER.status(),
    }


# --------------------------------------------------------------------------
# The warm worker
# --------------------------------------------------------------------------

# Starting the worker means importing qiskit and unpickling five folds of
# fitted models. Generous, and still bounded.
WORKER_START_SECONDS = 120
# One warm request is a statevector simulation plus a WFDB read. Seconds, not
# minutes; if it blows this the worker is wedged and the cold path is better.
WORKER_CALL_SECONDS = 30


class _Worker:
    """One long-lived inference process, guarded by a lock.

    Not a pool. FastAPI serves this demo to one room, and a second copy of the
    bundle costs another ~300 MB for no gain the demo can perceive. The lock
    serialises callers; a queued request waits tens of milliseconds.
    """

    def __init__(self):
        self.proc = None
        self.lock = threading.Lock()
        self.started_at = None
        self.last_error = None
        self.calls = 0

    def alive(self):
        return self.proc is not None and self.proc.poll() is None

    def start(self, wait=True):
        """Launch the worker. Returns True once it reports ready.

        Safe to call repeatedly: a live worker is left alone, a dead one is
        replaced.
        """
        with self.lock:
            return self._start_locked(wait=wait)

    def _start_locked(self, wait=True):
        if self.alive():
            return True
        if not (INFERENCE_DIR / "bundle.json").exists():
            self.last_error = "inference bundle not built"
            return False

        self.proc = subprocess.Popen(
            [sys.executable, str(INFER_SCRIPT), "--worker"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, cwd=str(ROOT), text=True, bufsize=1,
        )
        self.started_at = time.time()
        if not wait:
            return True

        line = _readline(self.proc.stdout, WORKER_START_SECONDS)
        if line != "SIGIL_WORKER_READY":
            self.last_error = line or "worker exited before reporting ready"
            self._kill_locked()
            return False
        self.last_error = None
        return True

    def _kill_locked(self):
        if self.proc is not None:
            try:
                self.proc.kill()
            except OSError:
                pass
        self.proc = None

    def stop(self):
        with self.lock:
            self._kill_locked()

    def serve(self, job: Path):
        """Hand one job directory to the worker. None means "use the cold path"."""
        with self.lock:
            if not self._start_locked(wait=True):
                return None
            try:
                self.proc.stdin.write(str(job) + "\n")
                self.proc.stdin.flush()
            except (BrokenPipeError, ValueError):
                self._kill_locked()
                return None

            line = _readline(self.proc.stdout, WORKER_CALL_SECONDS)
            if line is None or not line.startswith("OK "):
                # A wedged or complaining worker is replaced rather than
                # retried in place: the next call should be warm again.
                self.last_error = line or "worker stopped responding"
                self._kill_locked()
                return None
            self.calls += 1
            return job / "response.json"

    def status(self):
        return {
            "warm": self.alive(),
            "calls_served": self.calls,
            "up_seconds": (round(time.time() - self.started_at, 1)
                           if self.alive() and self.started_at else None),
            "last_error": self.last_error,
        }


def _readline(stream, timeout):
    """Read one line, or None if the worker goes quiet for `timeout` seconds.

    A plain readline() on a wedged child blocks the whole request forever, and
    a demo that hangs is worse than a demo that is slow.
    """
    box = {}

    def pump():
        try:
            box["line"] = stream.readline()
        except (ValueError, OSError):
            box["line"] = ""

    thread = threading.Thread(target=pump, daemon=True)
    thread.start()
    thread.join(timeout)
    if thread.is_alive():
        return None
    return (box.get("line") or "").strip() or None


WORKER = _Worker()


def prewarm():
    """Start the worker at boot so the first click is not the slow one.

    Called from the app's startup hook. Never raises: a failed pre-warm just
    means the first live call takes the cold path.
    """
    try:
        return WORKER.start(wait=True)
    except Exception:  # noqa: BLE001 -- boot must not fail on a warm-up
        return False


def reset():
    """Drop the worker. The next call starts a fresh one.

    You will demo more than once, and "turn it off and on again" should be a
    button rather than a terminal.
    """
    WORKER.stop()
    return {"reset": True, "worker": WORKER.status()}


# --------------------------------------------------------------------------
# One request
# --------------------------------------------------------------------------

def _run(request: dict) -> dict:
    """One request in, one response out, through a file and a subprocess.

    Warm worker first; the cold path is the fallback, and `path` says which
    one answered so the screen can show it rather than hide it.
    """
    if not (INFERENCE_DIR / "bundle.json").exists():
        return {"ready": False, "needs": NEEDS}

    job = LIVE_DIR / uuid.uuid4().hex
    job.mkdir(parents=True, exist_ok=True)
    with open(job / "request.json", "w") as fh:
        json.dump(request, fh)

    t0 = time.perf_counter()
    response = WORKER.serve(job)
    path_used = "warm"

    if response is None or not response.exists():
        path_used = "cold"
        detail = _run_cold(job)
        response = job / "response.json"
        if not response.exists():
            return {"ready": False,
                    "refused": "inference produced no response",
                    "detail": detail, "path": path_used}

    with open(response) as fh:
        payload = json.load(fh)
    payload["elapsed_ms"] = round((time.perf_counter() - t0) * 1000, 1)
    payload["path"] = path_used
    # Plain language is welded on HERE, at the one point both the :3000 and the
    # :3001 screens pass through, so the two apps cannot word the same marker
    # differently. It adds fields; it changes no number. See plain.py.
    plain.annotate(payload)
    if path_used == "cold":
        payload["path_note"] = (
            "Served by a fresh interpreter because the warm worker was "
            "unavailable. Same script, same models, same answer -- only "
            "slower.")
    return payload


def _run_cold(job: Path) -> str:
    """The original path: one interpreter per request. Returns any error tail."""
    env = dict(os.environ)
    env["SIGIL_INFER_REQUEST"] = str(job)
    try:
        proc = subprocess.run(
            [sys.executable, str(INFER_SCRIPT)],
            env=env, cwd=str(ROOT), capture_output=True,
            text=True, timeout=TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired:
        return f"inference timed out after {TIMEOUT_SECONDS}s"
    # Surface the real error rather than a generic 500 -- the person
    # running this demo cannot debug a swallowed traceback.
    return "\n".join((proc.stderr or proc.stdout or "").strip().splitlines()[-4:])


def predict_by_id(ecg_id: int, explain: bool = True) -> dict:
    return _run({"ecg_id": int(ecg_id), "explain": bool(explain)})


def predict_by_path(hea_path: str, known_id=None, explain: bool = True) -> dict:
    return _run({"hea": str(hea_path), "known_id": known_id,
                 "explain": bool(explain)})


# One PTB-XL records100 pair is ~25 kB. A megabyte is generous and still
# refuses an accidental upload of the whole dataset.
MAX_RECORD_BYTES = 2_000_000


def predict_upload(hea_name, hea_bytes, dat_name, dat_bytes, explain=True):
    """Score an uploaded .hea/.dat pair through the same path as everything else.

    This writes the two files and hands the header path to the SAME
    predict_by_path() that has always existed here. Nothing is parsed, checked
    or coerced in the backend: every constraint on a recording -- sample rate,
    sample count, lead count, lead ORDER, dead leads -- lives in
    ml/src/infer_ptbxl.py, and duplicating any of it here would let the two
    copies drift about what we accept.

    So a rejection comes back as {"ready": false, "refused": "<reason>"} in the
    words of the code that actually refused it. The three checks below are the
    ones infer_ptbxl.py cannot make, because they are about the upload rather
    than the recording.
    """
    hea_name, dat_name = Path(hea_name or "").name, Path(dat_name or "").name

    if not hea_name.lower().endswith(".hea"):
        return {"ready": False, "refused": f"{hea_name!r} is not a .hea header file"}
    if not dat_name.lower().endswith(".dat"):
        return {"ready": False, "refused": f"{dat_name!r} is not a .dat signal file"}
    if hea_name[:-4] != dat_name[:-4]:
        # WFDB headers name their signal file by basename. A mismatched pair
        # would read the wrong signal, or none at all.
        return {"ready": False,
                "refused": (f"the pair does not match: {hea_name} and {dat_name} "
                            f"must share a basename, as WFDB writes them")}
    for name, blob in ((hea_name, hea_bytes), (dat_name, dat_bytes)):
        if not blob:
            return {"ready": False, "refused": f"{name} is empty"}
        if len(blob) > MAX_RECORD_BYTES:
            return {"ready": False,
                    "refused": (f"{name} is {len(blob) // 1000} kB; a 10-second "
                                f"100 Hz record is about 25 kB. Refusing rather "
                                f"than reading an unexpected file.")}

    job = LIVE_DIR / ("upload_" + uuid.uuid4().hex)
    job.mkdir(parents=True, exist_ok=True)
    (job / hea_name).write_bytes(hea_bytes)
    (job / dat_name).write_bytes(dat_bytes)

    # WHY WE LOOK AT THE FILENAME. PTB-XL records are named <ecg_id>_lr, so a
    # teammate demonstrating the upload path will very often upload a
    # recording that IS in the dataset. Scoring that as "new" would run the
    # four folds that TRAINED on it and report memorisation as prediction --
    # the exact thing /api/live/predict refuses to do.
    #
    # So a numeric basename is passed through as a candidate ecg_id. The
    # inference process decides: if that id is one it held out, it routes to
    # that single fold; if not, the id is ignored and all five folds run. A
    # coincidental match on a genuinely new recording is harmless, because any
    # single fold is a valid model for a record no fold has seen -- the error
    # can only cost us the fold spread, never buy us a flattering number.
    stem = hea_name[:-4]
    candidate = stem.split("_")[0]
    known_id = candidate if candidate.isdigit() else None

    payload = predict_by_path(str(job / hea_name), known_id=known_id,
                              explain=explain)
    routing = (payload.get("routing") or {}).get("mode")
    payload["upload"] = {
        "header": hea_name,
        "signal": dat_name,
        "stored_at": str(job.relative_to(ROOT)),
        "filename_ecg_id": known_id,
        "recognised_as_ptbxl_record": routing == "held_out_fold",
        "note": (
            "This filename matches a PTB-XL recording we hold out, so it was "
            "scored by that one fold. The other four trained on it."
            if routing == "held_out_fold" else
            "This recording matches nothing we held out, so all five models "
            "are valid for it and all five ran. The fold spread on the answer "
            "is how much the choice of training fold mattered here."),
    }
    return payload


_WAVEFORM_CACHE: dict[int, dict] = {}


def waveform(ecg_id: int) -> dict:
    """The 12-lead trace for one held-out recording, for on-screen preview.

    Shells out to `infer_ptbxl.py --waveform` -- rule 3 forbids importing
    ml/src, and this reuses the pipeline's own WFDB reader rather than a second
    copy of the format handling. It scores nothing; the bundle is not loaded.

    Cached per process: the traces are immutable and a clinician will scrub the
    same recording back and forth. ~200 recordings x 96 kB is bounded.
    """
    key = int(ecg_id)
    if key in _WAVEFORM_CACHE:
        return _WAVEFORM_CACHE[key]

    try:
        proc = subprocess.run(
            [sys.executable, str(INFER_SCRIPT), "--waveform", str(key)],
            cwd=str(ROOT), capture_output=True, text=True,
            timeout=TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired:
        return {"ready": False, "refused": "reading the recording timed out"}

    if proc.returncode != 0 or not proc.stdout.strip():
        tail = "\n".join((proc.stderr or "").strip().splitlines()[-3:])
        return {"ready": False,
                "refused": f"could not read ecg_id {key}",
                "detail": tail}

    payload = json.loads(proc.stdout)
    _WAVEFORM_CACHE[key] = payload
    return payload


def records(fold=None, limit=50, query=None):
    """Held-out recordings a demo can pick from, with their true label.

    Reads the fold manifest and the stored labels; computes nothing.
    """
    manifest = read_json(ARTIFACTS / "folds" / "fold_manifest_ptbxl.json")
    if not manifest:
        return {"ready": False, "needs": "python ml/src/make_folds.py"}

    rows = []
    for f in manifest["folds"]:
        if fold is not None and f["k"] != int(fold):
            continue
        for sid in f["test_ids"]:
            if query and query not in str(sid):
                continue
            rows.append({"ecg_id": str(sid), "held_out_fold": f["k"]})
            if len(rows) >= int(limit):
                break
        if len(rows) >= int(limit):
            break

    return {"ready": True, "n": len(rows), "records": rows,
            "note": ("Each recording is scored by the one fold that held it "
                     "out. The other four folds trained on it.")}
