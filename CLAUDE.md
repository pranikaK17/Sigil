# CLAUDE.md

Context for Claude Code working in this repository. Read this first, then the file in `docs/` relevant to your task.

## What this project is

**Egreen Quanta** — a hybrid quantum-classical machine learning platform for early disease detection. Built for Smart India Hackathon 2026, problem **SIH26139**, MedTech/BioTech/HealthTech theme.

The system takes a biomedical dataset with thousands of measurements per patient, reduces it to a panel of 12 markers using quantum optimisation, classifies patients using a quantum kernel, explains predictions, abstains when uncertain, and benchmarks honestly against classical baselines under a cryptographically pre-committed protocol.

**One-line pitch:** we pick medical markers the way you'd build an investment portfolio — so they don't all fail on the same patient — and we seal our evaluation protocol before running anything, so results can be verified.

## Team context

Six people. One technical lead who owns all integration and writes scaffolds a day ahead. Five members with limited coding experience who run scripts, tune parameters, verify outputs, and document. Assume any code you write may be run by someone who cannot debug it.

**Timeline:** seven days to the internal round.

## Repository map

| Path | Contains |
|---|---|
| `ml/src/` | Python pipeline scripts. Run from terminal. Write to `artifacts/`. |
| `ml/tests/` | pytest suite. `test_no_leakage.py` is the critical one. |
| `backend/app/` | FastAPI. Reads `artifacts/`, serves JSON. Does not train models. |
| `frontend/` | Next.js 15 + TypeScript + Tailwind + Recharts. Reads the backend. |
| `artifacts/` | Everything the pipeline produces. `.npz` and `.png` are gitignored; JSON results are committed. |
| `commitment/` | The sealed evaluation protocol. **Never modify after Day 1.** |
| `data/raw/` | Downloaded CSVs. Gitignored. |
| `docs/` | All project context. Start here. |
| `scripts/` | `setup.sh` (one-command install) and `check_env.py` (the import check). |
| `SETUP.md` | Teammate-facing setup guide. Assumes no prior knowledge of the project. |
| `documentation.md` | The work log — day, person, task, what was produced. |
| `PROGRESS.md` | Per-day tick boxes for all seven days. What is actually finished. |

## Version control

Remote: `https://github.com/pranikaK17/Sigil` — **private**. Default branch `main`.

- The repository holds source, docs, and the sealed protocol. It does not hold the dataset: `data/raw/*.csv` is gitignored, so a fresh clone cannot run the pipeline until someone downloads the data per `docs/DATA.md`.
- Cloud sessions (claude.ai/code) work against this remote and can write code, docs, and tests with the laptop closed. They cannot run the pipeline, for the reason above.
- `commitment/protocol.yaml` is committed. Its git history is part of the credibility argument: it shows the seal predates the results. Do not rewrite history on that file.

## Documentation index

| File | Read it when |
|---|---|
| `docs/PROBLEM_STATEMENT.md` | You need the official requirements verbatim |
| `docs/ARCHITECTURE.md` | You're touching more than one layer |
| `docs/DATA.md` | You're working with the dataset |
| `docs/PIPELINE.md` | You're writing or modifying an ML stage |
| `docs/CONTRACTS.md` | You're writing anything that reads or writes an artifact |
| `docs/EVALUATION.md` | You're computing or reporting a metric |
| `docs/FRONTEND.md` | You're building a screen or a backend route |
| `docs/CONVENTIONS.md` | Before writing any code |
| `docs/BUILD_PLAN.md` | You need to know what happens on which day |
| `docs/ASSIGNMENTS.md` | You are allocating the five members across Days 3–7 |
| `docs/TASK_BRIEFS.md` | You are handing a member a task they will run with an AI assistant |
| `PROGRESS.md` | You need to know what is actually finished, day by day |
| `docs/LIMITATIONS.md` | You're writing anything user-facing or making a claim |
| `docs/GLOSSARY.md` | A term is unfamiliar |
| `SETUP.md` | Someone cannot run a script, or a new member is joining |
| `documentation.md` | You need to know what has actually been done and by whom |

These four are working documents — you fill them in as work lands, rather than reading them for context:

| File | Fill it in when |
|---|---|
| `docs/data_card.md` | Day 1, on download. Licence quoted verbatim, never paraphrased. |
| `docs/criteria.md` | Each stage lands. An empty row on Day 5 is an alarm. |
| `docs/verdict.md` | After `ml/src/significance.py` runs. One sentence, stated plainly. |
| `docs/limitations_page.md` | Before Screen 8 is built. This text ships to users. |
| `PROGRESS.md` | Any task lands, or a day closes. Tick only against a file you opened. |

