"""
Stage 15 -- Variational quantum classifier (VQC) arm.

    venv\\Scripts\\python ml/src/vqc.py        (Windows)
    venv/bin/python ml/src/vqc.py             (macOS / Linux)

The third quantum arm, and the only one that is a quantum MODEL rather than a
quantum FEATURE MAP. Worth being precise about the difference, because judges
ask:

  quantum_svm_fixed    fixed circuit -> projections -> classical SVM
  quantum_svm_trained  circuit angles trained by kernel alignment, then SVM
  vqc                  the circuit IS the classifier -- its output expectation
                       is the decision score, trained directly on the label

CIRCUIT. 12 qubits, one per QUBO-selected marker (the panel is sealed at 12
markers in commitment/protocol.yaml). Data is re-uploaded between variational
blocks, which is what lets a shallow circuit represent a non-linear decision
boundary. Per block:

    RY(c * x_q)               data re-upload, marker q -> qubit q
    RY(w), RZ(w)              trainable rotations per qubit
    CZ linear chain           entangle neighbours

    readout:  <Z> on qubit 0  ->  sigmoid(4 * <Z>)  ->  probability

This is the structure verified in git history (commit 6619386: 12 qubits,
2 data-reupload blocks, SPSA for 80 steps). The differences below are the
current branch's changed contracts, not changes of design:

  - panels/fold_k.json now stores `selected` (original 20,531-column indices)
    instead of `selected_screened_idx`, so markers are mapped to screened
    columns through screened.npz's orig_idx.
  - the circuit is PennyLane `default.qubit` (exact) because this branch's
    ml/requirements.txt pins PennyLane, not Qiskit.
  - only the gene-expression arm exists; the PTB-XL arm of the historical
    script does not exist on this branch.

Bandwidth c is the mid value of the sealed sweep set
{0.05, 0.1, 0.2, 0.4, 0.7, 1.0} -- the same value the kernel stage will use.
No quantum_kernel.py exists on this branch yet, so the constant lives here.

TRAINING. Log-loss on TRAINING rows only, minimised with SPSA -- two objective
evaluations per step regardless of parameter count. Training rows and test rows
come from the single fold manifest; no split is made here. Folds have 480
training rows, below TRAIN_CAP, so the cap's stratified subsampling is inert.

HONEST EXPECTATION. A 12-qubit VQC with 48 parameters is not expected to beat a
tuned classical model, and the sealed comparison does not use it as the primary
arm. It is here because the problem statement asks for a variational circuit,
and because a weak arm reported honestly is worth more than a strong arm
reported selectively. Its number goes in the scoreboard next to the others
whatever it says.

Reads  artifacts/panels/fold_k.json, artifacts/clean/fold_k/screened.npz,
       artifacts/clean/fold_k/data.npz, artifacts/folds/fold_manifest.json
Writes artifacts/results/vqc.json, preds_vqc.npz, calibrated_input_vqc.npz,
       and merges only the vqc row into artifacts/results/metrics.json
       (additive; other rows are untouched).

Expect to see: per fold, the training loss falling and the test AUROC. If the
loss does not fall, the optimiser is stuck -- report it, do not retune in
secret.
"""

import json
import time

import numpy as np
import pennylane as qml
from sklearn.metrics import average_precision_score, f1_score, roc_auc_score

from common import (
    CLEAN_DIR,
    PANELS_DIR,
    RESULTS_DIR,
    SEED,
    TASK,
    load_manifest,
    need_file,
    rel,
    write_json,
)

N_QUBITS = 12            # one per selected marker; sealed panel size
N_BLOCKS = 2             # data-reupload variational blocks (sealed design)
SPSA_STEPS = 80          # optimiser steps
BATCH = 48               # minibatch size for each SPSA objective evaluation
SPSA_A, SPSA_C = 0.25, 0.12
TRAIN_CAP = 1200         # VQC training is slow; folds are 480 rows so inert
BANDWIDTH = 0.2          # c -- mid value of the sealed sweep set
SCALE = 4.0              # maps <Z> in [-1, 1] onto a usable logit range
N_PARAMS = N_BLOCKS * N_QUBITS * 2


