"""
Stage 15 -- Variational quantum classifier (VQC) arm.  Arm A and arm C.

    python ml/src/vqc.py

The third quantum arm, and the only one that is a quantum MODEL rather than a
quantum FEATURE MAP. Worth being precise about the difference, because judges
ask:

  quantum_svm_fixed    fixed circuit -> projections -> classical SVM
  quantum_svm_trained  circuit angles trained by kernel alignment, then SVM
  vqc                  the circuit IS the classifier -- its output expectation
                       is the decision score, trained directly on the label

CIRCUIT. Data is re-uploaded between variational blocks, which is what lets a
shallow circuit represent a non-linear decision boundary:

    for each block:  RY(c * x_w)            data re-upload
                     RY(w[b,q,0]), RZ(w[b,q,1])   trainable
                     CZ chain
    readout:         <Z> on qubit 0  ->  sigmoid  ->  probability

TRAINING. Log-loss on TRAINING rows only, minimised with SPSA -- two objective
evaluations per step regardless of parameter count, which is what makes this
affordable when every evaluation costs one circuit simulation per row in the
minibatch.

HONEST EXPECTATION. A 12-qubit VQC with a few dozen parameters is not expected
to beat a tuned classical model, and the sealed comparison does not use it. It
is here because the problem statement asks for a variational circuit, and
because a weak arm reported honestly is worth more than a strong arm reported
selectively. Its number goes in the scoreboard next to the others whatever it
says.

Reads  artifacts/panels/*fold_k.json, artifacts/clean/**/fold_k/data.npz
Writes artifacts/results/metrics*.json (merged), preds, and vqc.json

Expect to see: per fold, the training loss falling and the test AUROC. If the
loss does not fall, the optimiser is stuck -- report it, do not retune in
secret.
"""

import json
import time

import numpy as np
from qiskit import QuantumCircuit
from qiskit.circuit import ParameterVector
from qiskit.quantum_info import Pauli, Statevector
from sklearn.metrics import roc_auc_score

from common import (CLEAN_DIR, PANELS_DIR, PARKINSONS_DIR, PTBXL_DIR, RESULTS_DIR, SEED,
                    merge_models_into_metrics, need_file, rel, score, write_json)
from quantum_kernel import BANDWIDTH, N_QUBITS

N_BLOCKS = 2
SPSA_STEPS = 80
BATCH = 48
SPSA_A, SPSA_C = 0.25, 0.12
TRAIN_CAP = 1200        # VQC training is the slowest thing in the project


def build_vqc(n_qubits=N_QUBITS, n_blocks=N_BLOCKS):
    x = ParameterVector("x", n_qubits)
    w = ParameterVector("w", n_blocks * n_qubits * 2)
    qc = QuantumCircuit(n_qubits)
    i = 0
    for _ in range(n_blocks):
        for q in range(n_qubits):          # data re-upload
            qc.ry(x[q], q)
        for q in range(n_qubits):
            qc.ry(w[i], q); i += 1
            qc.rz(w[i], q); i += 1
        for q in range(n_qubits - 1):
            qc.cz(q, q + 1)
    return qc, x, w


def decision_scores(qc, x, w, X, weights, c, readout):
    """<Z> on qubit 0 for each row. One circuit simulation per patient."""
    angles = c * np.asarray(X, dtype=np.float64)
    wbind = {p: v for p, v in zip(w, weights)}
    out = np.empty(len(angles))
    for i, row in enumerate(angles):
        bound = qc.assign_parameters({**wbind, **{p: v for p, v in zip(x, row)}})
        out[i] = Statevector.from_instruction(bound).expectation_value(readout).real
    return out


def sigmoid(z):
    return 1.0 / (1.0 + np.exp(-np.clip(z, -30, 30)))


def log_loss_at(weights, qc, x, w, Xb, yb, c, readout, scale):
    z = scale * decision_scores(qc, x, w, Xb, weights, c, readout)
    p = np.clip(sigmoid(z), 1e-7, 1 - 1e-7)
    return float(-np.mean(yb * np.log(p) + (1 - yb) * np.log(1 - p)))


