"""
Stage 6D-t -- Trainable quantum kernel, arm D (TCGA breast cancer subtype).

    python ml/src/trainable_kernel_brca.py

Learns the circuit's rotation angles instead of fixing them. The objective is
KERNEL-TARGET ALIGNMENT: how well the kernel matrix agrees with the ideal
"same label = similar" matrix. SPSA optimises it, on TRAINING rows only.

WHY theta STARTS AT ZERO. A zero theta reproduces the fixed kernel exactly, so
the trained arm can never start worse than the fixed one and any difference
between them is attributable to the optimisation and nothing else. If the gain
comes out near zero, that is a finding about the data, not a bug -- report it.
On arm C the learned angles bought about 1e-4 and the trained kernel scored
0.8089 against the fixed 0.8088. Expect the same shape here and say so.

THE ALIGNMENT SUBSAMPLE IS NOT THE TRAINING SET. SPSA re-evaluates the kernel
at every step, so the objective is computed on a stratified subsample of
training rows (ALIGN_ROWS). The FINAL kernel is then built over every row. This
is why the recorded n_circuit_evaluations counts only the final rebuild and not
the search -- do not quote it as the total cost of this stage.

Everything is imported from trainable_kernel.py so arms A, B, C and D optimise
the identical circuit with the identical objective and cannot drift apart.

Reads  artifacts/panels/brca_fold_k.json
       artifacts/clean/brca/fold_k/data.npz
Writes artifacts/grams/brca_fold_k/theta_trained.npz
       artifacts/grams/brca_trained_kernel_summary.json

Expect to see: alignment before and after per fold. A gain near zero is a
result, not a failure -- say so rather than tuning until it moves.
"""

import json
import time

import numpy as np

from common import (BRCA_DIR, GRAMS_DIR, MANIFEST_BRCA, PANELS_DIR, SEED,
                    need_file, rel, write_json)
from quantum_kernel import (BANDWIDTH, N_QUBITS, VARIANCE_FLOOR,
                            rbf_from_projections, readout_operators)
from trainable_kernel import (ALIGN_ROWS, N_LAYERS, SPSA_STEPS, align_at,
                              build_trainable_circuit, project, spsa)


def main() -> None:
    with open(need_file(MANIFEST_BRCA, "python ml/src/make_folds.py")) as fh:
        manifest = json.load(fh)

    qc, x, t = build_trainable_circuit()
    ops = readout_operators()
    n_params = N_LAYERS * N_QUBITS * 2

    print(f"Arm D trainable kernel: {n_params} parameters, SPSA {SPSA_STEPS} "
          f"steps, alignment on up to {ALIGN_ROWS} training rows")
    print("theta starts at 0, which reproduces the fixed kernel exactly.\n")

    per_fold = []

    for k in range(manifest["n_folds"]):
        with open(need_file(PANELS_DIR / f"brca_fold_{k}.json",
                            "python ml/src/qubo_select_brca.py")) as fh:
            cols = json.load(fh)["selected_screened_idx"]

        d = np.load(need_file(BRCA_DIR / f"fold_{k}" / "screened.npz",
                              "python ml/src/screen_brca.py"), allow_pickle=True)
        clean = np.load(need_file(BRCA_DIR / f"fold_{k}" / "data.npz",
                                  "python ml/src/clean_brca.py"), allow_pickle=True)

        # No cap on this arm -- ~368 training rows, so every row is used,
        # exactly as the fixed kernel and the classical baselines do.
        Xtr, ytr = d["Xtr"][:, cols], clean["ytr"]
        Xca, Xte = d["Xca"][:, cols], d["Xte"][:, cols]

        # Alignment subsample: stratified, training rows only.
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

        # Median heuristic for gamma, on training projections only. Arm D is
        # small enough for the exact pairwise distance tensor.
        dtr2 = ((Ptr[:, None, :] - Ptr[None, :, :]) ** 2).sum(-1)
        med = float(np.median(dtr2[np.triu_indices_from(dtr2, k=1)]))
        gamma = 1.0 / med if med > 0 else 1.0

        K_tr = rbf_from_projections(Ptr, Ptr, gamma)
        K_ca_tr = rbf_from_projections(Pca, Ptr, gamma)
        K_te_tr = rbf_from_projections(Pte, Ptr, gamma)
        seconds = time.perf_counter() - start

        out_dir = GRAMS_DIR / f"brca_fold_{k}"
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
            ytr_capped=ytr,          # name kept for cross-arm consistency
            align_rows=len(ya), spsa_steps=SPSA_STEPS, seed=SEED,
        )

        moved = after - before
        print(f"fold {k}: alignment {before:.4f} -> {after:.4f} ({moved:+.4f}, "
              f"{'improved' if moved > 1e-6 else 'no improvement'})")
        print(f"         {n_evals} circuit evaluations, {seconds:.0f}s, "
              f"{int(active.sum())}/{len(ops)} active dims")

        per_fold.append({"fold": k, "alignment_before": before,
                         "alignment_after": after, "alignment_gain": moved,
                         "gamma": gamma, "seconds": seconds,
                         "n_circuit_evaluations": int(n_evals),
                         "active_projection_dims": int(active.sum())})

    gains = [f["alignment_gain"] for f in per_fold]
    write_json(GRAMS_DIR / "brca_trained_kernel_summary.json", {
        "arm": "D",
        "dataset": "TCGA breast cancer, PAM50 Luminal B vs Luminal A",
        "n_layers": N_LAYERS, "n_qubits": N_QUBITS,
        "n_parameters": n_params,
        "optimiser": f"SPSA, {SPSA_STEPS} steps",
        "objective": "kernel-target alignment",
        "align_rows": ALIGN_ROWS,
        "fitted_on": "training rows only; no cap on this arm",
        "theta_init": "zeros -- reproduces the fixed kernel exactly",
        "n_circuit_evaluations_note": (
            "counts the FINAL kernel rebuild only, not SPSA's search"),
        "bandwidth_c": BANDWIDTH, "seed": SEED,
        "mean_alignment_gain": float(np.mean(gains)),
        "folds": per_fold,
    })

    print(f"\nmean alignment gain {np.mean(gains):+.6f}")
    print(f"OK: wrote {rel(GRAMS_DIR)}/brca_fold_*/theta_trained.npz")
    print("    next: python ml/src/baselines_brca.py")


if __name__ == "__main__":
    main()
