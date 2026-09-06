"""
Stage 16 -- Qubit scaling.  Construction cost and kernel concentration.

    python ml/src/scaling.py

Two questions in one experiment, at 4, 6, 8, 10 and 12 qubits:

1. HOW DOES COST GROW? Statevector simulation is exponential in qubit count,
   so the wall-clock curve here is the honest answer to "does this scale?" --
   for the SIMULATOR. On real hardware the same circuit is one shot-limited
   evaluation per patient and does not carry this cost, which is the entire
   argument for the O(n) design.

2. DOES THE KERNEL CONCENTRATE? The known failure mode of quantum kernels is
   that as qubits grow, every pair of patients becomes equally similar, the
   off-diagonal spread collapses toward zero, and the kernel stops carrying
   information while still looking healthy on paper. Measuring that spread as
   a function of qubit count is itself a contribution -- a lot of published
   work does not.

The panel's first n markers are used at each width, so the widths are nested
and the comparison is not confounded by a different marker set at each size.

Reads  artifacts/panels/*fold_0.json, artifacts/clean/**/fold_0/data.npz
Writes artifacts/results/scaling.json

Expect to see: time rising steeply with qubit count, and the off-diagonal
standard deviation. If that spread falls sharply toward 12 qubits, the kernel
is concentrating and the report must say so.
"""

import json
import time

import numpy as np

from common import (CLEAN_DIR, PANELS_DIR, PARKINSONS_DIR, PTBXL_DIR,
                    RESULTS_DIR, SEED, need_file, rel, write_json)
from quantum_kernel import (BANDWIDTH, VARIANCE_FLOOR, build_circuit, project,
                            rbf_from_projections, readout_operators)

WIDTHS = [4, 6, 8, 10, 12]
ROWS = 120          # patients per measurement; kept equal across widths


def load_rows(arm):
    """The first ROWS training patients of fold 0, on the selected panel."""
    if arm == "A":
        with open(need_file(PANELS_DIR / "fold_0.json", "qubo_select.py")) as fh:
            cols = json.load(fh)["selected_screened_idx"]
        d = np.load(need_file(CLEAN_DIR / "fold_0" / "screened.npz", "screen.py"),
                    allow_pickle=True)
        X = d["Xtr"][:, cols]
    elif arm == "B":
        with open(need_file(PANELS_DIR / "parkinsons_fold_0.json",
                            "qubo_select_parkinsons.py")) as fh:
            cols = json.load(fh)["selected_screened_idx"]
        clean = np.load(need_file(PARKINSONS_DIR / "fold_0" / "data.npz",
                                  "clean_parkinsons.py"), allow_pickle=True)
        X = clean["Xtr"][:, cols]
    elif arm == "C":
        with open(need_file(PANELS_DIR / "ptbxl_fold_0.json", "qubo_select_ptbxl.py")) as fh:
            cols = json.load(fh)["selected_screened_idx"]
        clean = np.load(need_file(PTBXL_DIR / "fold_0" / "data.npz", "clean_ptbxl.py"),
                        allow_pickle=True)
        X = clean["Xtr"][:, cols]
    else:
        raise SystemExit(f"unknown arm {arm!r}; expected A, B or C")

    rng = np.random.default_rng(SEED)
    idx = rng.choice(len(X), min(ROWS, len(X)), replace=False)
    return X[np.sort(idx)]


def measure(X, n_qubits):
    """Build the kernel at this width and report cost and spread."""
    qc, theta = build_circuit(n_qubits)
    ops = readout_operators(n_qubits)

    start = time.perf_counter()
    P = project(qc, theta, ops, X[:, :n_qubits], BANDWIDTH)
    seconds = time.perf_counter() - start

    active = P.var(axis=0) > VARIANCE_FLOOR
    Pa = P[:, active] if active.sum() else P

    d2 = ((Pa[:, None, :] - Pa[None, :, :]) ** 2).sum(-1)
    med = float(np.median(d2[np.triu_indices_from(d2, k=1)]))
    gamma = 1.0 / med if med > 0 else 1.0

    K = rbf_from_projections(Pa, Pa, gamma)
    off = K[np.triu_indices_from(K, k=1)]

    return {
        "n_qubits": n_qubits,
        "n_patients": int(len(X)),
        "seconds": seconds,
        "ms_per_patient": 1000.0 * seconds / len(X),
        "n_observables": int(3 * n_qubits),
        "active_projection_dims": int(active.sum()),
        "gamma": gamma,
        "kernel_offdiag_mean": float(off.mean()),
        "kernel_offdiag_sd": float(off.std()),
    }


def run_arm(arm, dataset):
    print(f"\nArm {arm} -- {dataset}")
    X = load_rows(arm)
    rows = []
    for n in WIDTHS:
        r = measure(X, n)
        rows.append(r)
        print(f"  {n:2d} qubits: {r['seconds']:6.2f}s  "
              f"({r['ms_per_patient']:.2f} ms/patient)  "
              f"off-diagonal sd {r['kernel_offdiag_sd']:.4f}  "
              f"{r['active_projection_dims']}/{r['n_observables']} active dims")

    sds = [r["kernel_offdiag_sd"] for r in rows]
    concentrating = sds[-1] < sds[0] * 0.5
    growth = rows[-1]["seconds"] / rows[0]["seconds"] if rows[0]["seconds"] > 0 else None

    return {
        "arm": arm, "dataset": dataset, "widths": WIDTHS,
        "measurements": rows,
        "time_growth_4_to_12": growth,
        "offdiag_sd_first": sds[0], "offdiag_sd_last": sds[-1],
        "concentrating": bool(concentrating),
        "reading": ("Off-diagonal spread more than halves from 4 to 12 qubits -- "
                    "the kernel is concentrating and adding qubits is not free."
                    if concentrating else
                    "Off-diagonal spread holds up across the range -- no "
                    "concentration detected at these widths."),
    }


def main() -> None:
    print(f"Widths {WIDTHS}, {ROWS} patients each, nested markers "
          f"(width n uses the panel's first n).")

    arms = []
    if (CLEAN_DIR / "fold_0" / "screened.npz").exists():
        arms.append(run_arm("A", "gene expression (TCGA)"))
    if (PARKINSONS_DIR / "fold_0" / "data.npz").exists():
        arms.append(run_arm("B", "Parkinson's voice"))
    if (PTBXL_DIR / "fold_0" / "data.npz").exists():
        arms.append(run_arm("C", "PTB-XL ECG"))
    if not arms:
        raise SystemExit("No arm has cleaned folds on disk.")

    write_json(RESULTS_DIR / "scaling.json", {
        "widths": WIDTHS, "n_patients": ROWS,
        "bandwidth_c": BANDWIDTH, "seed": SEED,
        "cost_note": ("Wall-clock here is the SIMULATOR's exponential cost. On "
                      "hardware the same circuit is one shot-limited evaluation "
                      "per patient, which is why the pipeline is O(n) in "
                      "patients and never O(n^2)."),
        "arms": arms,
    })
    for a in arms:
        print(f"\nArm {a['arm']}: {a['reading']}")
    print(f"\nOK: wrote {rel(RESULTS_DIR)}/scaling.json")


if __name__ == "__main__":
    main()
