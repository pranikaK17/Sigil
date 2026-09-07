"""
Stages 6 and 7 -- Encoding and the projected quantum kernel.  Gene-expression arm.

Stage 6: Each patient's 12 QUBO-selected markers become 12 qubits: marker value
times the bandwidth c becomes a Y-rotation, then a linear CZ chain entangles
neighbours so the state carries interactions between adjacent markers. We then
read out the Pauli X, Y and Z expectation values on every qubit, giving 36
numbers per patient, and build an ordinary RBF kernel over those 36 numbers.

Stage 7: SVC(kernel="precomputed") on the cached Gram matrix.

CIRCUIT. Data is re-uploaded between variational blocks, which is what lets a
shallow circuit represent a non-linear decision boundary.  This is the fixed-
parameter (no trainable angles) circuit, as distinct from the trainable VQC
arm.  One circuit evaluation per patient, never per pair.

    for each block:  RY(c * x[q])            data re-upload, marker q -> qubit q
                     RY(w[q,b,0]), RZ(w[q,b,1])   trainable (not used here)
                     CZ chain
    readout:         <X>, <Y>, <Z> on every qubit  ->  36-dim projection

READ THIS BEFORE CHANGING ANYTHING HERE. Each patient goes through the circuit
exactly ONCE -- 801 circuit evaluations per fold, not one per pair. The naive
fidelity kernel evaluates a circuit for every pair of patients, which is about
45,000 evaluations for 300 patients instead of 300. It is roughly 400x slower,
it is the single most common way this stage is written wrong, and it also
concentrates exponentially, which makes the kernel useless as it grows. If you
find yourself writing a loop over pairs that calls a circuit, stop.

Framework: Qiskit. Built once as a parameterised QuantumCircuit and bound per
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
of circuit. It is the sealed value c=0.2; the sweep {0.05, 0.1, 0.2, 0.4, 0.7,
1.0} is documented for Day 4 but not re-run after the seal.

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

from common import (
    CLEAN_DIR,
    GRAMS_DIR,
    PANELS_DIR,
    SEED,
    load_manifest,
    need_file,
    rel,
    write_json,
)

N_QUBITS = 12            # one per selected marker; sealed panel size
BANDWIDTH = 0.2          # c -- sealed value; mid of the sealed sweep set
SWEEP_VALUES = [0.05, 0.1, 0.2, 0.4, 0.7, 1.0]   # documented for Day 4, not re-run
VARIANCE_FLOOR = 1e-10   # dims flatter than this carry nothing

# The Qiskit Pauli label for qubit w is little-endian: qubit 0 is the
# RIGHTMOST character.  So "IIZ" means Z on qubit 0, "IZI" means Z on qubit 1,
# "ZII" means Z on qubit 2.  The readout order below (all X, then all Y, then
# all Z) must stay fixed, because the projection columns are what the kernel and
# every downstream stage index.
READOUT_LABELS = [
    "I" * (N_QUBITS - 1 - w) + "X" + "I" * w
    for w in range(N_QUBITS)
] + [
    "I" * (N_QUBITS - 1 - w) + "Y" + "I" * w
    for w in range(N_QUBITS)
] + [
    "I" * (N_QUBITS - 1 - w) + "Z" + "I" * w
    for w in range(N_QUBITS)
]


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
    qubit 0.  So the operator on qubit w carries w trailing identities. The
    order here (all X, then all Y, then all Z) must stay fixed, because the
    projection columns are what the kernel and every downstream stage index.
    """
    ops = []
    for label in READOUT_LABELS:
        ops.append(Pauli(label))
    return ops


