"""
Stage 6bC -- Trainable quantum kernel, arm C (PTB-XL ECG).

    python ml/src/trainable_kernel_ptbxl.py

Arm C carries the primary comparison, and commitment/protocol.yaml names
`quantum_svm_trained` as the quantum side of it. Without this script that model
does not exist on arm C, significance.py reports the sealed test as "not
computable", and the headline arm falls back to a labelled substitute. This is
what closes that gap.

Everything is imported from trainable_kernel.py -- the circuit, the alignment
objective, SPSA -- so there is one trainable circuit in this repository and the
arms cannot drift. Only the paths and the training cap differ.

THE SAME CAP AS THE FIXED KERNEL. quantum_kernel_ptbxl.py subsamples training
to 4,000 rows and writes those indices into pqk.npz. This reads that same
subsample rather than drawing its own, so the trained and fixed arms are built
on identical rows and a difference between them is the training, not the data.

Reads  artifacts/panels/ptbxl_fold_k.json
       artifacts/clean/ptbxl/fold_k/data.npz
       artifacts/grams/ptbxl_fold_k/pqk.npz   (for the shared subsample)
Writes artifacts/grams/ptbxl_fold_k/theta_trained.npz
       artifacts/grams/ptbxl_trained_kernel_summary.json

Expect to see: alignment before and after per fold. If "after" is not higher,
training did nothing on this arm and that is a reportable result.
"""

import json
import time

import numpy as np
from sklearn.metrics.pairwise import euclidean_distances

from common import (GRAMS_DIR, MANIFEST_PTBXL, PANELS_DIR, PTBXL_DIR, SEED,
                    need_file, rel, write_json)
from quantum_kernel import BANDWIDTH, N_QUBITS, VARIANCE_FLOOR, rbf_from_projections, readout_operators
from trainable_kernel import (ALIGN_ROWS, N_LAYERS, SPSA_STEPS, align_at,
                              build_trainable_circuit, project, spsa)

MEDIAN_SAMPLE = 2000     # matches quantum_kernel_ptbxl.py


def main() -> None:
    with open(need_file(MANIFEST_PTBXL, "python ml/src/make_folds.py")) as fh:
        manifest = json.load(fh)

    qc, x, t = build_trainable_circuit()
    ops = readout_operators()
    n_params = N_LAYERS * N_QUBITS * 2

    print(f"Arm C trainable kernel: {n_params} parameters, SPSA {SPSA_STEPS} steps, "
          f"alignment on {ALIGN_ROWS} training rows")
    print("theta starts at 0, which reproduces the fixed kernel exactly.\n")

    per_fold = []

    for k in range(manifest["n_folds"]):
        with open(need_file(PANELS_DIR / f"ptbxl_fold_{k}.json",
                            "python ml/src/qubo_select_ptbxl.py")) as fh:
            cols = json.load(fh)["selected_screened_idx"]

        clean = np.load(need_file(PTBXL_DIR / f"fold_{k}" / "data.npz",
                                  "python ml/src/clean_ptbxl.py"), allow_pickle=True)
        g = np.load(need_file(GRAMS_DIR / f"ptbxl_fold_{k}" / "pqk.npz",
                              "python ml/src/quantum_kernel_ptbxl.py"), allow_pickle=True)

        # The SHARED subsample -- read, never re-drawn.
        sub = g["train_subsample"]
        Xtr = clean["Xtr"][:, cols][sub]
        ytr = clean["ytr"][sub]
        Xca, Xte = clean["Xca"][:, cols], clean["Xte"][:, cols]

        # Alignment subsample, stratified, training rows only.
        rng = np.random.default_rng(SEED + k)
        take = []
        for label in np.unique(ytr):
            pool = np.where(ytr == label)[0]
            n_label = max(1, int(round(ALIGN_ROWS * len(pool) / len(ytr))))
            take.append(rng.choice(pool, size=min(n_label, len(pool)), replace=False))
        asub = np.sort(np.concatenate(take))
        Xa, ya = Xtr[asub], ytr[asub]

        start = time.perf_counter()
        theta0 = np.zeros(n_params)
        objective = lambda th: align_at(th, qc, x, t, ops, Xa, ya, BANDWIDTH)

        before = objective(theta0)
        theta, history, after = spsa(theta0, objective, seed=SEED + k)

        Ptr = project(qc, x, t, ops, Xtr, theta, BANDWIDTH)
        Pca = project(qc, x, t, ops, Xca, theta, BANDWIDTH)
        Pte = project(qc, x, t, ops, Xte, theta, BANDWIDTH)
        n_evals = len(Xtr) + len(Xca) + len(Xte)

        active = Ptr.var(axis=0) > VARIANCE_FLOOR
        Ptr, Pca, Pte = Ptr[:, active], Pca[:, active], Pte[:, active]

        # Median heuristic without the n x n x d tensor, as on the fixed arm.
        m = min(MEDIAN_SAMPLE, Ptr.shape[0])
        sample = (Ptr[np.random.default_rng(SEED).choice(Ptr.shape[0], m, replace=False)]
                  if m < Ptr.shape[0] else Ptr)
        dist = euclidean_distances(sample, sample, squared=True)
        med = float(np.median(dist[np.triu_indices_from(dist, k=1)]))
        gamma = 1.0 / med if med > 0 else 1.0

        K_tr = rbf_from_projections(Ptr, Ptr, gamma)
        K_ca_tr = rbf_from_projections(Pca, Ptr, gamma)
        K_te_tr = rbf_from_projections(Pte, Ptr, gamma)
        seconds = time.perf_counter() - start

        out_dir = GRAMS_DIR / f"ptbxl_fold_{k}"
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
            train_subsample=sub, ytr_capped=ytr,
            align_rows=len(ya), spsa_steps=SPSA_STEPS, seed=SEED,
        )

        moved = after - before
        print(f"fold {k}: alignment {before:.4f} -> {after:.4f} ({moved:+.4f}, "
              f"{'improved' if moved > 1e-6 else 'no improvement'})")
        print(f"         {n_evals} circuit evaluations, {seconds:.0f}s, "
              f"{int(active.sum())}/36 active dims")

        per_fold.append({"fold": k, "alignment_before": before,
                         "alignment_after": after, "alignment_gain": moved,
                         "gamma": gamma, "seconds": seconds,
                         "n_circuit_evaluations": int(n_evals),
                         "active_projection_dims": int(active.sum())})

    gains = [f["alignment_gain"] for f in per_fold]
    write_json(GRAMS_DIR / "ptbxl_trained_kernel_summary.json", {
        "arm": "C", "n_layers": N_LAYERS, "n_qubits": N_QUBITS,
        "n_parameters": n_params,
        "optimiser": f"SPSA, {SPSA_STEPS} steps",
        "objective": "kernel-target alignment",
        "align_rows": ALIGN_ROWS,
        "fitted_on": "training rows only, on the same capped subsample as the fixed kernel",
        "theta_init": "zeros -- reproduces the fixed kernel exactly",
        "bandwidth_c": BANDWIDTH, "seed": SEED,
        "mean_alignment_gain": float(np.mean(gains)),
        "folds": per_fold,
    })
    print(f"\nmean alignment gain {np.mean(gains):+.4f} across {len(gains)} folds")
    print(f"OK: wrote {rel(GRAMS_DIR)}/ptbxl_fold_*/theta_trained.npz")
    print("\nRun quantum_svm_ptbxl.py, then bootstrap_ci.py and significance.py.")
    print("The SEALED comparison then becomes computable on the headline arm.")


if __name__ == "__main__":
    main()
