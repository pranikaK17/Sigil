"""
Stages 6 and 7 -- Encoding and the projected quantum kernel.  [QUANTUM · QISKIT]

    python ml/src/quantum_kernel.py

Each patient's 12 selected markers become 12 qubits: marker value times the
bandwidth c becomes a Y-rotation, then a linear CZ chain entangles neighbours
so the state carries interactions between adjacent markers. We then read out
the Pauli X, Y and Z expectation values on every qubit, giving 36 numbers per
patient, and build an ordinary RBF kernel over those 36 numbers.

READ THIS BEFORE CHANGING ANYTHING HERE. Each patient goes through the circuit
exactly ONCE -- 801 circuit evaluations per fold, not one per pair. The naive
fidelity kernel evaluates a circuit for every (patient, training patient) pair
instead, and the gap is measured, not estimated: 801 evaluations vs 384,480 on
arm A (480x) and 12,722 vs 50,888,000 on arm C (4,000x). Quote the figure with
its arm; there is no single number. It is the most common way this stage is
written wrong, and it also
concentrates exponentially, which makes the kernel useless as it grows. If you
find yourself writing a loop over pairs that calls a circuit, stop.

FRAMEWORK: Qiskit. Built once as a parameterised QuantumCircuit and bound per
patient, then simulated exactly with Statevector -- no shot noise, no sampling
error. Aer is deliberately NOT a dependency: exact statevector simulation of 12
qubits is a 4096-amplitude vector, which plain Qiskit does quickly, and one
fewer package is one fewer thing that breaks on a teammate's laptop.

The same circuit object is what would be submitted to IBM hardware for the
Day 6 validation run. Nothing about the structure below is simulator-specific,
which is the point of writing it this way.

Qubit ordering: Qiskit Pauli labels are little-endian, so the operator acting
on qubit w is written with w trailing identities. get_pauli() builds those
labels rather than leaving anyone to get it wrong by hand -- a transposed
readout would silently scramble the projection and still produce a plausible
kernel.

Bandwidth c multiplies every rotation angle and it matters more than the choice
of circuit. It is swept over {0.05, 0.1, 0.2, 0.4, 0.7, 1.0} on Day 4 by
bandwidth.py; this script runs the mid value so the pipeline has a kernel to
work with today. Whatever value is used is recorded in the npz.

gamma for the RBF step comes from the median heuristic on the TRAINING
projections only, and the same gamma is then applied unchanged to calibration
and test -- like every other statistic in this pipeline.

Writes artifacts/grams/fold_k/pqk.npz  (K_tr, K_ca_tr, K_te_tr, c, gamma, seconds)

Expect to see: one line per fold reporting 801 circuit evaluations and a
wall-clock time in the seconds-to-low-minutes range. If a fold reports hundreds
of thousands of evaluations, the pairwise trap has been reintroduced.
"""

import json
import time

import numpy as np
from qiskit import QuantumCircuit
from qiskit.circuit import ParameterVector
from qiskit.quantum_info import Pauli, Statevector

from common import (CLEAN_DIR, GRAMS_DIR, PANELS_DIR, SEED, load_manifest,
                    need_file, rel, write_json)

N_QUBITS = 12            # one per selected marker; sealed panel size
BANDWIDTH = 0.2          # c -- the mid value of the sealed sweep set
SWEEP_VALUES = [0.05, 0.1, 0.2, 0.4, 0.7, 1.0]   # for Day 4's bandwidth.py
VARIANCE_FLOOR = 1e-10   # a projection dimension flatter than this carries nothing


def build_circuit(n_qubits=N_QUBITS):
    """The encoding circuit, parameterised once and reused for every patient.

    Building one circuit and binding parameters is much cheaper than
    constructing a fresh QuantumCircuit per row, and it keeps the structure
    identical across every patient by construction.
    """
    theta = ParameterVector("x", n_qubits)
    qc = QuantumCircuit(n_qubits)
    for w in range(n_qubits):
        qc.ry(theta[w], w)
    for w in range(n_qubits - 1):          # linear chain, not all-to-all
        qc.cz(w, w + 1)
    return qc, theta


def readout_operators(n_qubits=N_QUBITS):
    """36 single-qubit Pauli observables: X on each qubit, then Y, then Z.

    Qiskit Pauli strings are little-endian -- the RIGHTMOST character is
    qubit 0. So the operator on qubit w carries w trailing identities. The
    order here (all X, then all Y, then all Z) must stay fixed, because the
    projection columns are what the kernel and every downstream stage index.
    """
    ops = []
    for letter in ("X", "Y", "Z"):
        for w in range(n_qubits):
            label = "I" * (n_qubits - 1 - w) + letter + "I" * w
            ops.append(Pauli(label))
    return ops


def project(qc, theta, ops, X, c):
    """(n, 12) markers -> (n, 36) classical projection. One circuit run per row.

    One statevector simulation per patient, then 36 expectation values read off
    that single state. The circuit is evaluated once per patient and never per
    pair -- that is the whole design.
    """
    angles = c * np.asarray(X, dtype=np.float64)
    out = np.empty((angles.shape[0], len(ops)), dtype=np.float64)
    for i, row in enumerate(angles):
        state = Statevector.from_instruction(qc.assign_parameters(row))
        for j, op in enumerate(ops):
            out[i, j] = state.expectation_value(op).real
    return out


