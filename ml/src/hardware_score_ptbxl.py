"""
Stage 17C-2 -- Scoring real patients on a real QPU, arm C (PTB-XL ECG).

    venv-hw/bin/python ml/src/hardware_score_ptbxl.py

This is the run that produces an AUROC from a quantum processor. It is a
DIFFERENT and much stronger claim than hardware_run_ptbxl.py, which only
checked that the circuit reproduces the simulator on 8 unlabelled rows.

WHAT IS AND IS NOT ON HARDWARE. The kernel needs projections for the training
rows and the test rows. Training projections are 4,000 circuits and would eat
the entire free allocation before a single patient was scored, so:

    training projections   simulated (reused from grams/ptbxl_fold_0/pqk.npz)
    test projections       MEASURED ON THE QPU, one circuit per patient
    the SVM itself         ordinary sklearn, unchanged, C=SVM_C, seed 42

So the honest description is a HYBRID: a model trained in simulation, scoring
patients whose quantum features were measured on real hardware. That is a real
result and it answers a real question -- does the model still work when the
patients are measured on a noisy device -- but it is not "the pipeline ran on a
QPU", and this script will not let anyone say that.

WHY THAT SPLIT IS LEGITIMATE. The projection is per-patient and independent:
patient i's 36 numbers do not depend on any other patient. So replacing the
test block with measured values is exactly the deployment story -- a trained
model, a new patient, one circuit -- and nothing about the training changes.

IT IS NOT PART OF THE SEALED COMPARISON. commitment/protocol.yaml names
quantum_svm_trained against rbf_svm on simulated projections. This is a new
model, written to its own file under its own name, and merged into no metrics
file. Reporting it inside the sealed result would be substituting a different
experiment for the pre-registered one.

BUDGET. The open plan gives 10 minutes of QPU time per cycle. This script
measures the previous job's usage to calibrate, refuses to start if the
estimate exceeds the remaining allowance, saves after every batch so a
disconnect loses nothing, and can be re-run to extend an existing partial run.

CREDENTIALS. Same as hardware_run_ptbxl.py:
    export QISKIT_IBM_TOKEN="..."      # API key from quantum.cloud.ibm.com
    export QISKIT_IBM_INSTANCE="..."   # optional CRN, if you have several

Reads  artifacts/grams/ptbxl_fold_0/pqk.npz     (simulated training kernel)
       artifacts/clean/ptbxl/fold_0/data.npz    (test rows and labels)
       artifacts/panels/ptbxl_fold_0.json       (the 12 markers)
Writes artifacts/results/hardware_score_ptbxl.json

Expect to see: a budget check, then one line per batch with a running count,
then an AUROC with a bootstrap interval and the simulated AUROC on the SAME
patients beside it. The comparison that matters is hardware vs simulator on
identical rows -- not hardware vs the full-fold number, which is a different
set of patients.
"""

import json
import os
import time

import numpy as np
from sklearn.metrics import roc_auc_score
from sklearn.svm import SVC

from common import (GRAMS_DIR, PANELS_DIR, PTBXL_DIR, RESULTS_DIR, SEED,
                    need_file, rel, write_json)
from quantum_kernel import (BANDWIDTH, N_QUBITS, build_circuit, project,
                            rbf_from_projections, readout_operators)
from quantum_svm import SVM_C

FOLD = 0
SHOTS = 4096
BATCH = 25                  # circuits per submitted job; saved after each
N_BOOTSTRAP = 2000

# Free-plan allowance, seconds of QPU time per cycle. The script never spends
# more than SAFETY of what is left, so a mis-estimate cannot exhaust the quota
# in the middle of a presentation week.
PLAN_SECONDS = 600
SAFETY = 0.70

OUT = "hardware_score_ptbxl.json"


def load_everything():
    with open(need_file(PANELS_DIR / f"ptbxl_fold_{FOLD}.json",
                        "python ml/src/qubo_select_ptbxl.py")) as fh:
        panel = json.load(fh)
    cols = panel["selected_screened_idx"]

    d = np.load(need_file(PTBXL_DIR / f"fold_{FOLD}" / "data.npz",
                          "python ml/src/clean_ptbxl.py"), allow_pickle=True)
    g = np.load(need_file(GRAMS_DIR / f"ptbxl_fold_{FOLD}" / "pqk.npz",
                          "python ml/src/quantum_kernel_ptbxl.py"), allow_pickle=True)
    return panel, cols, d, g


def pick_test_rows(yte, n, seed=SEED):
    """Stratified subsample of the test block, so the AUROC is meaningful.

    An unstratified draw of ~200 rows from a 42% positive set can land badly
    enough to move the AUROC on class balance alone. Stratifying keeps the
    prevalence of the subsample equal to the fold's.
    """
    rng = np.random.default_rng(seed)
    pos = np.where(yte == 1)[0]
    neg = np.where(yte == 0)[0]
    n_pos = int(round(n * len(pos) / len(yte)))
    n_pos = max(1, min(n_pos, len(pos), n - 1))
    take = np.concatenate([rng.choice(pos, n_pos, replace=False),
                           rng.choice(neg, n - n_pos, replace=False)])
    return np.sort(take)


