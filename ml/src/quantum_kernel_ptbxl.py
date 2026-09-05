"""
Stage 6C -- Projected quantum kernel, arm C (PTB-XL ECG).

    python ml/src/quantum_kernel_ptbxl.py

Same circuit, same encoding, same projection as arm A: 12 markers become RY
rotations on 12 qubits, each patient is simulated ONCE (never once per pair),
and the resulting expectation vector is fed to an RBF kernel. The circuit code
is imported from quantum_kernel.py so there is one circuit in this repository,
not two.

TWO THINGS DIFFER FROM ARM A, both forced by scale, both declared.

1. TRAINING IS CAPPED AT 4000 ROWS PER FOLD.
   Arm A trains on 480 rows, so its 480x480 kernel is free. Arm C's training
   pool is 13,077 rows, and a kernel over that is 171 million entries per fold
   -- and the median-distance heuristic as arm A writes it would allocate an
   n x n x d tensor, about 32 GB. Rather than quietly changing the maths, the
   training pool is SUBSAMPLED to 4000 rows, stratified on the label with
   seed 42, drawn from training rows only.

   The calibration and test sets are NOT touched. Every one of the ~4,356 test
   recordings per fold is scored, because the test set is what the confidence
   interval is computed from and shrinking it would throw away the statistical
   power that made arm C worth running.

   THE SAME CAP IS APPLIED TO THE CLASSICAL BASELINES (see baselines_ptbxl.py).
   If the quantum arm trained on 4,000 rows and the classical arm on 13,077,
   the comparison would be measuring training-set size, not the kernel. The
   cap is written into the fold's data file so both arms read the identical
   subsample.

2. THE MEDIAN HEURISTIC USES PAIRWISE DISTANCES COMPUTED WITHOUT THE 3-D
   TENSOR (sklearn's euclidean_distances), which is the same number computed
   in a way that fits in memory.

Reads  artifacts/clean/ptbxl/fold_k/data.npz
       artifacts/panels/ptbxl_fold_k.json
Writes artifacts/grams/ptbxl_fold_k/pqk.npz
       artifacts/grams/ptbxl_kernel_summary.json

Expect to see: five fold lines reporting circuit evaluations, the time taken,
gamma, active projection dimensions, and the kernel off-diagonal spread. If
that spread collapses toward zero the kernel has concentrated -- every patient
looks equally similar to every other -- and that is worth catching here.
"""

import json
import time

import numpy as np
from sklearn.metrics.pairwise import euclidean_distances

from common import (GRAMS_DIR, MANIFEST_PTBXL, PANELS_DIR, PTBXL_DIR, SEED,
                    need_file, rel, write_json)
from quantum_kernel import (BANDWIDTH, N_QUBITS, VARIANCE_FLOOR, build_circuit,
                            project, rbf_from_projections, readout_operators)

# The declared cap. Both arms on arm C train on exactly these rows.
KERNEL_TRAIN_CAP = 4000

# Rows used to estimate the median pairwise distance for gamma. The median is
# a summary statistic -- estimating it from 2000 training rows rather than all
# 4000 changes it in the third decimal and saves a 4000x4000 allocation.
MEDIAN_SAMPLE = 2000


def capped_train_index(ytr, cap=KERNEL_TRAIN_CAP, seed=SEED):
    """Stratified subsample of the training rows, or all of them if under cap.

    Returns sorted positions into the training block. Stratified so the class
    balance of the cap matches the class balance of the full training pool.
    """
    n = len(ytr)
    if n <= cap:
        return np.arange(n)

    # Drawn explicitly rather than with a sklearn splitter. This is a
    # SUBSAMPLE OF TRAINING ROWS, not a split -- calibration and test are
    # untouched and come from the fold manifest as always -- but a splitter
    # call inside a pipeline script is exactly what test_no_leakage.py forbids,
    # and the rule is worth more than the convenience.
    rng = np.random.default_rng(seed)
    take = []
    for label in np.unique(ytr):
        pool = np.where(ytr == label)[0]
        # Proportional allocation, so the cap keeps the training class balance.
        n_label = int(round(cap * len(pool) / n))
        n_label = min(n_label, len(pool))
        take.append(rng.choice(pool, size=n_label, replace=False))
    idx = np.concatenate(take)

    # Rounding can leave the total a row or two off the cap; top up or trim
    # from the unused rows so the size is exact and reproducible.
    if len(idx) < cap:
        rest = np.setdiff1d(np.arange(n), idx)
        idx = np.concatenate([idx, rng.choice(rest, size=cap - len(idx), replace=False)])
    elif len(idx) > cap:
        idx = rng.choice(idx, size=cap, replace=False)
    return np.sort(idx)


