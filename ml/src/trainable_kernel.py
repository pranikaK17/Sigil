"""
Stage 6b -- Trainable quantum kernel, arm A.  THE SEALED COMPARISON DEPENDS ON THIS.

    python ml/src/trainable_kernel.py

commitment/protocol.yaml names `quantum_svm_trained` as the quantum side of
the primary comparison. That model cannot exist until this script runs. While
it is missing, significance.py correctly reports the sealed test as "not
computable" and falls back to a labelled substitute. Running this removes the
deviation and lets the sealed comparison be computed as written.

WHAT IS TRAINED
Per docs/PIPELINE.md: additional RZ/RY rotations with learnable theta of shape
(2, 12, 2) -- 2 layers x 12 qubits x 2 rotations = 48 parameters -- stacked on
top of the same RY data encoding the fixed kernel uses.

    data:      RY(c * x_w) on each qubit w
    layer l:   RZ(theta[l,w,0]), RY(theta[l,w,1]) on each qubit, then a CZ chain

With theta = 0 the RZ/RY rotations are identity, so the trained kernel starts
exactly at the fixed kernel and can only improve on the training objective.
That is deliberate: it makes "did training help?" a fair question.

HOW IT IS TRAINED -- kernel-target alignment (KTA)
Alignment measures how much a kernel already looks like the ideal
same-label/different-label similarity structure:

    A(K) = <K, yy'> / (||K||_F * ||yy'||_F)      y centred to +-1

Higher is better. It is maximised with SPSA, which needs only TWO objective
evaluations per step no matter how many parameters there are -- the reason 48
parameters are affordable when each evaluation costs one circuit simulation
per patient.

FITTED ON TRAINING ROWS ONLY. The alignment objective never sees a calibration
or test label. The optimiser runs on a seeded subsample of training rows
(ALIGN_ROWS) purely for speed; the final kernel is then built over every row.

Reads  artifacts/panels/fold_k.json, artifacts/clean/fold_k/screened.npz
Writes artifacts/grams/fold_k/theta_trained.npz  -- same keys as pqk.npz, plus
       theta and the alignment history, so quantum_svm.py reads it unchanged.

Expect to see: per fold, the alignment before and after training. If "after" is
not higher than "before", training did nothing and that is a reportable result,
not a bug to hide.
"""

import json
import time

import numpy as np
from qiskit import QuantumCircuit
from qiskit.circuit import ParameterVector
from qiskit.quantum_info import Pauli, Statevector

from common import (CLEAN_DIR, GRAMS_DIR, PANELS_DIR, SEED, load_manifest,
                    need_file, rel, write_json)
from quantum_kernel import (BANDWIDTH, N_QUBITS, VARIANCE_FLOOR,
                            rbf_from_projections, readout_operators)

N_LAYERS = 2                 # theta is (N_LAYERS, N_QUBITS, 2)
ALIGN_ROWS = 160             # training rows used for the alignment objective
SPSA_STEPS = 60
# Sized against the landscape rather than guessed: a random-theta probe showed
# alignment varying between 0.500 and 0.579 at sd ~= 0.2-0.5, so a perturbation
# an order of magnitude smaller than that would sit inside the numerical noise
# and the gradient estimate would be meaningless.
SPSA_A = 0.60                # step size
SPSA_C = 0.20                # perturbation size


def build_trainable_circuit(n_qubits=N_QUBITS, n_layers=N_LAYERS):
    """Data-encoding RY, then n_layers of trainable RZ/RY plus a CZ chain.

    Returns (circuit, data_params, theta_params). theta_params is flat; the
    caller reshapes to (n_layers, n_qubits, 2).
    """
    x = ParameterVector("x", n_qubits)
    t = ParameterVector("t", n_layers * n_qubits * 2)
    qc = QuantumCircuit(n_qubits)

    # --- exactly the fixed circuit: data encoding, then ONE CZ chain ---
    for w in range(n_qubits):
        qc.ry(x[w], w)
    for w in range(n_qubits - 1):
        qc.cz(w, w + 1)

    # --- trainable rotations, EACH FOLLOWED BY ITS OWN CZ CHAIN ---
    #
    # The rotations must sit BETWEEN entanglers. An earlier version placed
    # them all after the final CZ chain, which looks equivalent and is not.
    # Single-qubit rotations applied after the last entangler act as a local
    # SO(3) rotation of each qubit's Bloch vector, so the projection
    # transforms as P -> P R with R orthogonal. Orthogonal maps PRESERVE
    # Euclidean distances; the RBF kernel depends on nothing but those
    # distances; so the kernel was EXACTLY invariant to theta. The projections
    # moved -- by 0.87 at theta=0.4, which a test happily confirmed -- while
    # the kernel could not move at all. Alignment came back identical to five
    # decimal places at every theta tried, up to sd=2.0, and all 48 parameters
    # were provably dead.
    #
    # Interleaving fixes it: rotations placed before an entangler change what
    # the CZ chain entangles, so the reduced single-qubit states, and the
    # distances between them, genuinely change.
    #
    # The theta=0 property survives. CZ is its own inverse, so the base chain
    # plus n_layers further chains is (1 + n_layers) chains, which for EVEN
    # n_layers reduces to exactly one -- the fixed circuit.
    if n_layers % 2 != 0:
        raise ValueError(
            f"n_layers must be even so the CZ chains reduce to the fixed "
            f"circuit's single chain at theta=0; got {n_layers}")

    i = 0
    for _ in range(n_layers):
        for w in range(n_qubits):
            qc.rz(t[i], w); i += 1
            qc.ry(t[i], w); i += 1
        for w in range(n_qubits - 1):
            qc.cz(w, w + 1)

    return qc, x, t