def rbf_from_projections(A, B, gamma):
    """exp(-gamma * squared distance) between two sets of projections."""
    d2 = (A * A).sum(1)[:, None] + (B * B).sum(1)[None, :] - 2.0 * (A @ B.T)
    np.maximum(d2, 0.0, out=d2)                  # kill tiny negative rounding
    return np.exp(-gamma * d2)


def main() -> None:
    manifest = load_manifest()
    qc, theta = build_circuit()
    ops = readout_operators()
    per_fold = []

    for k in range(manifest["n_folds"]):
        panel = need_file(PANELS_DIR / f"fold_{k}.json", "python ml/src/qubo_select.py")
        with open(panel) as fh:
            cols = json.load(fh)["selected_screened_idx"]

        d = np.load(need_file(CLEAN_DIR / f"fold_{k}" / "screened.npz",
                              "python ml/src/screen.py"), allow_pickle=True)
        Xtr, Xca, Xte = d["Xtr"][:, cols], d["Xca"][:, cols], d["Xte"][:, cols]

        if Xtr.shape[1] != N_QUBITS:
            raise SystemExit(f"fold {k}: panel has {Xtr.shape[1]} markers, expected {N_QUBITS}")

        start = time.perf_counter()
        Ptr = project(qc, theta, ops, Xtr, BANDWIDTH)
        Pca = project(qc, theta, ops, Xca, BANDWIDTH)
        Pte = project(qc, theta, ops, Xte, BANDWIDTH)
        n_evals = Xtr.shape[0] + Xca.shape[0] + Xte.shape[0]

        # A real-amplitude circuit (RY plus CZ only) has zero Y expectation on
        # every qubit, so 12 of the 36 dimensions are identically flat. Judged
        # on training rows and dropped, rather than left in to contribute
        # nothing to every distance.
        active = Ptr.var(axis=0) > VARIANCE_FLOOR
        Ptr, Pca, Pte = Ptr[:, active], Pca[:, active], Pte[:, active]

        # Median heuristic for gamma, on training projections only.
        dtr2 = ((Ptr[:, None, :] - Ptr[None, :, :]) ** 2).sum(-1)
        med = float(np.median(dtr2[np.triu_indices_from(dtr2, k=1)]))
        gamma = 1.0 / med if med > 0 else 1.0

        K_tr = rbf_from_projections(Ptr, Ptr, gamma)
        K_ca_tr = rbf_from_projections(Pca, Ptr, gamma)
        K_te_tr = rbf_from_projections(Pte, Ptr, gamma)
        seconds = time.perf_counter() - start

        out_dir = GRAMS_DIR / f"fold_{k}"
        out_dir.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(
            out_dir / "pqk.npz",
            K_tr=K_tr, K_ca_tr=K_ca_tr, K_te_tr=K_te_tr,
            P_tr=Ptr, P_ca=Pca, P_te=Pte,     # kept for OOD scoring in stage 12
            c=BANDWIDTH, gamma=gamma, seconds=seconds,
            n_circuit_evaluations=n_evals,
            active_dims=np.where(active)[0], seed=SEED,
        )

        # Off-diagonal spread. If this collapses toward zero the kernel has
        # concentrated and every patient looks equally similar to every other
        # -- the known failure mode, and worth seeing early.
        off = K_tr[np.triu_indices_from(K_tr, k=1)]
        print(f"fold {k}: {n_evals} circuit evaluations in {seconds:.1f}s  "
              f"(c={BANDWIDTH}, gamma={gamma:.4f}, {int(active.sum())}/36 active dims)")
        print(f"         kernel off-diagonal mean {off.mean():.3f}, sd {off.std():.4f}")

        per_fold.append({
            "fold": k, "c": BANDWIDTH, "gamma": gamma, "seconds": seconds,
            "n_circuit_evaluations": int(n_evals),
            "active_projection_dims": int(active.sum()),
            "kernel_offdiag_mean": float(off.mean()),
            "kernel_offdiag_sd": float(off.std()),
        })

    write_json(GRAMS_DIR / "kernel_summary.json", {
        "n_qubits": N_QUBITS, "bandwidth": BANDWIDTH, "sweep_values": SWEEP_VALUES,
        "framework": "qiskit",
        "simulator": "qiskit.quantum_info.Statevector (exact, no shot noise)",
        "encoding": "RY(c*x) per marker, linear CZ chain",
        "readout": "Pauli X/Y/Z expectation per qubit (36 dims, Y flat by construction)",
        "kernel": "RBF over projections, gamma by median heuristic on training rows",
        "circuit_evaluations": "one per patient",
        "fitted_on": "training rows only", "seed": SEED,
        "folds": per_fold,
    })
    print(f"\nOK: wrote {rel(GRAMS_DIR)}/fold_*/pqk.npz")
    print("Kernels are cached. Nothing downstream should recompute them.")


if __name__ == "__main__":
    main()
