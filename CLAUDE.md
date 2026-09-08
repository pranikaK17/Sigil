# CLAUDE.md

Context for Claude Code working in this repository. Read this first, then the file in `docs/` relevant to your task.

## What this project is

**Sigil** — a hybrid quantum-classical machine learning platform for early disease detection. Built for Smart India Hackathon 2026, problem **SIH26139**, MedTech/BioTech/HealthTech theme.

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
| `artifacts/inference/` | The one committed exception: the fitted-model bundle for arm C (~8.4 MB). Read only by `ml/src`, never by the backend. |
| `commitment_addendum/` | The arms B/C protocol **record**, sealed separately. Post-hoc, and says so. |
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
| `docs/PITCH.md` | **Before making any claim.** The five-link chain and the claims registry — every number lives here, other docs reference it |
| `docs/PROBLEM_STATEMENT.md` | You need the official requirements verbatim |
| `docs/ARCHITECTURE.md` | You're touching more than one layer |
| `docs/DATA.md` | You're working with the dataset |
| `docs/PIPELINE.md` | You're writing or modifying an ML stage |
| `docs/CONTRACTS.md` | You're writing anything that reads or writes an artifact |
| `docs/EVALUATION.md` | You're computing or reporting a metric |
| `docs/FRONTEND.md` | You're building a screen or a backend route — fourteen routes in three modes, the warm worker, the offline rule |
| `docs/CONVENTIONS.md` | Before writing any code |
| `docs/BUILD_PLAN.md` | You need to know what happens on which day |
| `docs/ASSIGNMENTS.md` | You are allocating the five members across Days 3–7 |
| `docs/TASK_BRIEFS.md` | You are handing a member a task they will run with an AI assistant |
| `PROGRESS.md` | You need to know what is actually finished, day by day |
| `docs/EARLY_DETECTION.md` | Someone asks whether we detect anything early — one positive result and one null, and they ship together |
| `docs/LIMITATIONS.md` | You're writing anything user-facing or making a claim |
| `docs/GLOSSARY.md` | A term is unfamiliar — and **the plain tier** when you have to say it out loud. `frontend/components/Plain.tsx` renders those sentences; a test fails if the two drift |
| `docs/brief_hardware_run.md` | You are presenting the **quantum hardware run** — the numbers, the script, the questions, and the six sentences that must never be said |
| `docs/DEMO_SCRIPT.md` | You are presenting. Six speakers, 8 minutes, per-screen wording, and the losses volunteered before they are asked for |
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

- **Live inference** — `export_inference.py` + `infer_ptbxl.py` score one raw
  ECG through the same circuit object, reusing `ptbxl_features` and
  `trainable_kernel` unchanged. There is exactly one feature extractor and one
  circuit in this repo; never write a second.
- **Marker selection** — a QUBO (choose 12 from 300, rewarding strength and penalising shared errors), solved with `neal` simulated annealing. The same formulation runs on real annealing hardware unmodified.
- **Patient similarity** — 12 markers encoded as rotations on 12 qubits via **Qiskit**, producing a projected quantum kernel. **One circuit evaluation per patient, never per pair.** The pairwise variant needs 480× more circuit evaluations on arm A and 4,000× more on arm C, and is a known trap.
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

**Day 7 (2026-09-07) — arm D built, then parked as future work.** A fourth arm
(TCGA breast cancer, 613 patients / 20,530 genes) was built end to end and
scored, and deliberately **not shipped**. Its label as built is the PAM50
Luminal A/B call, which is produced by an expression classifier — so the
"ground truth" is an algorithm reading the same numbers the model reads. Not
train/test leakage (folds patient-grouped, permutation control passes
0.8216 → 0.4958), but it does not survive *"your label comes from your
features"*. `ml/src/audit_brca_labels.py` measured five candidate labels
against the arm A audit's own criteria; only ductal-vs-lobular clears all four.
See `docs/brca_label_audit.md`.