## Non-negotiable rules

These exist because breaking them invalidates the project.

1. **One fold manifest.** `artifacts/folds/fold_manifest.json` is the only source of train/calibration/test splits. Never generate splits anywhere else. Never use `train_test_split` in a pipeline script.

2. **Fit only on training folds.** Every statistic — imputation medians, clipping percentiles, standardisation parameters, feature rankings, QUBO inputs, bandwidth selection, circuit parameters, SHAP background, calibration — is computed from training data only. Leakage is the failure mode that destroys this project in questioning.

3. **Modules communicate through files.** No pipeline script imports another pipeline script's state. The backend never imports ML code. Read and write `artifacts/`.

4. **The backend does not train.** It reads cached artifacts and serves JSON. The single exception is `/api/train`, which runs a reduced configuration with a hard timeout and falls back to cached results.

5. **Never fabricate numbers.** If a value isn't computed yet, return `{"ready": false}` and let the frontend show an empty state. A placeholder that looks real is worse than a blank panel.

6. **Never modify `commitment/`** after the hash is published. The seal is the project's credibility mechanism.

7. **No claims of quantum advantage** unless the 95% confidence interval of the AUROC difference excludes zero. The expected and acceptable outcome is no significant difference.

8. **Log every task in `documentation.md`.** One row per task in the day's table — day, slot, person, task, status, output file — plus a short section recording the numbers actually seen, any bug caught, and anything that broke. Update it the same day the work lands. Errors and their fixes go in the table at the bottom, always.

9. **No AI co-authorship in git history.** Never add a `Co-Authored-By: Claude` trailer, a `Generated with Claude Code` line, or any equivalent attribution to a commit message or pull request body. Commits are authored by the team member who ran the work. This applies to every session, local or cloud.

## Quantum components

Only two stages are quantum. Everything else is ordinary Python. Both run on
**all three arms** — the encoding, bandwidth, readout operators and gamma
heuristic are imported from `quantum_kernel.py` by every arm's script, so the
three arms cannot silently drift apart.

- **Marker selection** — a QUBO (choose 12 from 300, rewarding strength and penalising shared errors), solved with `neal` simulated annealing. The same formulation runs on real annealing hardware unmodified.
- **Patient similarity** — 12 markers encoded as rotations on 12 qubits via **Qiskit**, producing a projected quantum kernel. **One circuit evaluation per patient, never per pair.** The pairwise variant is ~400× slower and is a known trap.
  Simulated exactly with `qiskit.quantum_info.Statevector`; `qiskit-aer` is deliberately not a dependency. The same circuit object is what would be submitted to IBM hardware.

## Current status

Update this section as work lands. Per-day task checklists live in
`PROGRESS.md`; narrative detail and the numbers actually seen live in
`documentation.md`.

**Day 1 complete (2026-09-02).** Environment pinned to Python 3.11/3.12, dataset
downloaded, folds frozen, protocol sealed. Sealed hash:
`8735533aa890057016c617d32da280c444cf6952b50562978570892740e1c2b4`.

**Days 2–3 complete (2026-09-03).** Cleaning, screening, QUBO panel selection,
the quantum kernel, the classical baselines and the quantum SVM have all run
across five folds. The kernel was ported from PennyLane to Qiskit and verified
exact (worst element difference 2.287e-14).

**Day 5 complete (2026-09-06).** The frontend is no longer a mockup. Every
screen reads the live API, the mock data file is deleted, and the platform now
has the three interactive pieces Deliverable 5 asks for: a threshold tool that
recomputes the confusion matrix live from held-out predictions, a cohort
explorer over real patients, and a streamed training run. CSV upload profiles a
user's dataset without training on it.

**Day 4 complete (2026-09-05).** Arm C (PTB-XL ECG) was promoted to carry
the primary comparison. Its fold manifest, cleaning, QUBO selection, quantum
kernel and scoring stages are built; `bootstrap_ci.py` and `significance.py`
now exist and have run on **both** arms; the backend serves the artifacts.
`docs/verdict.md` carries the outcome for arm A and arm C.

