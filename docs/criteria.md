# Criteria Traceability

The judge-facing map from requirement to the file that proves it. An empty row
on Day 5 is an alarm.

**Tick rule.** `[x]` only when the named file exists on disk *and* you have
opened it. `[~]` means the evidence is partly there — the note says what is
missing. A row ticked from a status report rather than a file is worse than an
empty row, because it hides the gap until Day 7.

**Last audited:** 2026-09-06, Day 5, by Pranika, against the working tree on
`main`. Every `[x]` below names a file that was opened and read during this
audit; nothing was ticked from a status report. Every cited JSON artifact was
also checked with `git check-ignore` and is committed, so a judge cloning the
repository can open all of them.
**21 of 22 complete, 1 partial.** Re-audited 2026-09-06 after the arm C
trained-kernel scoring pass closed O3.

> **Audit correction.** The previous audit (2026-09-04) predated the backend,
> arm C's scoring run and the frontend's wiring to real data. It marked 14 rows
> `[ ]` that were already provable, and stated that `backend/` contained "no
> Python at all", which has not been true since Day 4. The table below was
> rebuilt against the working tree rather than edited.

| # | Requirement | File that proves it | Done |
|---|---|---|---|
| D1 | Data cleaning, normalization | `artifacts/clean/clean_summary.json` | [x] |
| D1 | Dimensionality reduction | `artifacts/results/metrics.json` (`pca12_rbf_svm`) | [x] |
| D1 | Feature selection | `artifacts/panels/fold_*.json` | [x] |
| D1 | Missing/noisy data handling | `artifacts/clean/clean_summary.json` (missing) · `artifacts/results/robustness.json` (`noise_stress`) | [x] |
| D2 | Classical front-end | `backend/app/main.py` · `frontend/app/` | [x] |
| D2 | QPU/simulator | `ml/src/quantum_kernel.py` · `artifacts/grams/kernel_summary.json` | [x] |
| D2 | Data encoding | `artifacts/grams/kernel_summary.json` (`encoding`) · `ml/src/quantum_kernel.py` | [x] |
| D3 | Quantum SVM | `artifacts/results/metrics.json` (`quantum_svm_fixed`, `quantum_svm_trained`) · `artifacts/results/metrics_ptbxl.json` (`quantum_svm_fixed`) | [x] |
| D3 | VQC | `artifacts/results/vqc.json` | [x] |
| D3 | Parameterized circuits | `artifacts/results/vqc.json` (48 trainable parameters, SPSA) · `ml/src/trainable_kernel.py` | [x] |
| D4 | Probability scores | `artifacts/results/calibration.json` | [x] |
| D4 | Early risk stratification | `artifacts/results/calibration.json` (`risk_tiers`, sealed) · `frontend/app/predict/page.tsx` | [x] |
| D4 | Threshold tuning | `frontend/app/threshold/page.tsx` · `/api/predictions` | [x] |
| D5 | UI | `frontend/app/*/page.tsx` — ten screens, all served from the live API | [x] |
| D5 | Dataset upload | `POST /api/ingest/profile` in `backend/app/main.py` · `frontend/app/dataset/page.tsx` | [x] |
| D5 | Training & evaluation dashboard | `/api/train` + `frontend/app/run/page.tsx` · `frontend/app/scoreboard/page.tsx` | [x] |
| D5 | Result visualization | all ten screens; kernel heatmap, trade-off curve, sweeps | [x] |
| ES | Explainability | `artifacts/shap/fold_*.json` · `frontend/app/predict/page.tsx` | [x] |
| O3 | Sensitivity/specificity vs baselines | `artifacts/results/metrics.json` · `artifacts/results/metrics_ptbxl.json` · `docs/verdict.md` | [x] |
| O4 | Scalable | `artifacts/results/scaling.json` | [x] |
| O6 | Computational efficiency | `artifacts/results/metrics.json` (`train_seconds`, `infer_ms`) | [~] |
| O6 | Generalization | `artifacts/results/metrics_ptbxl.json` (arm C scored, 21,799 recordings) | [x] |

## Notes on the partial rows

**O6 · Computational efficiency.** `train_seconds` and `infer_ms` are recorded
per model on both arms, and `kernel_summary.json` records kernel construction
time, which is the dominant cost and is reported inside the total rather than
excluded as pre-processing. `artifacts/results/scaling.json` measures cost
against circuit width. What is missing is energy: `energy_kwh` is `null` for
every model on every arm, because the CodeCarbon accounting never ran. Either
run it or drop the energy claim from the slide — do not present a runtime
number as an energy number.

## Standing findings

**1. Cite committed artifacts, not gitignored ones.** `artifacts/**/*.npz` is
gitignored and regenerated locally, so a row proved only by an `.npz` cannot be
audited from a clean clone. `D3 · Parameterized circuits` therefore cites
`vqc.json` — which is committed and records the 48 trainable parameters and the
SPSA optimiser — alongside `trainable_kernel.py`. The `theta_trained.npz` files
exist on this machine for all five folds on both arms, but they are evidence
only for someone standing at this laptop.

**2. The one-circuit-per-patient rule holds.** `kernel_summary.json` records
`"circuit_evaluations": "one per patient"` and `n_circuit_evaluations: 801` on
every arm-A fold, against 801 patients. The pairwise trap named in `CLAUDE.md`
was avoided.

**3. The framework disagreement is resolved.** The 2026-09-04 audit found
`CLAUDE.md` claiming PennyLane while the code used Qiskit. `CLAUDE.md` now
states Qiskit, matching `quantum_kernel.py` and
`kernel_summary.json`'s `"framework": "qiskit"`.

**4. The arm decision is made.** The 2026-09-04 audit listed three rows blocked
on "which arm carries the primary comparison". Arm C carries it, arm A is
reported as an honest null, and both are scored. The arm C trained-kernel
scoring pass has since run, so O3 is closed and the declared deviation in
`verdict.md` no longer stands.

## Open items that are not requirements

Tracked here because they affect how the result should be presented, not
because a deliverable depends on them.

- **The seal is unpublished.** `artifacts/results/seal.json` has an empty
  `url`. The hash proves the protocol has not changed since 2026-09-02; it does
  not prove the protocol predates the results, because the repository is
  private and its timestamps are not externally verifiable. See
  `docs/EVALUATION.md`.
- **No hardware run.** `artifacts/results/hardware.json` records
  `attempted: true, completed: false` with the reason (no `QISKIT_IBM_TOKEN`).
  Reported on the Limitations screen rather than omitted.