**Arm C's circuit has run on a real QPU, and the claim is narrow (2026-09-08).**
`ml/src/hardware_run_ptbxl.py` submitted the same `QuantumCircuit` object the
simulator uses to `ibm_fez`, job `dafoa4d1ierc738nkpfg`. Hardware and simulator
agreed to a mean absolute difference of **0.0153** against shot noise of
**0.0156** — 93.8% of 288 expectation values inside 3x shot noise. That
validates *the circuit*: the object we simulate is the object that runs, and it
survives transpilation onto a real coupling map.

**It does not validate any result.** The run had 8 unlabelled training
recordings and produced no score. Every AUROC, interval and sealed comparison on
every arm is still an exact statevector simulation. The permitted sentence is
"the circuit was validated on hardware"; "the results were produced on hardware"
is forbidden, and `test_claims_consistency.py`'s `hardware_produced_the_results`
rule now scans the repo for it — the rule used to forbid claiming any hardware
run at all, and was rewritten rather than deleted when the run landed. Eight new
registry rows bind the job ID, backend and agreement figures to the artifact.

Because `qiskit-ibm-runtime` needs Qiskit 2.x and the pipeline is pinned to
1.2.4, the SDK lives in a **separate `venv-hw/`** built by
`scripts/setup_hardware.sh`; `venv/` is untouched, and the projections were
verified identical under both interpreters at **exactly 0.0**. Suite
**240 → 256**.

**83 arm C patients have been scored from features measured on a QPU
(2026-09-08).** `ml/src/hardware_score_ptbxl.py` reuses the simulated training
kernel and the fitted SVM unchanged, and replaces only the *test* projections
with values measured on **`ibm_marrakesh`** (4 jobs, 742 s, 5.011 s/patient
calibrated from the earlier validation job). Hardware AUROC **0.8253
[0.7334, 0.9061]** against **0.8286 [0.7369, 0.9124]** for the identical
patients in simulation; mean per-patient probability difference **0.0175**.

Quote the probability difference, not the AUROC: it is paired, so it is not
limited by n. **Four qualifiers travel with this number always** — simulated
training kernel, one fold, 83 of 4,356 test rows, and a ±0.09 interval that
covers arm C's entire classical board. It is `quantum_svm_hardware_test`, it
lives in `hardware_score_ptbxl.json`, and it is in **no** metrics file.
`test_hardware_score_is_separate.py` guards the containment and the sealed
comparison's registered model names. Suite **260 → 277**.

**Nothing about arm D may be claimed.** It has no `commitment_addendum/` entry,
no data card and no PITCH.md registry row, so no claims test is checking its
numbers. It is therefore **de-listed from the served arms** — every screen has
a global arm switcher, and a reachable arm with no registry row is the same
shape as the arm B sealed-rule gap and the tier inversion. `/api/arms` serves
A, B, C; `backend/app/artifacts.py` keeps the entry as a commented
`ARM_D_PARKED` block with its four re-enable conditions. `significance.py`'s
new `ARM_CAVEATS` prints the circularity directly above arm D's numbers in
`docs/verdict.md`. Suite **174 → 170** — the four that went are
`test_tier_orientation.py`'s arm D parameterisations; both seals verify.

**The teammate notebook is current, and it had four committed defects.**
`notebooks/sigil.ipynb` ships with its outputs stored, so it is a
stale-artifact surface like any other — and it was the only claims surface the
scan did not cover. `test_claims_consistency.py` now scans `.ipynb` too, which
immediately surfaced eight live retired claims. The worst defect: **Section 9,
the sealed verdict, printed `NOT COMPUTABLE: unknown` for every arm**, because
the cell read `pc["delta"]` when the artifact key is `delta_auroc` — a key
mismatch silently rendered as a missing artifact, in the cell the whole
credibility argument rests on. Two more of the same shape (the fold table
printing 0/0/0; the sealed rule reported on two arms when it fires on three).
`ml/tests/test_notebook_outputs.py` pins the stored outputs to `artifacts/`;
6 of its 8 tests fail against the previously-committed notebook. Suite
**170 → 178**.

**Day 6 complete (2026-09-06).** Three defects that were shipping were found
and fixed, and the platform gained the thing it never had: a path that scores a
single new patient.