**The arm decision is made: arm C carries the primary comparison.** Arm A's
intervals settle it. `bootstrap_ci.py` ran the sealed
`bootstrap_2000_paired_indices` and every model except `dummy` returned a
**zero-width 95% CI of [1.0000, 1.0000]**. `dummy` is 0.4867 [0.4534, 0.5205],
straddling 0.500, so the labels are sound and the ceiling is a property of the
task rather than leakage. The sealed difference on arm A is exactly 0.0000 and
no advantage is provable in either direction. Arm A is not abandoned and its
seal is untouched — it is reported as the honest null result it is.

Arm C gives 21,799 recordings from 18,869 patients and **~4,356 test
recordings per fold, 27x arm A's 160**. Its folds are the dataset authors' own
`strat_fold`, used unchanged and paired 2/2/6 into five; 0 of 18,869 patients
span two official folds, so the split is patient-disjoint without us having to
defend a split of our own, and the arm needs no seed.

**The protocol deviation is closed (2026-09-06).** `quantum_svm_ptbxl.py` →
`bootstrap_ci.py` → `significance.py` were re-run once all five
`artifacts/grams/ptbxl_fold_*/theta_trained.npz` existed.
`quantum_svm_trained` is now scored on arm C at **0.8089 [0.8033, 0.8146]**,
so the sealed comparison has a real result on the arm that carries it. There
is no longer a substitution on the slide. `commitment/protocol.yaml` was never
edited and the seal re-verified unchanged.

**The sealed test passes on arm C, and the headline is still not "quantum
advantage."** `quantum_svm_trained` minus `rbf_svm` is **+0.0030
[0.0022, 0.0037]**, which excludes zero, so the sealed rule fires. But the
sealed rule names one comparator. Against the full board the quantum arm ranks
**3 of 9**, and `pca12_rbf_svm` at 0.8314 beats it by +0.0225 — 7.5x the
sealed margin. `significance.py` prints that context itself and
`docs/verdict.md` carries it under the heading "This is not a quantum-advantage
result". Report the sealed outcome and the ranking together; reporting the
first without the second would not survive questioning.

The trained kernel barely moves the fixed one (0.8089 vs 0.8088) because
kernel-target alignment gained only ~1e-4 over 60 SPSA steps from a
zero-initialised theta, which by construction reproduces the fixed kernel.
That is a finding, not a bug: the learned angles buy essentially nothing here.

- [x] Fold manifest generated — 801 patients, 5 folds, 480/161/160, seed 42
- [~] Protocol sealed — hash committed and reproducible, re-verified intact
      2026-09-05; **not yet published anywhere public**, and `seal.json` still
      has an empty `url` field
- [x] Data cleaned — 20,054–20,084 features kept per fold, 0 imputed
- [x] Screened to 300 candidates — pairwise overlap 253–267 of 300
- [x] Arm A data card — complete. No `TBD` fields. Licence and the required
      citation both quoted verbatim and re-verified against the live UCI page
      on 2026-09-03
