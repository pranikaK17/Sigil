"""
Stage 17C -- Hardware validation on real IBM Quantum devices, arm C (PTB-XL ECG).

    python ml/src/hardware_run_ptbxl.py

Arm C is the arm that carries the primary comparison, so it is the arm worth
validating on hardware. This sends a handful of real PTB-XL recordings through
the SAME circuit object the simulator uses and compares the 36 expectation
values per patient against the exact statevector result.

The claim being tested is narrow, and worth stating precisely:

    "The circuit we simulate is the circuit that runs on hardware."

NOT "the platform runs on a QPU in production". Eight patients on a
queue-shared device validates that the encoding transpiles and returns sane
expectation values -- it is not a performance result, and this script refuses
to write one into metrics_ptbxl.json.

CREDENTIALS. Needs a free IBM Quantum account. This script does NOT bundle a
token and will not read one from the repository -- put it in the environment:

    export QISKIT_IBM_TOKEN="..."          # API key from quantum.cloud.ibm.com
    export QISKIT_IBM_INSTANCE="crn:..."   # optional; only if you have several
    venv-hw/bin/python ml/src/hardware_run_ptbxl.py

Note the venv. qiskit-ibm-runtime is deliberately NOT a dependency of the main
environment -- installing it drags in a newer Qiskit than the pipeline is
pinned to. scripts/setup_hardware.sh builds venv-hw/ beside venv/ so the
measured pipeline is never disturbed by a hardware run.

Without a token it explains that and exits cleanly, so it is safe for anyone
on the team to run. It never invents numbers when hardware is unavailable.

Reads  artifacts/panels/ptbxl_fold_0.json
       artifacts/clean/ptbxl/fold_0/data.npz
Writes artifacts/results/hardware_ptbxl.json   (arm C only -- never hardware.json)

Expect to see: the backend name, the queue depth, the circuit depth before and
after transpilation, and the agreement between hardware and simulator
expectation values. Disagreement larger than shot noise is the interesting
result, not a failure -- report it.
"""

import json
import os
import time

import numpy as np

from common import PANELS_DIR, PTBXL_DIR, RESULTS_DIR, SEED, need_file, rel, write_json
from quantum_kernel import (BANDWIDTH, N_QUBITS, build_circuit, project,
                            readout_operators)

ARM = "C"
FOLD = 0
HARDWARE_ROWS = 8      # recordings sent to the device
SHOTS = 4096


def load_sample():
    """Eight training recordings from fold 0, on the sealed 12-marker panel."""
    with open(need_file(PANELS_DIR / f"ptbxl_fold_{FOLD}.json",
                        "python ml/src/qubo_select_ptbxl.py")) as fh:
        panel = json.load(fh)
    cols = panel["selected_screened_idx"]

    d = np.load(need_file(PTBXL_DIR / f"fold_{FOLD}" / "data.npz",
                          "python ml/src/clean_ptbxl.py"), allow_pickle=True)
    X = d["Xtr"][:, cols]

    # Training rows only. This is a circuit check, not an evaluation, but
    # touching test rows for any reason at all is the habit that ends projects.
    rng = np.random.default_rng(SEED)
    idx = np.sort(rng.choice(len(X), min(HARDWARE_ROWS, len(X)), replace=False))
    return X[idx], list(panel["selected_names"])


def record(payload):
    """Arm C's hardware record. One arm, one file.

    This deliberately does NOT write artifacts/results/hardware.json. That file
    is arm A's record, and mirroring arm C's completed run into it made every
    arm's Limitations screen report a QPU run that only arm C had -- a true
    number rendered against the wrong arm. /api/hardware is keyed per arm in
    backend/app/artifacts.py instead.
    """
    write_json(RESULTS_DIR / "hardware_ptbxl.json", payload)


def explain_and_exit(reason, how):
    print(f"\nHardware run NOT performed: {reason}\n")
    print(how)
    print("\nNothing was scored. The simulator results in artifacts/ are")
    print("unaffected, and no hardware number has been invented.")
    record({
        "arm": ARM, "dataset": "ptbxl",
        "attempted": True, "completed": False, "reason": reason,
        "note": ("No hardware figures are reported. The circuit that would be "
                 "submitted is the same object quantum_kernel.py simulates."),
    })
    raise SystemExit(0)


def connect(token):
    """Open a session against IBM Quantum Platform.

    The old `ibm_quantum` channel was retired in 2025; current accounts are on
    `ibm_quantum_platform`, which takes the API key as the token. The instance
    (a CRN string) is only needed when an account has more than one, so it is
    optional here and read from the environment if present.
    """
    from qiskit_ibm_runtime import QiskitRuntimeService

    kwargs = {"channel": "ibm_quantum_platform", "token": token}
    instance = os.environ.get("QISKIT_IBM_INSTANCE")
    if instance:
        kwargs["instance"] = instance
    try:
        return QiskitRuntimeService(**kwargs)
    except Exception as exc:                       # noqa: BLE001 -- reported, not swallowed
        explain_and_exit(
            f"could not authenticate to IBM Quantum Platform: {exc}",
            "Check that QISKIT_IBM_TOKEN is the API key from\n"
            "https://quantum.cloud.ibm.com (not an old ibm_quantum token), and\n"
            "that your account has an instance. If you have several, set\n"
            "    export QISKIT_IBM_INSTANCE=\"crn:v1:bluemix:...\"")