def train(qc, x, w, Xtr, ytr, c, readout, n_params, seed):
    """SPSA on minibatch log-loss. Training rows only."""
    rng = np.random.default_rng(seed)
    weights = rng.normal(0.0, 0.1, n_params)
    scale = 4.0        # maps <Z> in [-1,1] onto a usable logit range
    history = []

    for k in range(SPSA_STEPS):
        idx = rng.choice(len(ytr), min(BATCH, len(ytr)), replace=False)
        Xb, yb = Xtr[idx], ytr[idx]

        ak = SPSA_A / (k + 1 + 10) ** 0.602
        ck = SPSA_C / (k + 1) ** 0.101
        delta = rng.choice([-1.0, 1.0], size=n_params)

        lp = log_loss_at(weights + ck * delta, qc, x, w, Xb, yb, c, readout, scale)
        lm = log_loss_at(weights - ck * delta, qc, x, w, Xb, yb, c, readout, scale)
        weights = weights - ak * (lp - lm) / (2.0 * ck) * delta     # descent
        history.append(0.5 * (lp + lm))

    return weights, scale, history


def load_fold(arm, k):
    if arm == "A":
        with open(need_file(PANELS_DIR / f"fold_{k}.json", "qubo_select.py")) as fh:
            panel = json.load(fh)
        cols = panel["selected_screened_idx"]
        d = np.load(need_file(CLEAN_DIR / f"fold_{k}" / "screened.npz", "screen.py"),
                    allow_pickle=True)
        clean = np.load(need_file(CLEAN_DIR / f"fold_{k}" / "data.npz", "clean.py"),
                        allow_pickle=True)
        Xtr, Xca, Xte = d["Xtr"][:, cols], d["Xca"][:, cols], d["Xte"][:, cols]
    elif arm == "B":
        with open(need_file(PANELS_DIR / f"parkinsons_fold_{k}.json",
                            "qubo_select_parkinsons.py")) as fh:
            panel = json.load(fh)
        cols = panel["selected_screened_idx"]
        clean = np.load(need_file(PARKINSONS_DIR / f"fold_{k}" / "data.npz",
                                  "clean_parkinsons.py"), allow_pickle=True)
        Xtr, Xca, Xte = clean["Xtr"][:, cols], clean["Xca"][:, cols], clean["Xte"][:, cols]
    elif arm == "C":
        with open(need_file(PANELS_DIR / f"ptbxl_fold_{k}.json", "qubo_select_ptbxl.py")) as fh:
            panel = json.load(fh)
        cols = panel["selected_screened_idx"]
        clean = np.load(need_file(PTBXL_DIR / f"fold_{k}" / "data.npz", "clean_ptbxl.py"),
                        allow_pickle=True)
        Xtr, Xca, Xte = clean["Xtr"][:, cols], clean["Xca"][:, cols], clean["Xte"][:, cols]
    else:
        raise SystemExit(f"unknown arm {arm!r}; expected A, B or C")

    ytr, yca, yte = clean["ytr"], clean["yca"], clean["yte"]

    if len(ytr) > TRAIN_CAP:
        rng = np.random.default_rng(SEED)
        take = []
        for label in np.unique(ytr):
            pool = np.where(ytr == label)[0]
            n_label = max(1, int(round(TRAIN_CAP * len(pool) / len(ytr))))
            take.append(rng.choice(pool, size=min(n_label, len(pool)), replace=False))
        sub = np.sort(np.concatenate(take))
        Xtr, ytr = Xtr[sub], ytr[sub]

    return Xtr, ytr, Xca, yca, Xte, yte