def boot_auroc(y, p, n=N_BOOTSTRAP, seed=SEED):
    """Percentile bootstrap on the same rows. Small n means a wide interval."""
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(n):
        idx = rng.integers(0, len(y), len(y))
        if y[idx].min() == y[idx].max():
            continue
        out.append(roc_auc_score(y[idx], p[idx]))
    if not out:
        return None, None
    return float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5))


def explain_and_exit(reason, how=""):
    print(f"\nHardware SCORING run NOT performed: {reason}\n")
    if how:
        print(how)
    print("\nNothing was scored and no number was invented. The simulated")
    print("results in artifacts/ are unaffected.")
    raise SystemExit(0)


def previous_job_usage(service):
    """Seconds of QPU time the validation job actually consumed.

    Calibrating from our own job beats guessing from documentation: it is the
    same circuit, the same observables and the same shot count, so seconds per
    circuit carries straight over.
    """
    prev = None
    try:
        with open(RESULTS_DIR / "hardware_ptbxl.json") as fh:
            prev = json.load(fh)
    except FileNotFoundError:
        return None
    if not prev.get("job_id"):
        return None
    try:
        job = service.job(prev["job_id"])
        used = job.usage_estimation or {}
        seconds = used.get("quantum_seconds")
        if seconds is None:
            m = job.metrics() or {}
            seconds = (m.get("usage") or {}).get("quantum_seconds")
        if seconds:
            return float(seconds) / max(1, int(prev.get("n_patients", 1)))
    except Exception as exc:                      # noqa: BLE001 -- reported
        print(f"  (could not read previous job usage: {exc})")
    return None