def main() -> None:
    X, names = load_sample()
    qc, theta = build_circuit()
    ops = readout_operators()

    print(f"Arm C hardware validation: {len(X)} recordings, {N_QUBITS} qubits, "
          f"{SHOTS} shots, {len(ops)} observables each.")
    print(f"Panel: {', '.join(names[:4])} ...")
    print("\nThis validates that the simulated circuit is the circuit that runs.")
    print("It is NOT a performance claim and cannot enter metrics_ptbxl.json.\n")

    token = os.environ.get("QISKIT_IBM_TOKEN")
    if not token:
        explain_and_exit(
            "no QISKIT_IBM_TOKEN in the environment",
            "Get a free API key at https://quantum.cloud.ibm.com, then:\n"
            "    export QISKIT_IBM_TOKEN=\"your-api-key\"\n"
            "    venv-hw/bin/python ml/src/hardware_run_ptbxl.py")

    try:
        from qiskit import transpile
        from qiskit.quantum_info import SparsePauliOp
        from qiskit_ibm_runtime import EstimatorV2
    except ImportError:
        explain_and_exit(
            "qiskit-ibm-runtime is not installed in this interpreter",
            "It is deliberately not a dependency of the main venv, because it\n"
            "requires a newer Qiskit than the pipeline is pinned to. Build the\n"
            "side environment instead:\n"
            "    bash scripts/setup_hardware.sh\n"
            "    venv-hw/bin/python ml/src/hardware_run_ptbxl.py")

    # --- simulator reference, computed FIRST so the comparison is honest ---
    print("Simulating the reference projections ...")
    sim = project(qc, theta, ops, X, BANDWIDTH)

    print("Connecting to IBM Quantum ...")
    service = connect(token)
    backend = service.least_busy(operational=True, simulator=False,
                                 min_num_qubits=N_QUBITS)
    status = backend.status()
    print(f"  backend: {backend.name}  ({status.pending_jobs} jobs queued)")

    angles = BANDWIDTH * np.asarray(X, dtype=np.float64)
    circuits = [qc.assign_parameters(row) for row in angles]
    transpiled = transpile(circuits, backend=backend, optimization_level=1)

    depth_before = circuits[0].depth()
    depth_after = transpiled[0].depth()
    print(f"  circuit depth {depth_before} -> {depth_after} after transpilation")

    start = time.perf_counter()
    estimator = EstimatorV2(mode=backend)
    estimator.options.default_shots = SHOTS

    # Each observable has to be mapped onto the physical qubits the transpiler
    # actually chose, per circuit. Skipping this is the classic way to get
    # plausible-looking but scrambled expectation values back.
    pubs = []
    for tc in transpiled:
        mapped = [SparsePauliOp(op).apply_layout(tc.layout) for op in ops]
        pubs.append((tc, mapped))

    print(f"  submitting {len(pubs)} circuits x {len(ops)} observables ...")
    job = estimator.run(pubs)
    print(f"  job id {job.job_id()} -- waiting (this queues; minutes to hours)")
    result = job.result()
    seconds = time.perf_counter() - start

    hw = np.array([np.asarray(r.data.evs, dtype=np.float64) for r in result])

    diff = np.abs(hw - sim)
    # Shot noise on an expectation value is about 1/sqrt(shots).
    shot_noise = 1.0 / np.sqrt(SHOTS)
    within = float((diff <= 3 * shot_noise).mean())

    print(f"\n  max |hardware - simulator| = {diff.max():.4f}")
    print(f"  mean |hardware - simulator| = {diff.mean():.4f}")
    print(f"  shot noise (1/sqrt(shots))  = {shot_noise:.4f}")
    print(f"  {within:.1%} of values within 3x shot noise")
    print("\n  A real device is noisy and uncorrected here, so expect the mean")
    print("  difference to exceed shot noise. Report the number you saw.")

    record({
        "arm": ARM, "dataset": "ptbxl",
        "attempted": True, "completed": True,
        "backend": backend.name,
        "fold": FOLD,
        "panel": names,
        "n_patients": int(len(X)), "n_qubits": N_QUBITS,
        "n_observables": len(ops), "shots": SHOTS,
        "bandwidth": BANDWIDTH,
        "job_id": job.job_id(),
        "queue_at_submit": int(status.pending_jobs),
        "circuit_depth_logical": int(depth_before),
        "circuit_depth_transpiled": int(depth_after),
        "seconds": seconds,
        "max_abs_difference": float(diff.max()),
        "mean_abs_difference": float(diff.mean()),
        "shot_noise": float(shot_noise),
        "fraction_within_3_shot_noise": within,
        "error_mitigation": "none",
        "claim": ("The simulated circuit is the circuit that runs on hardware. "
                  "This is a validation of the encoding on arm C, not a "
                  "performance result, and it is not merged into "
                  "metrics_ptbxl.json."),
        "seed": SEED,
    })
    print(f"\nOK: wrote {rel(RESULTS_DIR)}/hardware_ptbxl.json  (arm C only)")
    print("This does NOT enter metrics_ptbxl.json. It is a validation, not a score.")


if __name__ == "__main__":
    main()