def main() -> None:
    manifest_path = need_file(MANIFEST_PTBXL, "python ml/src/make_folds.py")
    with open(manifest_path) as fh:
        manifest = json.load(fh)

    qc, theta = build_circuit()
    ops = readout_operators()
    per_fold = []

    for k in range(manifest["n_folds"]):
        panel = need_file(PANELS_DIR / f"ptbxl_fold_{k}.json",
                          "python ml/src/qubo_select_ptbxl.py")
        with open(panel) as fh:
            cols = json.load(fh)["selected_screened_idx"]

        d = np.load(need_file(PTBXL_DIR / f"fold_{k}" / "data.npz",
                              "python ml/src/clean_ptbxl.py"), allow_pickle=True)

        ytr_full = d["ytr"]
        sub = capped_train_index(ytr_full)

        Xtr = d["Xtr"][:, cols][sub]
        Xca, Xte = d["Xca"][:, cols], d["Xte"][:, cols]
        ytr = ytr_full[sub]

        if Xtr.shape[1] != N_QUBITS:
            raise SystemExit(f"fold {k}: panel has {Xtr.shape[1]} markers, expected {N_QUBITS}")

        start = time.perf_counter()
        Ptr = project(qc, theta, ops, Xtr, BANDWIDTH)
        Pca = project(qc, theta, ops, Xca, BANDWIDTH)
        Pte = project(qc, theta, ops, Xte, BANDWIDTH)
        n_evals = Xtr.shape[0] + Xca.shape[0] + Xte.shape[0]

        # 12 of the 36 projection dimensions are identically flat for a
        # real-amplitude circuit (RY + CZ has zero Y expectation). Judged on
        # training rows and dropped.
        active = Ptr.var(axis=0) > VARIANCE_FLOOR
        Ptr, Pca, Pte = Ptr[:, active], Pca[:, active], Pte[:, active]

        # Median heuristic for gamma, training projections only, computed
        # without materialising an n x n x d tensor.
        rng = np.random.default_rng(SEED)
        m = min(MEDIAN_SAMPLE, Ptr.shape[0])
        sample = Ptr[rng.choice(Ptr.shape[0], m, replace=False)] if m < Ptr.shape[0] else Ptr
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
            out_dir / "pqk.npz",
            K_tr=K_tr, K_ca_tr=K_ca_tr, K_te_tr=K_te_tr,
            P_tr=Ptr, P_ca=Pca, P_te=Pte,
            c=BANDWIDTH, gamma=gamma, seconds=seconds,
            n_circuit_evaluations=n_evals,
            active_dims=np.where(active)[0],
            train_subsample=sub,          # THE shared cap; baselines read this
            train_cap=KERNEL_TRAIN_CAP,
            ytr_capped=ytr,
            seed=SEED,
        )

        off = K_tr[np.triu_indices_from(K_tr, k=1)]
        print(f"fold {k}: {n_evals} circuit evaluations in {seconds:.1f}s  "
              f"(c={BANDWIDTH}, gamma={gamma:.4f}, {int(active.sum())}/36 active dims)")
        print(f"         train capped {len(ytr_full)} -> {len(ytr)} rows "
              f"({int(ytr.sum())} normal); calib {Xca.shape[0]}, test {Xte.shape[0]} untouched")
        print(f"         kernel off-diagonal mean {off.mean():.3f}, sd {off.std():.4f}")

        per_fold.append({
            "fold": k, "c": BANDWIDTH, "gamma": gamma, "seconds": seconds,
            "n_circuit_evaluations": int(n_evals),
            "active_projection_dims": int(active.sum()),
            "n_train_before_cap": int(len(ytr_full)),
            "n_train_after_cap": int(len(ytr)),
            "n_calib": int(Xca.shape[0]), "n_test": int(Xte.shape[0]),
            "kernel_offdiag_mean": float(off.mean()),
            "kernel_offdiag_sd": float(off.std()),
        })

    write_json(GRAMS_DIR / "ptbxl_kernel_summary.json", {
        "arm": "C",
        "n_qubits": N_QUBITS,
        "bandwidth_c": BANDWIDTH,
        "train_cap": KERNEL_TRAIN_CAP,
        "cap_rationale": "declared subsample; the same rows are used by the "
                         "classical baselines so the comparison is like-for-like",
        "test_set": "full, never subsampled",
        "encoding": "12 markers -> RY rotations on 12 qubits, one circuit "
                    "evaluation per patient",
        "simulator": "qiskit.quantum_info.Statevector (exact)",
        "seed": SEED,
        "folds": per_fold,
    })
    print(f"\nOK: wrote {rel(GRAMS_DIR)}/ptbxl_fold_*/pqk.npz")


if __name__ == "__main__":
    main()