def run_arm(arm, dataset, metrics_name, prefix, n_folds):
    print(f"\nArm {arm} -- {dataset}")
    qc, x, w = build_vqc()
    n_params = N_BLOCKS * N_QUBITS * 2
    readout = Pauli("I" * (N_QUBITS - 1) + "Z")     # <Z> on qubit 0

    y_all, p_all, fold_all, per_fold_auroc = [], [], [], []
    y_ca_all, p_ca_all, fold_ca_all = [], [], []
    train_seconds = infer_seconds = 0.0
    n_infer = 0
    losses = []

    for k in range(n_folds):
        Xtr, ytr, Xca, yca, Xte, yte = load_fold(arm, k)

        t0 = time.perf_counter()
        weights, scale, history = train(qc, x, w, Xtr, ytr, BANDWIDTH,
                                        readout, n_params, SEED + k)
        train_seconds += time.perf_counter() - t0

        t0 = time.perf_counter()
        p = sigmoid(scale * decision_scores(qc, x, w, Xte, weights, BANDWIDTH, readout))
        infer_seconds += time.perf_counter() - t0
        n_infer += len(yte)

        p_ca = sigmoid(scale * decision_scores(qc, x, w, Xca, weights, BANDWIDTH, readout))

        auc = float(roc_auc_score(yte, p))
        per_fold_auroc.append(auc)
        y_all.append(yte); p_all.append(p); fold_all.append(np.full(len(yte), k))
        y_ca_all.append(yca); p_ca_all.append(p_ca); fold_ca_all.append(np.full(len(yca), k))
        losses.append({"fold": k, "loss_first": history[0], "loss_last": history[-1],
                       "loss_fell": bool(history[-1] < history[0])})

        arrow = "fell" if history[-1] < history[0] else "DID NOT FALL"
        print(f"fold {k}: AUROC {auc:.4f}  loss {history[0]:.4f} -> "
              f"{history[-1]:.4f} ({arrow})  {len(ytr)} train rows")

    y = np.concatenate(y_all); p = np.concatenate(p_all); fold = np.concatenate(fold_all)
    np.savez_compressed(RESULTS_DIR / f"{prefix}preds_vqc.npz",
                        y=y, p=p, fold=fold, seed=SEED)
    np.savez_compressed(RESULTS_DIR / f"{prefix}calibrated_input_vqc.npz",
                        y=np.concatenate(y_ca_all), p=np.concatenate(p_ca_all),
                        fold=np.concatenate(fold_ca_all), seed=SEED)

    m = score(y, p)
    m.update({
        "name": "vqc", "family": "quantum", "feature_path": "portfolio_qubo_12",
        "auroc_lo": None, "auroc_hi": None,
        "auroc_per_fold": per_fold_auroc,
        "auroc_fold_sd": float(np.std(per_fold_auroc)),
        "train_seconds": round(train_seconds, 3),
        "infer_ms": round(1000.0 * infer_seconds / n_infer, 4),
        "energy_kwh": None,
        "n_parameters": n_params, "n_blocks": N_BLOCKS,
        "optimiser": f"SPSA, {SPSA_STEPS} steps, batch {BATCH}",
        "n_train_per_fold": int(len(y_all[0]) and TRAIN_CAP),
    })

    manifest_path = {
        "A": "artifacts/folds/fold_manifest.json",
        "B": "artifacts/folds/fold_manifest_parkinsons.json",
        "C": "artifacts/folds/fold_manifest_ptbxl.json",
    }[arm]
    with open(manifest_path) as fh:
        manifest = json.load(fh)

    merge_models_into_metrics([m], manifest, panel_size=12,
                              results_dir=RESULTS_DIR, filename=metrics_name)
    print(f"vqc pooled AUROC {m['auroc']:.4f}")
    return {"arm": arm, "dataset": dataset, "pooled_auroc": m["auroc"],
            "per_fold_auroc": per_fold_auroc, "losses": losses}


def main() -> None:
    print(f"VQC: {N_BLOCKS} blocks x {N_QUBITS} qubits x 2 rotations = "
          f"{N_BLOCKS * N_QUBITS * 2} parameters, data re-uploaded each block.")
    print("The circuit IS the classifier here -- not a feature map for an SVM.\n")

    arms = []
    if (CLEAN_DIR / "fold_0" / "screened.npz").exists():
        arms.append(run_arm("A", "gene expression (TCGA)", "metrics.json", "", 5))
    if (PARKINSONS_DIR / "fold_0" / "data.npz").exists():
        arms.append(run_arm("B", "Parkinson's voice", "metrics_parkinsons.json",
                            "parkinsons_", 5))
    if (PTBXL_DIR / "fold_0" / "data.npz").exists():
        arms.append(run_arm("C", "PTB-XL ECG", "metrics_ptbxl.json", "ptbxl_", 5))

    if not arms:
        raise SystemExit("No arm has cleaned folds on disk.")

    write_json(RESULTS_DIR / "vqc.json", {
        "n_blocks": N_BLOCKS, "n_qubits": N_QUBITS,
        "n_parameters": N_BLOCKS * N_QUBITS * 2,
        "optimiser": f"SPSA, {SPSA_STEPS} steps, batch {BATCH}",
        "objective": "log-loss on training rows only",
        "readout": "<Z> on qubit 0 through a sigmoid",
        "data_reupload": True,
        "train_cap_per_fold": TRAIN_CAP,
        "bandwidth_c": BANDWIDTH, "seed": SEED,
        "arms": arms,
        "expectation": ("A small VQC is not expected to beat a tuned classical "
                        "model. It is reported whatever it scores."),
    })
    print(f"\nOK: wrote {rel(RESULTS_DIR)}/vqc.json and merged the vqc row.")
    print("Re-run bootstrap_ci.py and significance.py to interval it.")


if __name__ == "__main__":
    main()