def project(qc, x, t, ops, X, theta, c):
    """(n, 12) markers -> (n, 36) projections at a given theta.

    One statevector simulation per patient, never per pair -- the same rule the
    fixed kernel follows.
    """
    angles = c * np.asarray(X, dtype=np.float64)
    out = np.empty((angles.shape[0], len(ops)), dtype=np.float64)
    binding = {p: v for p, v in zip(t, theta)}
    for i, row in enumerate(angles):
        bound = qc.assign_parameters({**binding, **{p: v for p, v in zip(x, row)}})
        state = Statevector.from_instruction(bound)
        for j, op in enumerate(ops):
            out[i, j] = state.expectation_value(op).real
    return out


def alignment(K, y):
    """Kernel-target alignment against the ideal +-1 label structure."""
    yc = np.where(np.asarray(y) > 0, 1.0, -1.0)
    T = np.outer(yc, yc)
    denom = np.linalg.norm(K) * np.linalg.norm(T)
    return float((K * T).sum() / denom) if denom > 0 else 0.0


def align_at(theta, qc, x, t, ops, Xa, ya, c):
    """The objective: alignment of the RBF kernel built at this theta."""
    P = project(qc, x, t, ops, Xa, theta, c)
    active = P.var(axis=0) > VARIANCE_FLOOR
    if active.sum() == 0:
        return 0.0
    P = P[:, active]
    d2 = ((P[:, None, :] - P[None, :, :]) ** 2).sum(-1)
    med = float(np.median(d2[np.triu_indices_from(d2, k=1)]))
    gamma = 1.0 / med if med > 0 else 1.0
    return alignment(rbf_from_projections(P, P, gamma), ya)


def spsa(theta0, objective, steps=SPSA_STEPS, a=SPSA_A, c=SPSA_C, seed=SEED):
    """Maximise `objective` by SPSA. Two evaluations per step, any dimension.

    Returns (best_theta, history). The best theta ever SEEN is returned, not
    the last one visited -- SPSA is stochastic and the final step is not
    necessarily the best.
    """
    rng = np.random.default_rng(seed)
    theta = theta0.copy()
    best_theta, best_val = theta.copy(), objective(theta)
    history = [best_val]

    for k in range(steps):
        ak = a / (k + 1 + 10) ** 0.602
        ck = c / (k + 1) ** 0.101
        delta = rng.choice([-1.0, 1.0], size=theta.shape)

        plus = objective(theta + ck * delta)
        minus = objective(theta - ck * delta)
        # Ascent: we are maximising, so step along the positive gradient.
        ghat = (plus - minus) / (2.0 * ck) * delta
        theta = theta + ak * ghat

        value = objective(theta)
        history.append(value)
        if value > best_val:
            best_val, best_theta = value, theta.copy()

    return best_theta, history, best_val