- [x] Arm B (Parkinson's) — **fully scored 2026-09-06.** Cleaned,
      grouped-split, panel-selected, kernelled and scored:
      `metrics_parkinsons.json` holds the same model line-up as arms A and C.
      Unlike arm A it does **not** saturate — `random_forest` 0.8094,
      `logistic_regression` 0.8028, `rbf_svm` 0.7671, `dummy` 0.4659 — so it
      discriminates between models on ~150 test rows per fold.
      New scripts: `quantum_kernel_parkinsons.py`,
      `trainable_kernel_parkinsons.py`, `baselines_parkinsons.py`,
      `quantum_svm_parkinsons.py`
- [x] Arm B grouped fold manifest — `fold_manifest_parkinsons.json`, group key
      `id`, 252 groups over 756 rows, 5 folds, seed 42. Verified on real data.
      The grouped code path was fixture-tested first and has now run on real
      data for both arm B and arm C
- [x] Classical baselines — six models, all five folds; **all at AUROC 1.000
      except `dummy` at 0.487.** CIs now filled: every model except `dummy`
      has a zero-width interval of [1.0000, 1.0000]
- [x] QUBO panel selection — 12 of 300 per fold; shared failure 0.031–0.039 vs
      0.089–0.144 for a naive top-12; stability 6–12 of 20 seeds. Anneal alone
      loses to greedy; a 1-swap refinement does most of the optimisation and
      all three objectives are reported side by side
- [x] Quantum kernel — 801 circuit evaluations per fold in ~5s (O(n) path
      verified); no concentration; 24 of 36 projection dims active
- [x] Quantum SVM scored — both `quantum_svm_fixed` and `quantum_svm_trained`,
      all five folds, on **both** arms. Arm A: 1.000 like every classical arm,
      confirming the saturation is a property of the task rather than of the
      classical models. Arm C: 0.8088 and 0.8089. No stage is cut and there is
      no outstanding protocol deviation
- [x] Grouped fold support — `make_folds.py` writes arm B's manifest with a
      subject-level split; arm A's manifest is guarded against drift
- [x] Arm C (PTB-XL) merged and running — 21,799 recordings / 18,869 patients,
      120 ECG features, official patient-stratified folds, 0 patients spanning
      a fold. QUBO stability 20/20 seeds and panel agreement 8-12 of 12,
      both far better than arm A
- [x] Bandwidth swept — `bandwidth.json`, 3-fold CV inside training rows. CV
      prefers c = 0.05, results use c = 0.2; the curve is flat and the
      disagreement is shown rather than silently corrected
- [x] Trainable circuit — `theta_trained.npz` for all five folds on both arms.
      A bug leaving the parameters dead (rotations outside the entanglers) was
      found and fixed in `e0b1119`
- [x] VQC arm — `vqc.json`, 12 qubits, 48 parameters, SPSA. 0.9469 on arm A,
      0.5555 on arm C; reported including where it is the weakest arm
- [x] Calibration and risk tiers — `calibration.json`, tiers sealed at
      0.20 / 0.60, fitted on the calibration split only
- [x] Abstention with coverage validation — `abstention.json`, sealed target
      0.90, confidence `|2p - 1|`, coverage gaps recorded not smoothed
- [x] SHAP — `artifacts/shap/fold_*.json`, TreeExplainer on `random_forest`,
      background 100 training rows, seed 42
- [x] Significance testing — `significance.py` applies the sealed rule and
      writes `docs/verdict.md`; run on both arms and **both now return a
      result**. Arm A: +0.0000 [0.0000, 0.0000], no significant difference.
      Arm C: +0.0030 [0.0022, 0.0037], the sealed rule fires — read with the
      ranking context above, never on its own
- [x] Robustness suite — `robustness.json`: label permutation (collapses to
      0.523, no leakage), noise stress, prevalence sweep, marker dropout
- [x] Backend routes — FastAPI over the artifacts: health, arms, dataset,
      seal, protocol, results, panel, quantum, predictions, verdict,
      calibration, robustness, abstention, bandwidth, scaling, vqc, hardware,
      plus honest `ready:false` for the stages that were cut. Imports nothing
      from `ml/src`; trains nothing
- [x] Frontend screens — ten screens on `main`, grouped Pipeline / Use it /
      Evidence, with a global arm switcher and per-fold and per-model controls
- [x] Frontend wired to real data — `lib/mock.ts` is **deleted** and there is
      no `USE_MOCK` flag. Every number is fetched from the backend; a stage
      with no artifact renders "Not computed yet" and the command that would
      produce it. Verified in a browser across all eleven routes: real data,
      zero console errors
- [x] Dataset upload — `POST /api/ingest/profile` stores a CSV under
      `data/uploads/` and reports rows, columns, missingness and candidate
      label columns. Profiles only; it does not train and does not guess the
      target
- [x] Live Train mode — `/run` streams `/api/train` over SSE and shows the
      cached full-pipeline figure beside the live reduced one throughout
- [x] Scaling measured — `scaling.json`, widths 4–12 qubits, wall clock and
      ms/patient. The simulator's exponential cost is labelled as such
- [ ] Hardware validation run — `hardware.json` records `attempted: true,
      completed: false`, reason: no `QISKIT_IBM_TOKEN`. Stated on the
      Limitations screen rather than omitted
- [ ] Energy accounting — `energy_kwh` is `null` on every model on every arm.
      State the efficiency claim as runtime, never as energy
- [x] Criteria traceability — re-audited 2026-09-06 after the arm C scoring
      pass: 21 of 22 rows in `docs/criteria.md` complete, 1 partial
      (O6, pending energy), 0 empty
- [~] Statistical power — arm A is proven unable to resolve any difference
      (zero-width intervals). Arm C's ~4,356 test recordings per fold is the
      answer to it; the minimum detectable difference is still not computed

## When writing code for this repo

- Scripts take zero arguments, print a clear success line, and write to `artifacts/`.
- Print what a member should expect to see, so they can tell success from silent failure.
- Fail loudly on missing inputs. Never silently substitute defaults.
- Fix `random_state=42` everywhere.
- Comment the non-obvious. Assume the reader is a second-year undergraduate.