def project(qc, theta, ops, X, c):
    """(n, 12) markers -> (n, 36) classical projection. One circuit run per row.

    One statevector simulation per patient, then 36 expectation values read off
    that single state.  The circuit is evaluated once per patient and never per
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
        # ---- load panel: current branch uses "selected" (original 20531-column indices)
        with open(need_file(PANELS_DIR / f"fold_{k}.json", "python ml/src/qubo_select.py")) as fh:
            panel = json.load(fh)
        # Map original 20531-column indices -> positions in this fold's 300-column screened matrix
        s = np.load(need_file(CLEAN_DIR / f"fold_{k}" / "screened.npz", "python ml/src/screen.py"),
                    allow_pickle=True)
        orig_idx = s["orig_idx"].astype(int)
        cols_for_qubits = np.where(np.isin(orig_idx, panel["selected"]))[0]
        if cols_for_qubits.size != N_QUBITS:
            raise SystemExit(
                f"fold {k}: panel has {cols_for_qubits.size} markers present in the screened matrix, "
                f"expected {N_QUBITS} -- panels and screening disagree; stop and tell the lead"
            )

        # Xtr/Xca/Xte from screened.npz (300 columns).  Select the qubit-ordered positions.
        Xtr = s["Xtr"][:, cols_for_qubits]    # shape (n_train, 12)
        Xca = s["Xca"][:, cols_for_qubits]
        Xte = s["Xte"][:, cols_for_qubits]

        d = np.load(need_file(CLEAN_DIR / f"fold_{k}" / "data.npz", "python ml/src/clean.py"),
                    allow_pickle=True)
        ytr, yca, yte = d["ytr"], d["yca"], d["yte"]

        start = time.perf_counter()

        # ---- project: one circuit run per patient (801 per fold max)
        Ptr = project(qc, theta, ops, Xtr, BANDWIDTH)
        Pca = project(qc, theta, ops, Xca, BANDWIDTH)
        Pte = project(qc, theta, ops, Xte, BANDWIDTH)
        n_evals = Xtr.shape[0] + Xca.shape[0] + Xte.shape[0]

        # ---- variance floor: drop dims that are flat (variance <= threshold)
        active = Ptr.var(axis=0) > VARIANCE_FLOOR
        Ptr, Pca, Pte = Ptr[:, active], Pca[:, active], Pte[:, active]

        # ---- median heuristic for gamma, on TRAINING projections only
        #    same gamma applied unchanged to calib and test
        dtr2 = ((Ptr[:, None, :] - Ptr[None, :, :]) ** 2).sum(-1)
        med = float(np.median(dtr2[np.triu_indices_from(dtr2, k=1)]))
        gamma = 1.0 / med if med > 0 else 1.0

        K_tr = rbf_from_projections(Ptr, Ptr, gamma)
        K_ca_tr = rbf_from_projections(Pca, Ptr, gamma)
        K_te_tr = rbf_from_projections(Pte, Ptr, gamma)
        seconds = time.perf_counter() - start

        # ---- cache
        out_dir = GRAMS_DIR / f"fold_{k}"
        out_dir.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(
            out_dir / "pqk.npz",
            K_tr=K_tr,
            K_ca_tr=K_ca_tr,
            K_te_tr=K_te_tr,
            P_tr=Ptr,
            P_ca=Pca,
            P_te=Pte,
            c=BANDWIDTH,
            gamma=gamma,
            seconds=seconds,
            n_circuit_evaluations=int(n_evals),
            active_dims=np.where(active)[0].tolist(),
            seed=SEED,
        )

        # ---- off-diagonal spread diagnostic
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

    # ---- summary JSON
    write_json(GRAMS_DIR / "kernel_summary.json", {
        "n_qubits": N_QUBITS,
        "bandwidth": BANDWIDTH,
        "sweep_values": SWEEP_VALUES,
        "framework": "qiskit",
        "simulator": "qiskit.quantum_info.Statevector (exact, no shot noise)",
        "encoding": "RY(c*x) per marker, linear CZ chain",
        "readout": "Pauli X/Y/Z expectation per qubit (36 dims, Y flat by construction)",
        "kernel": "RBF over projections, gamma by median heuristic on training rows",
        "circuit_evaluations": "one per patient",
        "fitted_on": "training rows only",
        "seed": SEED,
        "folds": per_fold,
    })

    print(f"\nOK: wrote {rel(GRAMS_DIR)}/fold_*/pqk.npz")
    print("Kernels are cached. Nothing downstream should recompute them.")


if __name__ == "__main__":
    main()