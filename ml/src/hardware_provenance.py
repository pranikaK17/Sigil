"""
Stage 17C-3 -- Provenance for the hardware runs, fetched from IBM.

    venv-hw/bin/python ml/src/hardware_provenance.py

Every figure in hardware_ptbxl.json and hardware_score_ptbxl.json was written
by our own script on our own laptop. That is exactly what a fabricated result
would also look like, so this stage goes back to IBM and asks THEM what
happened: job status, the device each job ran on, and the UTC timestamps their
servers recorded.

WHAT THIS IS FOR. "Prove you did not make this up" is a fair question and it
has a real answer -- the jobs are in an IBM account, they have IDs, and anyone
with the account can open them. This writes that evidence into an artifact so
it is on screen instead of in someone's memory.

WHAT IT IS NOT FOR. It does not make the results better, and it changes no
number. If a job is missing or its status is not DONE, that is recorded as it
comes back. This script never writes a job record it did not receive.

Reads  artifacts/results/hardware_ptbxl.json
       artifacts/results/hardware_score_ptbxl.json
Writes artifacts/results/hardware_provenance.json

Expect to see: one line per job with its status, device and timestamps, and a
verification URL anyone can open.
"""

import json
import os
from datetime import datetime, timezone

from common import RESULTS_DIR, rel, write_json

VERIFY_URL = "https://quantum.cloud.ibm.com/workloads"


def collect_job_ids():
    """Every job this project has ever submitted, with what it was for."""
    jobs = []
    val = RESULTS_DIR / "hardware_ptbxl.json"
    if val.exists():
        d = json.loads(val.read_text())
        if d.get("job_id"):
            jobs.append((d["job_id"], "circuit validation, 8 recordings"))

    score = RESULTS_DIR / "hardware_score_ptbxl.json"
    if score.exists():
        d = json.loads(score.read_text())
        for i, jid in enumerate(d.get("job_ids", []), 1):
            jobs.append((jid, f"patient scoring, batch {i} of {len(d['job_ids'])}"))
    return jobs


def main() -> None:
    token = os.environ.get("QISKIT_IBM_TOKEN")
    if not token:
        raise SystemExit(
            "No QISKIT_IBM_TOKEN in the environment.\n"
            "This stage asks IBM to confirm our jobs, so it needs the account:\n"
            '    export QISKIT_IBM_TOKEN="your-api-key"\n'
            "Nothing was written.")

    try:
        from qiskit_ibm_runtime import QiskitRuntimeService
    except ImportError:
        raise SystemExit(
            "qiskit-ibm-runtime is not installed in this interpreter.\n"
            "    bash scripts/setup_hardware.sh\n"
            "    venv-hw/bin/python ml/src/hardware_provenance.py")

    jobs = collect_job_ids()
    if not jobs:
        raise SystemExit("No hardware jobs recorded yet. Nothing to verify.")

    kwargs = {"channel": "ibm_quantum_platform", "token": token}
    if os.environ.get("QISKIT_IBM_INSTANCE"):
        kwargs["instance"] = os.environ["QISKIT_IBM_INSTANCE"]
    service = QiskitRuntimeService(**kwargs)

    print(f"Asking IBM to confirm {len(jobs)} job(s).\n")
    records, confirmed = [], 0
    for jid, purpose in jobs:
        try:
            job = service.job(jid)
            metrics = job.metrics() or {}
            ts = metrics.get("timestamps") or {}
            status = str(job.status())
            rec = {
                "job_id": jid, "purpose": purpose,
                "status": status, "backend": job.backend().name,
                "created": ts.get("created"), "finished": ts.get("finished"),
                "confirmed_by_ibm": True,
            }
            confirmed += 1
            print(f"  {jid}  {status:<6} {rec['backend']:<16} {rec['created']}")
        except Exception as exc:                   # noqa: BLE001 -- recorded, not hidden
            rec = {
                "job_id": jid, "purpose": purpose,
                "confirmed_by_ibm": False,
                "error": f"{type(exc).__name__}: {exc}",
            }
            print(f"  {jid}  COULD NOT CONFIRM -- {type(exc).__name__}")
        records.append(rec)

    devices = sorted({r["backend"] for r in records if r.get("backend")})

    write_json(RESULTS_DIR / "hardware_provenance.json", {
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "n_jobs": len(records), "n_confirmed": confirmed,
        "devices": devices,
        "verify_url": VERIFY_URL,
        "jobs": records,
        "note": ("Job status and timestamps come from IBM's servers, not from "
                 "this repository. Anyone with access to the account can open "
                 "these job IDs and see the same records."),
    })
    print(f"\n  {confirmed} of {len(records)} confirmed by IBM on {', '.join(devices)}")
    print(f"\nOK: wrote {rel(RESULTS_DIR)}/hardware_provenance.json")


if __name__ == "__main__":
    main()
