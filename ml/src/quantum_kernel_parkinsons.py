"""
Stage 6B -- Projected quantum kernel, arm B (Parkinson's voice).

    python ml/src/quantum_kernel_parkinsons.py

Encodes each recording's 12 selected voice markers as RY rotations on 12
qubits, runs the circuit ONCE per recording, and reads 36 Pauli expectation
values off the resulting state. The kernel is then computed classically from
those projections.

ONE CIRCUIT EVALUATION PER RECORDING, NEVER PER PAIR. The pairwise fidelity
kernel is O(n^2) and is the trap this whole design exists to avoid. On this arm
n is small enough that the pairwise variant would have run, which is exactly
why it is worth saying out loud: we use the same O(n) path here as on arms A
and C so the three arms are comparable to each other, not just internally.

NO TRAINING CAP ON THIS ARM. Arm C caps training at 4,000 rows because 13,077
statevector simulations per fold is slow. Arm B has 453 training rows, so every
row is used and there is no subsample to share with the classical baselines.

The circuit, bandwidth, readout operators and gamma heuristic are IMPORTED from
quantum_kernel.py rather than restated. If the encoding is ever changed, all
three arms change together and cannot silently drift apart.

Reads  artifacts/panels/parkinsons_fold_k.json
       artifacts/clean/parkinsons/fold_k/data.npz
Writes artifacts/grams/parkinsons_fold_k/pqk.npz
       artifacts/grams/parkinsons_kernel_summary.json

Expect to see: one line per fold, 756 circuit evaluations each, a few seconds
per fold, and an off-diagonal mean well away from 0. If that mean collapses
toward zero the kernel has concentrated and nothing downstream will learn.
"""

import json
import time

import numpy as np

from common import (GRAMS_DIR, MANIFEST_PARKINSONS, PANELS_DIR, PARKINSONS_DIR,
                    SEED, need_file, rel, write_json)
from quantum_kernel import (BANDWIDTH, N_QUBITS, SWEEP_VALUES, VARIANCE_FLOOR,
                            build_circuit, project, rbf_from_projections,
                            readout_operators)


def main() -> None:
    manifest_path = need_file(MANIFEST_PARKINSONS, "python ml/src/make_folds.py")
    with open(manifest_path) as fh:
        manifest = json.load(fh)

    qc, theta = build_circuit()
    ops = readout_operators()
    per_fold = []

    print(f"Arm B trainable-free kernel: {N_QUBITS} qubits, c={BANDWIDTH}, "
          f"{len(ops)} readout operators\n")

    for k in range(manifest["n_folds"]):
        panel_path = need_file(PANELS_DIR / f"parkinsons_fold_{k}.json",
                               "python ml/src/qubo_select_parkinsons.py")
        with open(panel_path) as fh:
            cols = json.load(fh)["selected_screened_idx"]

        d = np.load(need_file(PARKINSONS_DIR / f"fold_{k}" / "data.npz",
                              "python ml/src/clean_parkinsons.py"), allow_pickle=True)
        Xtr, Xca, Xte = d["Xtr"][:, cols], d["Xca"][:, cols], d["Xte"][:, cols]

        if Xtr.shape[1] != N_QUBITS:
            raise SystemExit(f"fold {k}: panel has {Xtr.shape[1]} markers, "
                             f"expected {N_QUBITS}")

        start = time.perf_counter()
        Ptr = project(qc, theta, ops, Xtr, BANDWIDTH)
        Pca = project(qc, theta, ops, Xca, BANDWIDTH)
        Pte = project(qc, theta, ops, Xte, BANDWIDTH)
        n_evals = Xtr.shape[0] + Xca.shape[0] + Xte.shape[0]

        # RY + CZ is a real-amplitude circuit, so every Y expectation is
        # identically zero. Those 12 dimensions are judged flat on TRAINING
        # rows and dropped, rather than left in to add nothing to every
        # distance. Judging them on training rows only is the same rule that
        # governs every other statistic in this project.
        active = Ptr.var(axis=0) > VARIANCE_FLOOR
        Ptr, Pca, Pte = Ptr[:, active], Pca[:, active], Pte[:, active]

        # Median heuristic for gamma, computed on training projections only.
        dtr2 = ((Ptr[:, None, :] - Ptr[None, :, :]) ** 2).sum(-1)
        med = float(np.median(dtr2[np.triu_indices_from(dtr2, k=1)]))
        gamma = 1.0 / med if med > 0 else 1.0

        K_tr = rbf_from_projections(Ptr, Ptr, gamma)
        K_ca_tr = rbf_from_projections(Pca, Ptr, gamma)
        K_te_tr = rbf_from_projections(Pte, Ptr, gamma)
        seconds = time.perf_counter() - start

        out_dir = GRAMS_DIR / f"parkinsons_fold_{k}"
        out_dir.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(
            out_dir / "pqk.npz",
            K_tr=K_tr, K_ca_tr=K_ca_tr, K_te_tr=K_te_tr,
            P_tr=Ptr, P_ca=Pca, P_te=Pte,
            c=BANDWIDTH, gamma=gamma, seconds=seconds,
            n_circuit_evaluations=n_evals,
            active_dims=np.where(active)[0], seed=SEED,
        )

        off = K_tr[np.triu_indices_from(K_tr, k=1)]
        print(f"fold {k}: {n_evals} circuit evaluations in {seconds:.1f}s  "
              f"(c={BANDWIDTH}, gamma={gamma:.4f}, "
              f"{int(active.sum())}/{len(ops)} active dims)")
        print(f"         {Xtr.shape[0]} train / {Xca.shape[0]} calib / "
              f"{Xte.shape[0]} test")
        print(f"         kernel off-diagonal mean {off.mean():.3f}, "
              f"sd {off.std():.4f}")

        per_fold.append({
            "fold": k, "c": BANDWIDTH, "gamma": gamma, "seconds": seconds,
            "n_circuit_evaluations": int(n_evals),
            "active_projection_dims": int(active.sum()),
            "n_train": int(Xtr.shape[0]),
            "n_calib": int(Xca.shape[0]),
            "n_test": int(Xte.shape[0]),
            "kernel_offdiag_mean": float(off.mean()),
            "kernel_offdiag_sd": float(off.std()),
        })

    write_json(GRAMS_DIR / "parkinsons_kernel_summary.json", {
        "arm": "B",
        "dataset": "Parkinson's voice recordings",
        "n_qubits": N_QUBITS, "bandwidth": BANDWIDTH,
        "sweep_values": SWEEP_VALUES,
        "framework": "qiskit",
        "simulator": "qiskit.quantum_info.Statevector (exact, no shot noise)",
        "encoding": "RY(c*x) per marker, linear CZ chain",
        "readout": "Pauli X/Y/Z expectation per qubit (36 dims, Y flat by construction)",
        "kernel": "RBF over projections, gamma by median heuristic on training rows",
        "circuit_evaluations": "one per recording",
        "train_cap": None,
        "cap_rationale": "no cap needed -- 453 training rows per fold",
        "split_note": "grouped by subject id; no subject spans two splits",
        "fitted_on": "training rows only", "seed": SEED,
        "folds": per_fold,
    })

    total = sum(f["n_circuit_evaluations"] for f in per_fold)
    secs = sum(f["seconds"] for f in per_fold)
    print(f"\n{total} circuit evaluations across {manifest['n_folds']} folds "
          f"in {secs:.1f}s")
    print(f"OK: wrote {rel(GRAMS_DIR)}/parkinsons_fold_*/pqk.npz")
    print("Kernels are cached. Nothing downstream should recompute them.")


if __name__ == "__main__":
    main()