def build_vqc():
    """The trainable circuit. Returns a QNode mapping (patient, weights) -> <Z>.

    Data is re-uploaded at the top of each block, exactly as the historical
    design (RY then RY/RZ then CZ per block), so the weights bend the decision
    boundary without adding depth. One circuit evaluation per patient.
    """
    dev = qml.device("default.qubit", wires=N_QUBITS)

    @qml.qnode(dev)
    def circuit(data, weights):
        i = 0
        for _ in range(N_BLOCKS):
            for q in range(N_QUBITS):            # data re-upload
                qml.RY(BANDWIDTH * data[q], wires=q)
            for q in range(N_QUBITS):
                qml.RY(weights[i], wires=q)
                i += 1
                qml.RZ(weights[i], wires=q)
                i += 1
            for q in range(N_QUBITS - 1):
                qml.CZ(wires=[q, q + 1])
        return qml.expval(qml.PauliZ(0))

    return circuit


def decision_scores(circuit, X, weights):
    """<Z> on qubit 0 for each row. One circuit simulation per patient."""
    out = np.empty(len(X))
    for i, row in enumerate(X):
        out[i] = circuit(row, weights)
    return out


def sigmoid(z):
    return 1.0 / (1.0 + np.exp(-np.clip(z, -30, 30)))


def log_loss_at(circuit, Xb, yb, weights):
    z = SCALE * decision_scores(circuit, Xb, weights)
    p = np.clip(sigmoid(z), 1e-7, 1 - 1e-7)
    return float(-np.mean(yb * np.log(p) + (1 - yb) * np.log(1 - p)))


def train(circuit, Xtr, ytr, seed):
    """SPSA on minibatch log-loss. Training rows only."""
    rng = np.random.default_rng(seed)
    weights = rng.normal(0.0, 0.1, N_PARAMS)
    history = []

    for k in range(SPSA_STEPS):
        idx = rng.choice(len(ytr), min(BATCH, len(ytr)), replace=False)
        Xb, yb = Xtr[idx], ytr[idx]

        ak = SPSA_A / (k + 1 + 10) ** 0.602
        ck = SPSA_C / (k + 1) ** 0.101
        delta = rng.choice([-1.0, 1.0], size=N_PARAMS)

        lp = log_loss_at(circuit, Xb, yb, weights + ck * delta)
        lm = log_loss_at(circuit, Xb, yb, weights - ck * delta)
        weights = weights - ak * (lp - lm) / (2.0 * ck) * delta     # descent
        history.append(0.5 * (lp + lm))

    return weights, history


def load_fold(k):
    """The 12 QUBO-selected markers for fold k, plus labels.

    panel['selected'] holds ORIGINAL 20,531-column indices (this branch's
    contract; the field the historical script read no longer exists).
    screened.npz's orig_idx maps them to positions in this fold's 300-column
    screened matrix. Qubit order is ascending original index, so it is
    deterministic across reruns and matches panel['selected_names'].
    """
    with open(need_file(PANELS_DIR / f"fold_{k}.json",
                        "python ml/src/qubo_select.py")) as fh:
        panel = json.load(fh)
    selected = np.asarray(panel["selected"], dtype=int)

    s = np.load(need_file(CLEAN_DIR / f"fold_{k}" / "screened.npz",
                          "python ml/src/screen.py"), allow_pickle=True)
    d = np.load(need_file(CLEAN_DIR / f"fold_{k}" / "data.npz",
                          "python ml/src/clean.py"), allow_pickle=True)

    orig_idx = s["orig_idx"].astype(int)
    pos = np.where(np.isin(orig_idx, selected))[0]
    if pos.size != N_QUBITS:
        raise SystemExit(
            f"fold {k}: panel has {pos.size} markers present in the screened "
            f"matrix, expected {N_QUBITS} -- panels and screening disagree; "
            f"stop and tell the lead"
        )
    pos = pos[np.argsort(orig_idx[pos])]     # ascending original index

    Xtr = s["Xtr"][:, pos]
    Xca = s["Xca"][:, pos]
    Xte = s["Xte"][:, pos]
    ytr, yca, yte = d["ytr"], d["yca"], d["yte"]

    if len(ytr) > TRAIN_CAP:
        rng = np.random.default_rng(SEED)
        take = []
        for label in np.unique(ytr):
            pool = np.where(ytr == label)[0]
            n_label = max(1, int(round(TRAIN_CAP * len(pool) / len(ytr))))
            take.append(rng.choice(pool, size=min(n_label, len(pool)),
                                   replace=False))
        sub = np.sort(np.concatenate(take))
        Xtr, ytr = Xtr[sub], ytr[sub]

    return Xtr, ytr, Xca, yca, Xte, yte