def main() -> None:
    manifest = load_manifest()
    qc, x, t = build_trainable_circuit()
    ops = readout_operators()
    n_params = N_LAYERS * N_QUBITS * 2

    print(f"Trainable kernel: {n_params} parameters "
          f"({N_LAYERS} layers x {N_QUBITS} qubits x 2 rotations), "
          f"SPSA {SPSA_STEPS} steps, alignment on {ALIGN_ROWS} training rows")
    print("theta starts at 0, which reproduces the fixed kernel exactly.\n")

    per_fold = []

    for k in range(manifest["n_folds"]):
        panel = need_file(PANELS_DIR / f"fold_{k}.json", "python ml/src/qubo_select.py")
        with open(panel) as fh:
            cols = json.load(fh)["selected_screened_idx"]

        d = np.load(need_file(CLEAN_DIR / f"fold_{k}" / "screened.npz",
                              "python ml/src/screen.py"), allow_pickle=True)
        clean = np.load(need_file(CLEAN_DIR / f"fold_{k}" / "data.npz",
                                  "python ml/src/clean.py"), allow_pickle=True)

        Xtr, Xca, Xte = d["Xtr"][:, cols], d["Xca"][:, cols], d["Xte"][:, cols]
        ytr = clean["ytr"]

        # Alignment subsample -- training rows only, seeded, class-balanced by
        # taking the same proportion from each class.
        rng = np.random.default_rng(SEED + k)
        if len(ytr) > ALIGN_ROWS:
            take = []
            for label in np.unique(ytr):
                pool = np.where(ytr == label)[0]
                n_label = max(1, int(round(ALIGN_ROWS * len(pool) / len(ytr))))
                take.append(rng.choice(pool, size=min(n_label, len(pool)), replace=False))
            sub = np.sort(np.concatenate(take))
        else:
            sub = np.arange(len(ytr))
        Xa, ya = Xtr[sub], ytr[sub]

        start = time.perf_counter()
        theta0 = np.zeros(n_params)
        objective = lambda th: align_at(th, qc, x, t, ops, Xa, ya, BANDWIDTH)

        before = objective(theta0)
        theta, history, after = spsa(theta0, objective, seed=SEED + k)

        # Final kernel at the trained theta, over every row of the fold.
        Ptr = project(qc, x, t, ops, Xtr, theta, BANDWIDTH)
        Pca = project(qc, x, t, ops, Xca, theta, BANDWIDTH)
        Pte = project(qc, x, t, ops, Xte, theta, BANDWIDTH)
        n_evals = len(Xtr) + len(Xca) + len(Xte)

        active = Ptr.var(axis=0) > VARIANCE_FLOOR
        Ptr, Pca, Pte = Ptr[:, active], Pca[:, active], Pte[:, active]

        d2 = ((Ptr[:, None, :] - Ptr[None, :, :]) ** 2).sum(-1)
        med = float(np.median(d2[np.triu_indices_from(d2, k=1)]))
        gamma = 1.0 / med if med > 0 else 1.0

        K_tr = rbf_from_projections(Ptr, Ptr, gamma)
        K_ca_tr = rbf_from_projections(Pca, Ptr, gamma)
        K_te_tr = rbf_from_projections(Pte, Ptr, gamma)
        seconds = time.perf_counter() - start

        out_dir = GRAMS_DIR / f"fold_{k}"
        out_dir.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(
            out_dir / "theta_trained.npz",
            K_tr=K_tr, K_ca_tr=K_ca_tr, K_te_tr=K_te_tr,
            P_tr=Ptr, P_ca=Pca, P_te=Pte,
            c=BANDWIDTH, gamma=gamma, seconds=seconds,
            n_circuit_evaluations=n_evals,
            active_dims=np.where(active)[0],
            theta=theta.reshape(N_LAYERS, N_QUBITS, 2),
            alignment_history=np.array(history),
            alignment_before=before, alignment_after=after,
            align_rows=len(ya), spsa_steps=SPSA_STEPS,
            seed=SEED,
        )

        moved = after - before
        verdict = "improved" if moved > 1e-6 else "no improvement"
        print(f"fold {k}: alignment {before:.4f} -> {after:.4f} ({moved:+.4f}, {verdict})")
        print(f"         {n_evals} circuit evaluations for the final kernel, "
              f"{seconds:.0f}s total, {int(active.sum())}/36 active dims")

        per_fold.append({
            "fold": k, "alignment_before": before, "alignment_after": after,
            "alignment_gain": moved, "gamma": gamma, "seconds": seconds,
            "n_circuit_evaluations": int(n_evals),
            "active_projection_dims": int(active.sum()),
        })

    gains = [f["alignment_gain"] for f in per_fold]
    write_json(GRAMS_DIR / "trained_kernel_summary.json", {
        "arm": "A",
        "n_layers": N_LAYERS, "n_qubits": N_QUBITS, "n_parameters": n_params,
        "optimiser": f"SPSA, {SPSA_STEPS} steps",
        "objective": "kernel-target alignment",
        "align_rows": ALIGN_ROWS,
        "fitted_on": "training rows only",
        "theta_init": "zeros -- reproduces the fixed kernel exactly",
        "bandwidth_c": BANDWIDTH, "seed": SEED,
        "mean_alignment_gain": float(np.mean(gains)),
        "folds": per_fold,
    })

    print(f"\nmean alignment gain {np.mean(gains):+.4f} across {len(gains)} folds")
    print(f"OK: wrote {rel(GRAMS_DIR)}/fold_*/theta_trained.npz")
    print("\nNow run quantum_svm.py -- it will score quantum_svm_trained, and the")
    print("SEALED primary comparison becomes computable for the first time.")


if __name__ == "__main__":
    main()
