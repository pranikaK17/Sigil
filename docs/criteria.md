# Criteria Traceability

The judge-facing map from requirement to the file that proves it. An empty row
on Day 5 is an alarm.

**Tick rule.** `[x]` only when the named file exists on disk *and* you have
opened it. `[~]` means the evidence is partly there — the note says what is
missing. A row ticked from a status report rather than a file is worse than an
empty row, because it hides the gap until Day 7.

**Last audited:** 2026-09-04, Day 3, by Mili, against the working tree with
`main` merged in. Every `[x]` and `[~]` below names a file that was opened and
read during this audit; nothing was ticked from a status report.
**6 of 22 complete, 5 partial.** (D3 Quantum SVM closed 2026-09-03. D5 UI and
O6 Generalization raised to partial 2026-09-04.)

> **Audit correction.** The previous header read "2 partial" while the table
> carried three `[~]` rows. The count is now derived from the table.

| # | Requirement | File that proves it | Done |
|---|---|---|---|
| D1 | Data cleaning, normalization | `artifacts/clean/clean_summary.json` | [x] |
| D1 | Dimensionality reduction | `artifacts/results/metrics.json` (`pca12_rbf_svm`) | [x] |
| D1 | Feature selection | `artifacts/panels/fold_*.json` | [x] |
| D1 | Missing/noisy data handling | `artifacts/clean/clean_summary.json` (missing) · `artifacts/results/robustness.json` (noise) | [~] |
| D2 | Classical front-end | `backend/` + `frontend/` | [ ] |
| D2 | QPU/simulator | `ml/src/quantum_kernel.py` · `artifacts/grams/kernel_summary.json` | [x] |
| D2 | Data encoding | `artifacts/grams/kernel_summary.json` (`encoding`) · `ml/src/quantum_kernel.py` | [x] |
| D3 | Quantum SVM | `artifacts/results/metrics.json` (`quantum_svm_fixed`) | [x] |
| D3 | VQC | `artifacts/results/vqc.json` | [ ] |
| D3 | Parameterized circuits | `artifacts/grams/*/theta_trained.npz` | [ ] |
| D4 | Probability scores | `artifacts/results/calibration.json` | [ ] |
| D4 | Early risk stratification | frontend `/predict` | [ ] |
| D4 | Threshold tuning | frontend `/threshold` | [ ] |
| D5 | UI | `frontend/src/app/*/page.tsx` (8 screens, mock-backed) | [~] |
| D5 | Dataset upload | `/api/dataset` | [ ] |
| D5 | Training & evaluation dashboard | `/api/train` + Live Train mode | [ ] |
| D5 | Result visualization | all screens | [ ] |
| ES | Explainability | `artifacts/shap/fold_*.json` | [ ] |
| O3 | Sensitivity/specificity vs baselines | `artifacts/results/metrics.json` | [~] |
| O4 | Scalable | `artifacts/results/robustness.json` (scaling) | [ ] |
| O6 | Computational efficiency | `artifacts/results/metrics.json` (energy, runtime) | [~] |
| O6 | Generalization | `artifacts/clean/ptbxl/feature_summary.json` (Arm C features; no model scored yet) | [~] |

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

**D5 · UI.** Eight screens exist under `frontend/src/app/` — `dataset`,
`envelope`, `markers`, `predict`, `quantum`, `robustness`, `scoreboard`,
`threshold` — with real components (`Card`, `Stat`) and real layout.
`predict/page.tsx` was opened during this audit: it renders probability, risk
tier, and SHAP influence, but every value comes from `mockPredict` in
`@/lib/mock`. That is the intended Day-2 state per `CONTRACTS.md`, which says
the frontend builds against mock data before real data exists. It cannot close
until a backend serves it, and `backend/` currently contains two files:
`requirements.txt` and `app/routers/.gitkeep`. No Python at all.

**O6 · Generalization.** Arm C now has a genuine second-modality feature
matrix: 21,799 ECG recordings x 120 features, written by
`ml/src/ptbxl_features.py` and described in
`artifacts/clean/ptbxl/feature_summary.json`. The row stays partial because
generalisation means a *run*, and no model has been scored on this matrix yet.
Features existing is not a result.

## Findings from the 2026-09-04 audit

**1. `primary_comparison` names a model that does not exist.**
`artifacts/results/metrics.json` sets
`primary_comparison.quantum = "quantum_svm_trained"`, but the `models` array
contains no such entry. The only quantum arm scored is `quantum_svm_fixed`
(AUROC 1.000, sensitivity 1.000, specificity 0.998). `delta_auroc`, `delta_lo`,
`delta_hi` and `verdict` are all `null`. Until either the trained arm is scored
or the pointer is repointed, the headline comparison references nothing. This
blocks `D3 · VQC`, `O3`, and the significance test.

**2. The docs and the code disagree on the quantum framework.**
`CLAUDE.md` states that markers are encoded "via PennyLane". The actual
implementation imports Qiskit — `ml/src/quantum_kernel.py` uses
`qiskit.QuantumCircuit`, `ParameterVector` and `quantum_info.Statevector`, and
`kernel_summary.json` records `"framework": "qiskit"`. The code is the truth;
`CLAUDE.md` is stale. Worth fixing before a judge reads both. The QUBO half of
that section is accurate — `qubo_select.py` does use `neal`.

**3. The one-circuit-per-patient rule holds.** `kernel_summary.json` records
`"circuit_evaluations": "one per patient"` and `n_circuit_evaluations: 801` on
every fold, against 801 patients. The pairwise trap named in `CLAUDE.md` was
avoided.

**4. `pqk.npz` cannot be audited from a clean tree.** The `D2 · Data encoding`
row previously cited `artifacts/grams/fold_*/pqk.npz`; zero such files exist
here, because `artifacts/**/*.npz` is gitignored and they are regenerated
locally. The evidence pointer now names `kernel_summary.json` and
`quantum_kernel.py`, both of which can actually be opened by anyone who clones
the repository. Cite gitignored artifacts only alongside a committed summary.

## Rows blocked on a single decision

`D3 · Quantum SVM` and `O3` both depend on scoring a quantum arm into
`metrics.json`. On Arm A that comparison is against a classical baseline at
AUROC 1.000 and cannot come out positive. `O6 · Generalization` depends on a
second modality, and both Arm B and Arm C are complete but sitting on unmerged
branches. All three rows are waiting on the same call: which arm carries the
primary comparison. See blocker 1 in [PROGRESS.md](../PROGRESS.md).