**The risk tier was inverted on arm C, on screen.** Arm C's positive class is
`NORM` — the *healthy* class — so the sealed `high` tier is the
high-confidence-healthy band, measured at 74% healthy patients, and
`predict/page.tsx` rendered it as "Risk tier: High". Correct on arm A, which is
why it survived. Orientation is now declared once in
`backend/app/artifacts.py`, served on three routes, and every surface reports
`sealed_tier` (on P(positive), reconcilable with `calibration.json`) and
`clinical_tier` separately. Pinned by `ml/tests/test_tier_orientation.py`.

**Two artifacts were stale, not buggy.** `quantum_svm_trained` was missing from
`calibration.json` on arm C, and arm B was absent from `robustness.json`. Both
stages had always listed all three arms; they simply had not been re-run. Arm B
now has its first permutation control: real 0.7671 → permuted **0.4260**, PASS.

**The false hardware claim is gone.** `docs/LIMITATIONS.md` listed "We
validated on real quantum hardware" under *claims we may make* while
`hardware.json` recorded `completed: false`. So did the energy claim. Both are
now in *claims we may not make*, with the true statement in their place.

**Arms B and C are sealed separately, and honestly.**
`commitment_addendum/protocol_addendum_arms.yaml` records their protocol and is
hashed independently (`4341cf0a...`). It is dated 2026-09-06 and states in its
own header that it is a post-hoc **record**, not a pre-registration — merging it
into `commitment/` would have broken arm A's seal and laundered a record into
the credibility of a genuine pre-commitment. Arm A's hash is unchanged and
re-verified. `significance.py` now writes this into `docs/verdict.md` on every
run.

**Live inference exists and is provably the measured pipeline.**
`ml/src/export_inference.py` writes the first fitted models this project has
ever persisted, refusing to write unless the cleaning recompute and every model
refit reproduce the stored artifacts at **exactly 0.0** (20 guards, all 0.0).
`ml/src/infer_ptbxl.py` takes one raw `.hea`/`.dat` pair and returns
P(abnormal), a clinical tier, answer-or-abstain, a triage action and per-marker
occlusion deltas — one statevector simulation per recording, ~2–3 s end to end
over HTTP. `ml/tests/test_live_inference.py` replays 25 held-out recordings from
their raw bytes: worst probability difference **6.35e-08**.

The backend reaches it through a **subprocess**, not an import — rule 3 forbids
importing `ml/src`, and `train.py:164` already ruled out re-implementing the
kernel. New screen `/clinic`; it is additive and renders "Not computed yet"
until the bundle exists, so the other ten screens are untouched.

**Arm A is audited, and the "manufactured data" suspicion is wrong.**
`ml/src/audit_arm_a.py` measures: genuine RNA-Seq (8–12 significant decimals,
267 genes never expressed), **0 duplicate rows**, **max patient correlation
0.811 with zero pairs above 0.95**, and only **3 of 20,531 genes** reaching
AUROC 0.99 alone (best 0.995, none at 0.999). The 1.000 is real multivariate
signal. The limitation is the *task*: `BRCA_vs_rest` is tissue-of-origin
classification across four organs, which is a solved problem. Arm A is now
reported as a **declared saturation control**. See `docs/arm_a_audit.md`.

**Efficiency, corrected.** The projected kernel's saving over the pairwise
variant is **480x** on arm A (801 vs 384,480 evaluations) and **4,000x** on arm
C (12,722 vs 50,888,000) — not the "~400x" this file previously carried. State
it as circuit evaluations and runtime; `energy_kwh` is still `null` everywhere.

**The presentation rebuild is complete (2026-09-06).** The platform now reads
as one argument rather than eleven reports. Five links, one chain about
screening: cheap test → markers that don't fail together (the flagship, and the
only link that is specifically an early-detection argument) → affordable kernel
→ knows when to abstain → trustworthy. `docs/PITCH.md` is the **single source
of truth for every claim**; other docs reference its registry rather than
restating numbers, and `ml/tests/test_claims_consistency.py` binds the registry
to `artifacts/` in both directions and scans the repo for retired claims.

