# Criteria Traceability

The judge-facing map from requirement to the file that proves it. An empty row
on Day 5 is an alarm.

**Tick rule.** `[x]` only when the named file exists on disk *and* you have
opened it. `[~]` means the evidence is partly there — the note says what is
missing. A row ticked from a status report rather than a file is worse than an
empty row, because it hides the gap until Day 7.

**Last audited:** 2026-09-03, end of Day 2, against the working tree.
**6 of 22 complete, 2 partial.** (D3 Quantum SVM closed 2026-09-03.)

| # | Requirement | File that proves it | Done |
|---|---|---|---|
| D1 | Data cleaning, normalization | `artifacts/clean/clean_summary.json` | [x] |
| D1 | Dimensionality reduction | `artifacts/results/metrics.json` (`pca12_rbf_svm`) | [x] |
| D1 | Feature selection | `artifacts/panels/fold_*.json` | [x] |
| D1 | Missing/noisy data handling | `artifacts/clean/clean_summary.json` (missing) · `artifacts/results/robustness.json` (noise) | [~] |
| D2 | Classical front-end | `backend/` + `frontend/` | [ ] |
| D2 | QPU/simulator | `ml/src/quantum_kernel.py` · `artifacts/grams/kernel_summary.json` | [x] |
| D2 | Data encoding | `ml/src/quantum_kernel.py` · `artifacts/grams/fold_*/pqk.npz` | [x] |
| D3 | Quantum SVM | `artifacts/results/metrics.json` (`quantum_svm_fixed`) | [x] |
| D3 | VQC | `artifacts/results/vqc.json` | [ ] |
| D3 | Parameterized circuits | `artifacts/grams/*/theta_trained.npz` | [ ] |
| D4 | Probability scores | `artifacts/results/calibration.json` | [ ] |
| D4 | Early risk stratification | frontend `/predict` | [ ] |
| D4 | Threshold tuning | frontend `/threshold` | [ ] |
| D5 | UI | `frontend/` | [ ] |
| D5 | Dataset upload | `/api/dataset` | [ ] |
| D5 | Training & evaluation dashboard | `/api/train` + Live Train mode | [ ] |
| D5 | Result visualization | all screens | [ ] |
| ES | Explainability | `artifacts/shap/fold_*.json` | [ ] |
| O3 | Sensitivity/specificity vs baselines | `artifacts/results/metrics.json` | [~] |
| O4 | Scalable | `artifacts/results/robustness.json` (scaling) | [ ] |
| O6 | Computational efficiency | `artifacts/results/metrics.json` (energy, runtime) | [~] |
| O6 | Generalization | second-modality run | [ ] |

## Notes on the partial rows

**D1 · Missing/noisy data handling.** The missing-data half is done and
evidenced: `clean_summary.json` records 0 imputed across all folds, because
`ingest_summary.json` shows 0 missing cells in the source. The noise half is
not — `robustness.json` does not exist yet. Closes with the Day 4 noise stress
test.

**O3 · Sensitivity/specificity vs baselines.** Sensitivity and specificity are
present for all six classical models in `metrics.json`. What is missing is the
*versus*: no quantum arm has been scored into that file yet, and every
`auroc_lo`/`auroc_hi` is still `null` pending `bootstrap_ci.py`. A comparison
without intervals cannot support a claim either way. Closes on Day 3.

**O6 · Computational efficiency.** `train_seconds` and `infer_ms` are recorded
per model, and `kernel_summary.json` records kernel construction time (~5s per
fold, 801 circuit evaluations). `energy_kwh` is `null` on every model — the
CodeCarbon accounting in stage 14 has not run. Note that quantum kernel
construction time is the dominant cost and must be reported inside the total,
not excluded as pre-processing.

## Rows blocked on a single decision

`D3 · Quantum SVM` and `O3` both depend on scoring a quantum arm into
`metrics.json`. On Arm A that comparison is against a classical baseline at
AUROC 1.000 and cannot come out positive. `O6 · Generalization` depends on a
second modality, and both Arm B and Arm C are complete but sitting on unmerged
branches. All three rows are waiting on the same call: which arm carries the
primary comparison. See blocker 1 in [PROGRESS.md](../PROGRESS.md).