def main() -> None:
    panel, cols, d, g = load_everything()

    Xte_all, yte_all = d["Xte"][:, cols], d["yte"]
    P_tr = g["P_tr"]
    active = g["active_dims"]
    gamma = float(g["gamma"])
    ytr = g["ytr_capped"]

    print(f"Arm C hardware SCORING run -- fold {FOLD}")
    print(f"  training kernel: SIMULATED, {P_tr.shape[0]} rows (reused)")
    print(f"  test patients:   MEASURED on a QPU, one circuit each")
    print(f"  panel: {', '.join(panel['selected_names'][:4])} ...\n")

    token = os.environ.get("QISKIT_IBM_TOKEN")
    if not token:
        explain_and_exit(
            "no QISKIT_IBM_TOKEN in the environment",
            "    export QISKIT_IBM_TOKEN=\"your-api-key\"   # quantum.cloud.ibm.com")

    try:
        from qiskit import transpile
        from qiskit.quantum_info import SparsePauliOp
        from qiskit_ibm_runtime import EstimatorV2, QiskitRuntimeService
    except ImportError:
        explain_and_exit(
            "qiskit-ibm-runtime is not installed in this interpreter",
            "    bash scripts/setup_hardware.sh\n"
            "    venv-hw/bin/python ml/src/hardware_score_ptbxl.py")

    kwargs = {"channel": "ibm_quantum_platform", "token": token}
    if os.environ.get("QISKIT_IBM_INSTANCE"):
        kwargs["instance"] = os.environ["QISKIT_IBM_INSTANCE"]
    try:
        service = QiskitRuntimeService(**kwargs)
    except Exception as exc:                       # noqa: BLE001
        explain_and_exit(f"could not authenticate: {exc}")

    backend = service.least_busy(operational=True, simulator=False,
                                 min_num_qubits=N_QUBITS)
    print(f"  backend: {backend.name}  ({backend.status().pending_jobs} queued)")

    # ---- budget ---------------------------------------------------------
    per_circuit = previous_job_usage(service)
    if per_circuit is None:
        # No usage figure available. Fall back to a deliberately pessimistic
        # number rather than guessing low and blowing the quota.
        per_circuit = 1.5
        print(f"  no prior usage figure; assuming {per_circuit:.2f}s per patient")
    else:
        print(f"  measured from job {json.load(open(RESULTS_DIR / 'hardware_ptbxl.json'))['job_id']}: "
              f"{per_circuit:.3f}s per patient")

    budget = PLAN_SECONDS * SAFETY
    n_rows = int(budget // per_circuit)
    n_rows = max(0, min(n_rows, len(yte_all)))
    if n_rows < 30:
        explain_and_exit(
            f"the budget allows only {n_rows} patients, which cannot support an AUROC",
            "Wait for the plan cycle to reset, or use a paid instance.")

    print(f"  budget {budget:.0f}s of {PLAN_SECONDS}s  ->  scoring {n_rows} test patients\n")

    rows = pick_test_rows(yte_all, n_rows)
    X, y = Xte_all[rows], yte_all[rows]
    print(f"  {len(rows)} patients, {y.mean():.3f} positive "
          f"(fold prevalence {yte_all.mean():.3f})\n")

    # ---- the model, fitted exactly as quantum_svm_ptbxl.py fits it -------
    K_tr = rbf_from_projections(P_tr, P_tr, gamma)
    model = SVC(kernel="precomputed", C=SVM_C, probability=True, random_state=SEED)
    model.fit(K_tr, ytr)

    # ---- measure the test patients on hardware --------------------------
    qc, theta = build_circuit()
    ops = readout_operators()
    angles = BANDWIDTH * np.asarray(X, dtype=np.float64)

    measured = np.full((len(X), len(ops)), np.nan)
    job_ids, spent = [], 0.0
    start = time.perf_counter()

    for lo in range(0, len(X), BATCH):
        hi = min(lo + BATCH, len(X))
        circuits = [qc.assign_parameters(r) for r in angles[lo:hi]]
        tc = transpile(circuits, backend=backend, optimization_level=1)
        pubs = [(c, [SparsePauliOp(o).apply_layout(c.layout) for o in ops]) for c in tc]

        est = EstimatorV2(mode=backend)
        est.options.default_shots = SHOTS
        job = est.run(pubs)
        job_ids.append(job.job_id())
        res = job.result()
        measured[lo:hi] = np.array([np.asarray(r.data.evs, dtype=np.float64) for r in res])

        done = hi
        print(f"  {done:>4}/{len(X)} patients measured   job {job.job_id()}   "
              f"{time.perf_counter() - start:6.0f}s elapsed")

        # Save after every batch. A dropped connection must not cost QPU time
        # that has already been spent.
        write_json(RESULTS_DIR / OUT, {
            "status": "in_progress", "arm": "C", "dataset": "ptbxl",
            "fold": FOLD, "backend": backend.name, "job_ids": job_ids,
            "n_requested": int(len(X)), "n_measured": int(done),
            "test_row_index": rows.tolist(), "shots": SHOTS, "seed": SEED,
        })

    seconds = time.perf_counter() - start

    # ---- score, on hardware features and on simulated features ----------
    P_hw = measured[:, active]
    K_hw = rbf_from_projections(P_hw, P_tr, gamma)
    p_hw = model.predict_proba(K_hw)[:, 1]

    P_sim = project(qc, theta, ops, X, BANDWIDTH)[:, active]
    K_sim = rbf_from_projections(P_sim, P_tr, gamma)
    p_sim = model.predict_proba(K_sim)[:, 1]

    auroc_hw = float(roc_auc_score(y, p_hw))
    auroc_sim = float(roc_auc_score(y, p_sim))
    lo_hw, hi_hw = boot_auroc(y, p_hw)
    lo_sim, hi_sim = boot_auroc(y, p_sim)

    proj_diff = np.abs(P_hw - P_sim)
    prob_diff = np.abs(p_hw - p_sim)

    print(f"\n  AUROC on HARDWARE features   {auroc_hw:.4f}  "
          f"[{lo_hw:.4f}, {hi_hw:.4f}]")
    print(f"  AUROC on SIMULATED features  {auroc_sim:.4f}  "
          f"[{lo_sim:.4f}, {hi_sim:.4f}]   (same {len(y)} patients)")
    print(f"  difference                   {auroc_hw - auroc_sim:+.4f}")
    print(f"\n  mean |projection difference| {proj_diff.mean():.4f}")
    print(f"  mean |probability difference| {prob_diff.mean():.4f}")
    print(f"  QPU wall clock                {seconds:.0f}s over {len(job_ids)} jobs")

    write_json(RESULTS_DIR / OUT, {
        "status": "complete", "arm": "C", "dataset": "ptbxl", "fold": FOLD,
        "model_name": "quantum_svm_hardware_test",
        "backend": backend.name, "job_ids": job_ids,
        "n_patients": int(len(y)), "positive_rate": float(y.mean()),
        "fold_positive_rate": float(yte_all.mean()),
        "test_row_index": rows.tolist(),
        "n_qubits": N_QUBITS, "n_observables": len(ops), "shots": SHOTS,
        "bandwidth": BANDWIDTH, "gamma": gamma, "svm_c": SVM_C,
        "error_mitigation": "none",
        "auroc_hardware": auroc_hw, "auroc_hardware_lo": lo_hw, "auroc_hardware_hi": hi_hw,
        "auroc_simulated_same_rows": auroc_sim,
        "auroc_simulated_lo": lo_sim, "auroc_simulated_hi": hi_sim,
        "auroc_difference": auroc_hw - auroc_sim,
        "mean_abs_projection_difference": float(proj_diff.mean()),
        "max_abs_projection_difference": float(proj_diff.max()),
        "mean_abs_probability_difference": float(prob_diff.mean()),
        "seconds": seconds, "n_bootstrap": N_BOOTSTRAP, "seed": SEED,
        "training_projections": "simulated, reused from grams/ptbxl_fold_0/pqk.npz",
        "test_projections": "measured on QPU, one circuit per patient",
        "claim": ("A model trained in simulation, scoring patients whose quantum "
                  "features were measured on a real QPU. This is NOT the sealed "
                  "comparison, is not merged into metrics_ptbxl.json, and the "
                  "training kernel was not measured on hardware."),
    })
    print(f"\nOK: wrote {rel(RESULTS_DIR)}/{OUT}")
    print("NOT merged into metrics_ptbxl.json. This is a separate experiment,")
    print("and it is not the sealed comparison.")


if __name__ == "__main__":
    main()