New surfaces: `/screening` (the demo — worklist, patient card with a real ECG,
and **the Reveal**: platform 12, age alone 8, random 4, of 20 reviewed) and
`/early` (both early-detection analyses at equal weight, including the
lead-time **null**). The nav is three modes — Screening, Build, Evidence — and
every screen carries its link number.

Live inference is now served by a **warm worker**: one long-lived
`ml/src/infer_ptbxl.py --worker` process, ~1,785 ms cold → ~195 ms warm, with
the cold path kept as a labelled fallback. Still a subprocess; rule 3 holds.
`bash scripts/demo.sh` starts both services, pre-warms, and refuses to run on a
busy port. Suite **164 passing**; both seals verify.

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
- [x] Hardware validation run — **arm C ran on a real QPU 2026-09-08.**
      `ibm_fez` (156-qubit Heron r2), job `dafoa4d1ierc738nkpfg`, 8 recordings,
      36 observables, 4096 shots, no error mitigation, depth 12 -> 15 after
      transpilation. Mean |hardware - simulator| **0.0153** against shot noise
      **0.0156**; 93.8% of the 288 values inside 3x shot noise, worst 0.1387.
      `artifacts/results/hardware_ptbxl.json`. **It validated the circuit, not
      the results** — 8 unlabelled recordings, no score, not merged into any
      metrics file. **Arm C only** — `/api/hardware` is keyed per arm in
      `artifacts.py`, arm C writes `hardware_ptbxl.json` and never
      `hardware.json`, and `test_hardware_is_arm_c_only.py` pins it. Arms A
      and B have no hardware run; `hardware_run.py` still targets the retired
      `ibm_quantum` channel
- [ ] Energy accounting — `energy_kwh` is `null` on every model on every arm.
      State the efficiency claim as runtime and **circuit evaluations**, never
      as energy. `docs/FEASIBILITY.md` carries the defensible version: 480x
      fewer evaluations on arm A, 4,000x on arm C
- [x] Live single-patient inference — `artifacts/inference/` holds the first
      fitted models this project has persisted. Both export guards return
      exactly 0.0; 25 raw waveforms replay to within 6.35e-08 of the stored
      pipeline. Screen `/clinic`, routes `/api/live/*`, backend reaches it by
      subprocess so rule 3 holds
- [x] Class orientation — declared once in `backend/app/artifacts.py` and
      served on `/api/results`, `/api/predictions`, `/api/calibration`. Fixes a
      shipping bug where arm C's healthiest patients were labelled "High risk"
- [x] Arms B/C protocol record — `commitment_addendum/`, hashed separately
      (`4341cf0a...`), dated honestly as post-hoc. Arm A's seal unchanged
- [x] Grouped-arm leakage assertion — `test_no_leakage.py` now parameterised
      over all three manifests with a subject-overlap check. Arm A skips and
      that skip is recorded as a limitation: its ids are anonymised, so patient
      disjointness there is unverifiable
- [x] Arm A audit — `docs/arm_a_audit.md`. Not synthetic, no duplicates
      (max patient r 0.811), not separable by one gene (3 of 20,531 at 0.99).
      Reported as a declared saturation control
- [x] Criteria traceability — re-audited 2026-09-06 after the arm C scoring
      pass: 21 of 22 rows in `docs/criteria.md` complete, 1 partial
      (O6, pending energy), 0 empty
- [x] References — `docs/REFERENCES.md`, with every entry marked unverified
      until someone opens the DOI. The unverified npj claim in
      `EVALUATION.md:59` is flagged as not-for-use. PTB-XL and Parkinson's
      attributions added to their data cards; CC BY 4.0 requires them
- [~] Statistical power — arm A is proven unable to resolve any difference
      (zero-width intervals). Arm C's ~4,356 test recordings per fold is the
      answer to it; the minimum detectable difference is still not computed

## When writing code for this repo

- Scripts take zero arguments, print a clear success line, and write to `artifacts/`.
- Print what a member should expect to see, so they can tell success from silent failure.
- Fail loudly on missing inputs. Never silently substitute defaults.
- Fix `random_state=42` everywhere.
- Comment the non-obvious. Assume the reader is a second-year undergraduate.
