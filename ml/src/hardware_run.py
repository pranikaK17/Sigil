"""
Stage 17 -- Hardware validation on real IBM Quantum devices.

    python ml/src/hardware_run.py

Runs the SAME circuit object the simulator uses against real hardware, on a
small sample of patients, and compares the projections. The claim being tested
is narrow and worth stating precisely:

    "The circuit we simulate is the circuit that runs on hardware."

NOT "the platform runs on a QPU in production". A few dozen patients on a
queue-shared device is a validation that the encoding transpiles and returns
sane expectation values -- it is not a performance result, and this script
refuses to write one into metrics.json.

WHY THE SAMPLE IS SMALL. Hardware time is queued and metered. The projections
need one circuit per patient per observable basis, and the point is agreement
with the simulator, not a new AUROC. HARDWARE_ROWS patients is enough to show
the two agree within shot noise.

CREDENTIALS. Needs a free IBM Quantum account. This script does NOT bundle a
token and will not read one from the repository -- put it in the environment:

    export QISKIT_IBM_TOKEN="..."          # from quantum.ibm.com
    python ml/src/hardware_run.py

Without a token it explains that and exits cleanly, so it is safe for anyone
on the team to run. It never invents numbers when hardware is unavailable.

Reads  artifacts/panels/fold_0.json, artifacts/clean/fold_0/screened.npz
Writes artifacts/results/hardware.json

Expect to see: the backend name, the queue position, and the agreement between
hardware and simulator expectation values. Disagreement larger than shot noise
is the interesting result, not a failure -- report it.
"""

import json
import os
import time

import numpy as np

from common import CLEAN_DIR, PANELS_DIR, RESULTS_DIR, SEED, need_file, rel, write_json
from quantum_kernel import (BANDWIDTH, N_QUBITS, build_circuit, project,
                            readout_operators)

HARDWARE_ROWS = 8      # patients sent to the device
SHOTS = 4096


def load_sample():
    with open(need_file(PANELS_DIR / "fold_0.json", "python ml/src/qubo_select.py")) as fh:
        panel = json.load(fh)
        selected = np.asarray(panel["selected"], dtype=int)
    d = np.load(need_file(CLEAN_DIR / "fold_0" / "screened.npz", "python ml/src/screen.py"),
                allow_pickle=True)

    orig_idx = np.asarray(d["orig_idx"], dtype=int)
    position_by_orig = {int(v): i for i, v in enumerate(orig_idx)}

    missing = [int(v) for v in selected if int(v) not in position_by_orig]
    if missing:
        raise ValueError(
            f"Selected features missing from screened.npz: {missing}")

    cols = np.array([position_by_orig[int(v)] for v in selected], dtype=int)
    X = d["Xtr"][:, cols]
    rng = np.random.default_rng(SEED)
    idx = np.sort(rng.choice(len(X), min(
        HARDWARE_ROWS, len(X)), replace=False))
    return X[idx], panel["selected_names"]


def explain_and_exit(reason, how):
    print(f"\nHardware run NOT performed: {reason}\n")
    print(how)
    print("\nNothing was written. The simulator results in artifacts/ are")
    print("unaffected, and no hardware number has been invented.")
    write_json(RESULTS_DIR / "hardware.json", {
        "attempted": True,
        "completed": False,
        "reason": reason,
        "note": ("No hardware figures are reported. The circuit that would be "
                 "submitted is the same object quantum_kernel.py simulates."),
    })
    raise SystemExit(0)