def sensitivity_specificity(y, p, threshold=0.5):
    pred = (p >= threshold).astype(int)
    tp = int(((pred == 1) & (y == 1)).sum())
    fn = int(((pred == 0) & (y == 1)).sum())
    tn = int(((pred == 0) & (y == 0)).sum())
    fp = int(((pred == 1) & (y == 0)).sum())
    sens = tp / (tp + fn) if tp + fn else 0.0
    spec = tn / (tn + fp) if tn + fp else 0.0
    return sens, spec


def expected_calibration_error(y, p, bins=10):
    edges = np.linspace(0.0, 1.0, bins + 1)
    n = len(p)
    total = 0.0
    for i in range(bins):
        idx = np.where((p >= edges[i]) & (p < edges[i + 1]))[0]
        if idx.size == 0:
            continue
        total += (idx.size / n) * abs(float(p[idx].mean() - y[idx].mean()))
    return float(total)


def main() -> None:
    manifest = load_manifest()
    n_folds = int(manifest["n_folds"])
    dataset = f"{manifest['dataset_id']} ({manifest['task']})"

    print(f"VQC: {N_BLOCKS} blocks x {N_QUBITS} qubits x 2 rotations = "
          f"{N_PARAMS} parameters, data re-uploaded each block.")
    print("The circuit IS the classifier -- not a feature map for an SVM.\n")

    circuit = build_vqc()

    y_all, p_all, fold_all = [], [], []
    y_ca_all, p_ca_all, fold_ca_all = [], [], []
    per_fold_auroc, losses = [], []
    train_seconds = infer_seconds = 0.0
    n_infer = 0
    n_train_per_fold = []

    for k in range(n_folds):
        Xtr, ytr, Xca, yca, Xte, yte = load_fold(k)
        n_train_per_fold.append(len(ytr))

        t0 = time.perf_counter()
        weights, history = train(circuit, Xtr, ytr, SEED + k)
        train_seconds += time.perf_counter() - t0

        t0 = time.perf_counter()
        p = sigmoid(SCALE * decision_scores(circuit, Xte, weights))
        infer_seconds += time.perf_counter() - t0
        n_infer += len(yte)

        p_ca = sigmoid(SCALE * decision_scores(circuit, Xca, weights))

        auc = float(roc_auc_score(yte, p))
        per_fold_auroc.append(auc)
        y_all.append(yte); p_all.append(p); fold_all.append(np.full(len(yte), k))
        y_ca_all.append(yca); p_ca_all.append(p_ca)
        fold_ca_all.append(np.full(len(yca), k))
        losses.append({
            "fold": k,
            "loss_first": history[0],
            "loss_last": history[-1],
            "loss_fell": bool(history[-1] < history[0]),
        })

        arrow = "fell" if history[-1] < history[0] else "DID NOT FALL"
        print(f"fold {k}: AUROC {auc:.4f}  loss {history[0]:.4f} -> "
              f"{history[-1]:.4f} ({arrow})  {len(ytr)} train rows", flush=True)

    y = np.concatenate(y_all); p = np.concatenate(p_all)
    fold = np.concatenate(fold_all)
    np.savez_compressed(RESULTS_DIR / "preds_vqc.npz",
                        y=y, p=p, fold=fold, seed=SEED)
    np.savez_compressed(RESULTS_DIR / "calibrated_input_vqc.npz",
                        y=np.concatenate(y_ca_all), p=np.concatenate(p_ca_all),
                        fold=np.concatenate(fold_ca_all), seed=SEED)

    auroc = float(roc_auc_score(y, p))
    specs = sensitivity_specificity(y, p)
    ece = expected_calibration_error(y, p)
    metrics = {
        "name": "vqc",
        "family": "quantum",
        "feature_path": "portfolio_qubo_12",
        "auroc": auroc,
        "auroc_lo": None,          # bootstrap_ci.py fills these in later
        "auroc_hi": None,
        "auprc": float(average_precision_score(y, p)),
        "sensitivity": specs[0],
        "specificity": specs[1],
        "f1": float(f1_score(y, (p >= 0.5).astype(int))),
        "ece": ece,
        "train_seconds": round(train_seconds, 3),
        "infer_ms": round(1000.0 * infer_seconds / n_infer, 4) if n_infer else None,
        "energy_kwh": None,        # measured later by the Day 6 hardware run
        "n_parameters": N_PARAMS,
        "n_blocks": N_BLOCKS,
        "optimiser": f"SPSA, {SPSA_STEPS} steps, batch {BATCH}",
        "n_qubits": N_QUBITS,
        "bandwidth_c": BANDWIDTH,
        "n_train_per_fold": n_train_per_fold,
        "auroc_per_fold": per_fold_auroc,
    }

    # Additive merge into metrics.json (CONTRACTS schema): replace only this
    # branch's own previous vqc row; never touch rows written by other scripts.
    metrics_path = RESULTS_DIR / "metrics.json"
    if metrics_path.exists():
        with open(metrics_path) as fh:
            payload = json.load(fh)
    else:
        payload = {"dataset_id": manifest["dataset_id"], "task": TASK,
                   "n_folds": n_folds, "models": []}
    payload["models"] = [m for m in payload.get("models", [])
                         if m.get("name") != "vqc"]
    payload["models"].append(metrics)
    write_json(metrics_path, payload)
    print(f"\nvqc pooled AUROC {auroc:.4f}  ->  merged into {rel(metrics_path)}")

    write_json(RESULTS_DIR / "vqc.json", {
        "model": "vqc",
        "n_blocks": N_BLOCKS,
        "n_qubits": N_QUBITS,
        "n_parameters": N_PARAMS,
        "optimiser": f"SPSA, {SPSA_STEPS} steps, batch {BATCH}",
        "objective": "log-loss on training rows only",
        "readout": "<Z> on qubit 0 through sigmoid(4z)",
        "data_reupload": True,
        "encoding": "RY(c*x) re-uploaded each block, RY/RZ trainable, "
                    "linear CZ chain",
        "train_cap_per_fold": TRAIN_CAP,
        "spsa_a": SPSA_A,
        "spsa_c": SPSA_C,
        "bandwidth_c": BANDWIDTH,
        "seed": SEED,
        "dataset": dataset,
        "task": TASK,
        "pooled_auroc": auroc,
        "per_fold_auroc": per_fold_auroc,
        "losses": losses,
        "metrics": metrics,
        "expectation": ("A small VQC is not expected to beat a tuned classical "
                        "model. It is reported whatever it scores."),
    })
    print(f"\nOK: wrote {rel(RESULTS_DIR)}/vqc.json, preds_vqc.npz, "
          "calibrated_input_vqc.npz")
    print("Re-run bootstrap_ci.py and significance.py to interval this arm.")


if __name__ == "__main__":
    main()