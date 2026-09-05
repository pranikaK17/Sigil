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

Only two stages are quantum. Everything else is ordinary Python.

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

**Day 4 (2026-09-05) — nothing started.** Two days have passed with no new
pipeline stage. `artifacts/` holds exactly the Day 2–3 outputs.

Audited against the working tree on 2026-09-05: **11 of 38 planned tasks done,
4 partial.** The pipeline is five stages deep out of roughly ten. The frontend
skeleton landed on `main` (eight screens, all mock data). The backend still has
no application code. Two finished teammate arms sit unmerged on branches —
see the branch inventory in `PROGRESS.md`.

**The critical issue is now a result, not a schedule.** Arm A is saturated:
logistic regression, linear SVM, RBF SVM and the PCA arm all score **exactly
AUROC 1.000** on every fold (`dummy` = 0.487, so this is not leakage). The
sealed primary comparison is `quantum_svm_trained` minus `rbf_svm` with an
advantage claimed only if the 95% interval excludes zero — with the classical
arm at the ceiling, that difference cannot be positive. Read blocker 1 in
`PROGRESS.md` before planning any further Arm A work. Do not edit
`commitment/protocol.yaml`; the seal stands either way.

- [x] Fold manifest generated — 801 patients, 5 folds, 480/161/160, seed 42
- [~] Protocol sealed — hash committed and reproducible, re-verified intact
      2026-09-05; **not yet published anywhere public**, and `seal.json` still
      has an empty `url` field
- [x] Data cleaned — 20,054–20,084 features kept per fold, 0 imputed
- [x] Screened to 300 candidates — pairwise overlap 253–267 of 300
- [x] Arm A data card — complete. No `TBD` fields. Licence and the required
      citation both quoted verbatim and re-verified against the live UCI page
      on 2026-09-03
- [~] Arm B (Parkinson's) verified — complete but **unmerged**, on
      `origin/dataset-acquisition`; that branch also commits 5.3 MB of CSV
- [ ] Arm B grouped fold manifest — group key is `id`; blocks the whole arm.
      The grouped code path exists and is fixture-tested, but has never run on
      real data because the data is unmerged
- [x] Classical baselines — six models, all five folds; **all at AUROC 1.000
      except `dummy` at 0.487.** CIs still `null` pending `bootstrap_ci.py`
- [x] QUBO panel selection — 12 of 300 per fold; shared failure 0.031–0.039 vs
      0.089–0.144 for a naive top-12; stability 6–12 of 20 seeds. Anneal alone
      loses to greedy; a 1-swap refinement does most of the optimisation and
      all three objectives are reported side by side
- [x] Quantum kernel — 801 circuit evaluations per fold in ~5s (O(n) path
      verified); no concentration; 24 of 36 projection dims active
- [x] Quantum SVM scored — `quantum_svm_fixed` on the cached kernel, all five
      folds, **AUROC 1.000 like every classical arm.** Confirms the saturation
      is a property of the task, not of the classical models.
      `quantum_svm_trained` is NOT scored: it needs the trainable circuit, and
      the sealed `primary_comparison` names it, so cutting that stage is a
      declared protocol deviation
- [x] Grouped fold support — `make_folds.py` writes arm B's manifest with a
      subject-level split; arm A's manifest is guarded against drift
- [ ] Bandwidth swept
- [ ] Trainable circuit
- [ ] VQC arm
- [ ] Calibration and risk tiers
- [ ] Abstention with coverage validation
- [ ] SHAP
- [ ] Significance testing
- [ ] Robustness suite
- [ ] Backend routes — `backend/` has no application code at all (re-checked
      2026-09-05: `requirements.txt` and an empty router directory)
- [x] Frontend screens — eight screens built on `main`, with `Card`/`Stat`/`Nav`
      components and Tailwind wired
- [ ] Frontend wired to real data — `lib/api.ts` has `USE_MOCK = true`; every
      number on every screen is invented until a backend route serves the
      artifacts that already exist
- [ ] Live Train mode
- [ ] Hardware validation run
- [~] Criteria traceability — 6 of 22 rows in `docs/criteria.md` complete,
      2 partial, 14 empty
- [ ] Statistical power stated — neither arm can resolve the AUROC difference
      the sealed decision rule turns on; compute the minimum detectable
      difference before results land

## When writing code for this repo

- Scripts take zero arguments, print a clear success line, and write to `artifacts/`.
- Print what a member should expect to see, so they can tell success from silent failure.
- Fail loudly on missing inputs. Never silently substitute defaults.
- Fix `random_state=42` everywhere.
- Comment the non-obvious. Assume the reader is a second-year undergraduate.