def main() -> None:
    X, names = load_sample()
    qc, theta = build_circuit()
    ops = readout_operators()

    print(
        f"Hardware validation: {len(X)} patients, {N_QUBITS} qubits, {SHOTS} shots.")
    print(f"Panel: {', '.join(names[:4])} ...")
    print("\nThis validates that the simulated circuit is the circuit that runs.")
    print("It is NOT a performance claim and cannot enter metrics.json.\n")

    token = os.environ.get("QISKIT_IBM_TOKEN")
    if not token:
        explain_and_exit(
            "no QISKIT_IBM_TOKEN in the environment",
            "Get a free token at https://quantum.ibm.com, then:\n"
            "    export QISKIT_IBM_TOKEN=\"your-token\"\n"
            "    python ml/src/hardware_run.py")

    try:
        from qiskit_ibm_runtime import EstimatorV2, QiskitRuntimeService
    except ImportError:
        explain_and_exit(
            "qiskit-ibm-runtime is not installed",
            "It is deliberately not a hard dependency, so the pipeline installs\n"
            "without it. To run on hardware:\n"
            "    venv/bin/pip install qiskit-ibm-runtime")

    # --- simulator reference, computed first so the comparison is honest ---
    print("Simulating the reference projections ...")
    sim = project(qc, theta, ops, X, BANDWIDTH)

    print("Connecting to IBM Quantum ...")
    service = QiskitRuntimeService(channel="ibm_quantum_platform", token=token)
    backend = service.least_busy(operational=True, simulator=False,
                                 min_num_qubits=N_QUBITS)
    status = backend.status()
    print(f"  backend: {backend.name}  ({status.pending_jobs} jobs queued)")

    from qiskit import transpile
    angles = BANDWIDTH * np.asarray(X, dtype=np.float64)
    circuits = [qc.assign_parameters(row) for row in angles]
    transpiled = transpile(circuits, backend=backend, optimization_level=1)

    depth_before = circuits[0].depth()
    depth_after = transpiled[0].depth()
    print(
        f"  circuit depth {depth_before} -> {depth_after} after transpilation")

    start = time.perf_counter()
    estimator = EstimatorV2(mode=backend)
    estimator.options.default_shots = SHOTS

    pubs = []
    for tc in transpiled:
        mapped = [op.apply_layout(tc.layout) for op in ops]
        pubs.append((tc, mapped))

    print(f"  submitting {len(pubs)} circuits x {len(ops)} observables ...")
    job = estimator.run(pubs)
    print(
        f"  job id {job.job_id()} -- waiting (this queues; minutes to hours)")
    result = job.result()
    seconds = time.perf_counter() - start

    hw = np.array([r.data.evs for r in result])

    diff = np.abs(hw - sim)
    # Shot noise on an expectation value is about 1/sqrt(shots).
    shot_noise = 1.0 / np.sqrt(SHOTS)
    within = float((diff <= 3 * shot_noise).mean())

    print(f"\n  max |hardware - simulator| = {diff.max():.4f}")
    print(f"  mean |hardware - simulator| = {diff.mean():.4f}")
    print(f"  shot noise (1/sqrt(shots))  = {shot_noise:.4f}")
    print(f"  {within:.1%} of values within 3x shot noise")

    write_json(RESULTS_DIR / "hardware.json", {
        "attempted": True, "completed": True,
        "backend": backend.name,
        "n_patients": int(len(X)), "n_qubits": N_QUBITS,
        "n_observables": len(ops), "shots": SHOTS,
        "job_id": job.job_id(),
        "queue_at_submit": int(status.pending_jobs),
        "circuit_depth_logical": int(depth_before),
        "circuit_depth_transpiled": int(depth_after),
        "seconds": seconds,
        "max_abs_difference": float(diff.max()),
        "mean_abs_difference": float(diff.mean()),
        "shot_noise": float(shot_noise),
        "fraction_within_3_shot_noise": within,
        "claim": ("The simulated circuit is the circuit that runs on hardware. "
                  "This is a validation of the encoding, not a performance "
                  "result, and it is not merged into metrics.json."),
        "seed": SEED,
    })
    print(f"\nOK: wrote {rel(RESULTS_DIR)}/hardware.json")
    print("This does NOT enter metrics.json. It is a validation, not a score.")


if __name__ == "__main__":
    main()
