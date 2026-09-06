# Work log

Running record of who did what, on which day, and what it produced. One row
per task in the daily plan. Update this the same day the work lands — the
evening standup is the natural moment.

**How to add an entry.** Append to the day's table, then write a short section
underneath if there is anything worth knowing beyond "it ran". Record the
numbers you actually saw, not the numbers you expected. If something did not
work, log that too; a failed attempt that is written down saves the next
person from repeating it.

Slot names (`LEAD`, `M1`…`M5`) come from [docs/BUILD_PLAN.md](docs/BUILD_PLAN.md).
Per-day tick boxes for the whole seven days live in
[PROGRESS.md](PROGRESS.md) — update it alongside this file.
Tiers: **T1** no coding · **T2** run and tune · **T3** write code.

---

## Day 1 — Foundation · 2026-09-02

Goal: the repository exists, the data is in it, the folds are frozen, and the
envelope is sealed. Nothing scientific happens today.

| Slot | Tier | Person | Task | Status | Output |
|---|---|---|---|---|---|
| LEAD | T3 | Pranika | Repo, environment, scaffolds | Done | `ml/src/*.py`, `scripts/`, `SETUP.md`, `ml/tests/` |
| M1 | T1 | Pranika | Run the fold generator, publish the fold file | Done | `artifacts/folds/fold_manifest.json` |
| M2 | T1 | Pranika | Seal the envelope | Done | `artifacts/results/seal.json`, hash published below |
| M3 | T1 | Pranika | Get the data · write the data card | Done (2026-09-03) | `docs/data_card.md` |
| M4 | T1 | *unassigned* | Get everyone installed | Lead only — 5 members unrecorded | sign-off table below |
| M5 | T1 | Pranika | Email the SPOC · start the criteria table | Table done, SPOC email outstanding | `docs/criteria.md` |
| Arm B | T2 | Aadya | Parkinson's dataset acquisition & verification | Done | `docs/data_card_parkinsons.md`, `artifacts/clean/parkinsons/acquisition_check.json` |

M3–M5 are member tasks that need people, not code. The download half of M3 was
automated by the lead (`ml/src/fetch_data.py`) because M1 could not start
without data.

**Closed out on Day 2 (2026-09-03)**, a day late, by the lead rather than the
unassigned members:

- **M3 · Arm A data card** — complete. The five `TBD` fields are filled from
  `artifacts/clean/ingest_summary.json`, not typed by hand. The licence is
  quoted verbatim from the UCI dataset page and matches the wording already
  used in Arm B's card word for word. DOI `10.24432/C5R88H`, donated by
  Samuele Fiorini, 2016-06-08. The "little headroom" limitation was replaced
  with the measured fact: exactly AUROC 1.000 on four of six models.
- **M5 · Criteria table** — audited row by row against files on disk. **5 of
  22 complete, 2 partial.** One row named a file that has never existed
  (`artifacts/results/data_quality.json`); it now points at
  `clean_summary.json`, which is the file that actually carries the evidence.
  A wrong path in this table would have surfaced as a broken link in front of
  a judge.
- **M2 · Seal** — hash verified intact and reproducible. **Still not
  published.** See below.

### Environment sign-off — M4

`scripts/check_env.py` prints a pass but writes no file, so "everyone is
installed" has never had any evidence behind it. Each member fills their own
row after running it. Do not fill in a row for someone else.

| Member | Ran `check_env.py` | Date | Result |
|---|---|---|---|
| Pranika (lead) | yes | 2026-09-03 | OK — all imports, all Day 1 files present |
| Aadya | | | |
| Mili | | | |
| Ananya | | | |
| *member 4* | | | |
| *member 5* | | | |

Aadya and Mili have both run pipeline scripts successfully on their own
machines (Arm B and Arm C acquisition), so their environments are working in
practice — but neither has recorded a row, and an untested claim is what this
table exists to prevent.

---

### Arm B · T2 · Aadya — Parkinson's dataset acquisition and verification

**Done when:** dataset verified (756 rows, 252 subjects, 3 rows each, 753 predictors, 0 missing), data card completed without TBD fields, and handover sent with group key `id`.

- **Verified metrics:**
  - 756 recordings / rows
  - 252 unique subjects (3 recordings per subject: `rows per subject: [3]`)
  - 753 numeric predictors (1 gender demographic + 752 voice measurements)
  - Class distribution (rows): 564 Parkinson's (class 1), 192 healthy (class 0)
  - Subject distribution: 188 Parkinson's subjects, 64 healthy subjects
  - Missing values: 0
  - Group key: `id` (splits must be made on subject `id`, never by row, to prevent data leakage)
- **Artifacts produced:**
  - `docs/data_card_parkinsons.md` (completed with verbatim CC BY 4.0 licence from UCI dataset 470, no TBDs)
  - `artifacts/clean/parkinsons/acquisition_check.json` (verified schema artifact)
  - `ml/src/fetch_parkinsons.py` (zero-argument acquisition & extraction script)
  - `ml/src/verify_parkinsons.py` (zero-argument dataset verification script)
  - `ml/src/process_parkinsons.py` (processing pipeline saving to `artifacts/clean/parkinsons/`)
  - `ml/tests/test_process_parkinsons.py` (hermetic fixture unit tests)

#### Arm B Acquisition Provenance & Commands
Any contributor on a fresh clone can reproduce Arm B acquisition and processing with zero arguments:
```bash
python ml/src/fetch_parkinsons.py
python ml/src/verify_parkinsons.py
python ml/src/process_parkinsons.py
python -m unittest ml/tests/test_process_parkinsons.py
```
* **Source:** UCI Machine Learning Repository, dataset 470 (Parkinson's Disease Classification).
* **Local raw path:** `data/raw/parkinsons/pd_speech_features.csv` (gitignored).
* **Verification artifact:** `artifacts/clean/parkinsons/acquisition_check.json`.
* **Reproducibility:** Fully reproducible via committed scripts without storing dataset arrays in Git.

#### Arm B Handover Record
Arm B handover sent to the lead: “252 subjects × 3 rows, group key is `id`.” The ML fold generator must split by subject `id`, never by row.

- **Raw dataset:** Stored at `data/raw/parkinsons/pd_speech_features.csv` and completely ignored by Git.
- **Processed outputs:** Generated locally under `artifacts/clean/parkinsons/` without committing full dataset arrays.
- **`id` column:** Strictly excluded from predictor matrix `X.csv` and preserved separately in `groups.csv` for grouped splitting.
- **Leakage prevention:** Future model training and cross-validation evaluation must split by subject `id`, never by row.

---

### LEAD · T3 · Pranika — Repo, environment, scaffolds

**Done when:** members can clone and run `python ml/src/make_folds.py` without
editing anything. Verified — every script below was executed end to end on a
clean virtual environment before being handed over.

**Scripts written** (all zero-argument, all printing an `OK:` success line, all
writing only into `artifacts/`):

| File | Stage | Whose task | Runtime |
|---|---|---|---|
| `ml/src/common.py` | shared paths, loading, fold lookup | — | — |
| `ml/src/fetch_data.py` | download the dataset | D1/M3 | ~1 min |
| `ml/src/ingest.py` | 1 — validate and describe the raw files | D1/M3 | 12 s |
| `ml/src/make_folds.py` | 2 — the one split file | D1/M1 | 12 s |
| `ml/src/clean.py` | 3 — impute, clip, drop, standardise | D2/M1 | 42 s |
| `ml/src/screen.py` | 4 — 20,531 → 300 per fold | D2/M2 | 8 s |
| `ml/src/seal.py` | seal and verify the protocol | D1/M2 | instant |
| `scripts/setup.sh`, `scripts/check_env.py` | environment | D1/M4 | ~5 min |
| `ml/tests/test_no_leakage.py`, `test_seal.py` | the safety net | — | 5 s |

**Test suite:** 10 passed. Tests skip cleanly when the artifact they check does
not exist yet, so the suite is runnable from Day 1 and gets stricter as work
lands. `test_only_make_folds_creates_splits` reads every file in `ml/src/` and
fails if any of them mentions `train_test_split`, `StratifiedKFold`, `KFold(`
or `ShuffleSplit`. Only `make_folds.py` is exempt.

**Environment.** Python 3.12.13 in `venv/`. Four transitive dependencies had
drifted and broke a fresh install; all four are now pinned in
`ml/requirements.txt` with a comment saying why:

| Pin | Symptom without it |
|---|---|
| `autoray==0.6.12` | `AttributeError: module 'autoray.autoray' has no attribute 'NumpyMimic'` — PennyLane will not import at all |
| `autograd==1.6.2` | incompatible with PennyLane 0.37 |
| `pennylane-lightning==0.37.0` | pip pulled 0.40 against PennyLane 0.37 |
| `setuptools==70.0.0` | `ModuleNotFoundError: No module named 'pkg_resources'` — CodeCarbon will not import |

Python 3.13+ has no wheels for our pinned versions. **Members must install 3.11
or 3.12.** `scripts/setup.sh` checks this and refuses to continue otherwise.

**Bug caught during verification.** The first version of `screen.py` reported
the overlap between folds' candidate sets as 4–122 of 300, which looked like
alarming instability. It was a reporting bug: `idx` is a position in *that
fold's* cleaned matrix, and cleaning drops a different set of constant columns
in each fold, so the indices were not comparable across folds. Comparing by
feature name instead gives 253–267 of 300 — a large stable core with a moving
fringe, which is exactly right. `screened.npz` now also stores `orig_idx`
(the column number in the original 20,531) for anything that needs to compare
across folds.

---

### M1 · T1 · Pranika — Run the fold generator, publish the fold file

**Done when:** the file is in the repository and everyone has been told.
Everything tomorrow depends on this.

Command: `venv/bin/python ml/src/make_folds.py`

```
dataset uci_401: 801 patients, 20531 features
task BRCA_vs_rest: 300 positive (BRCA), 501 negative
fold 0: 480 train (180 pos), 160 calib (60 pos), 161 test (60 pos)
fold 1: 480 train (180 pos), 161 calib (60 pos), 160 test (60 pos)
fold 2: 480 train (180 pos), 161 calib (60 pos), 160 test (60 pos)
fold 3: 480 train (180 pos), 161 calib (60 pos), 160 test (60 pos)
fold 4: 480 train (180 pos), 161 calib (60 pos), 160 test (60 pos)

Wrote 5 folds -> artifacts/folds/fold_manifest.json
```

Stratified 5-fold, seed 42, then a further stratified 75/25 split inside each
training portion to carve out the calibration set. Class balance holds at
37.5% positive in every split of every fold, which is the whole-dataset rate
(300/801) — that is the check that stratification worked.

The script self-checks before writing: within each fold no patient may appear
in two splits, and the three lists together must cover all 801 patients exactly
once. The test suite re-checks the same properties from the file, plus that
across the five folds every patient is tested exactly once.

**This file is now frozen.** Nobody re-runs `make_folds.py`. Re-running it
would silently invalidate every artifact computed against the current split.

---

### M2 · T1 · Pranika — Seal the envelope

**Done when:** a 64-character hash is published and screenshotted. Must happen
before any experiment.

Filled in `commitment/protocol.yaml` (`sealed_on: 2026-09-02`), copied the fold
manifest in beside it so the split is sealed too, then:

```
venv/bin/python ml/src/seal.py
```

```
Sealed files:
  commitment/fold_manifest.json
  commitment/protocol.yaml

SHA-256: 8735533aa890057016c617d32da280c444cf6952b50562978570892740e1c2b4
sealed_on: 2026-09-02
```

**The hash**

```
8735533aa890057016c617d32da280c444cf6952b50562978570892740e1c2b4
```

Recorded in `artifacts/results/seal.json`. The hash is the SHA-256 of a
deterministic tar of `commitment/` — file order, timestamps, ownership and
permissions are all forced to constants, so the digest depends on the file
*contents* alone and any machine reproduces it.

Re-verified on 2026-09-03, after five pipeline stages had run:

```
venv/bin/python ml/src/seal.py --verify
seal intact: 8735533aa890057016c617d32da280c444cf6952b50562978570892740e1c2b4
sealed on 2026-09-02
```

**NOT PUBLISHED — this task is not finished.**

The heading here previously read "Published hash". It was not published then
and it is not published now: `url` in `seal.json` is still `""`. The hash is
sitting in a private repository, which proves nothing to anyone outside the
team — a private file can be edited and re-hashed at any time, so on its own
it is not evidence of anything.

Publishing needs a public, timestamped post from a real account, which only a
team member can do. The text is ready — post it verbatim, screenshot it, then
put the post URL into `seal.json`:

> Egreen Quanta (SIH26139) — evaluation protocol sealed 2026-09-02, before any
> experiment was run.
> SHA-256: `8735533aa890057016c617d32da280c444cf6952b50562978570892740e1c2b4`
> This is the digest of our committed evaluation protocol and fold manifest.
> Results follow. Anyone can re-verify the digest against the repository when
> it opens.

Three things to get right:

1. **Post it somewhere with a timestamp you do not control** — a public repo
   commit is not enough, since the seal's whole point is that we could not
   have written it after seeing results.
2. **Screenshot it**, including the visible date. The screenshot is what goes
   on the slide; the printed copy is a Day 6 task.
3. **Do not re-run `seal.py`** after posting. The published digest must keep
   matching `commitment/`, which is why nothing in that directory may change.

Every day this slips makes it harder to claim honestly that the seal predates
the results. As of today five pipeline stages have already run.

Sealing the fold manifest as well as the protocol matters: it means we cannot
quietly re-split the patients later and claim the same commitment. Anyone can
re-check the whole thing with `venv/bin/python ml/src/seal.py --verify`, which
is also enforced by `ml/tests/test_seal.py`.

**Still open (needs a person, not a script):**
- post the hash publicly with today's date — a public repository, a timestamped
  post, or an email to the SPOC
- screenshot the published post
- paste the link into the `url` field of `artifacts/results/seal.json`
- print the hash on paper for Day 6

**From now on `commitment/` is read-only.** Editing one character changes the
hash and the seal stops meaning anything.

---

### Day 1 close — state of the board

| Blocker | State |
|---|---|
| Fold file exists and is committed | Yes |
| Seal published | Hash computed and committed; public post outstanding |
| Day 2 scaffolds runnable | Yes — `clean.py` and `screen.py` both verified end to end |

Day 2 can start on time. `clean.py` and `screen.py` have already been run once
by the lead, so M1 and M2 tomorrow are confirming a known-good result rather
than debugging: expect `20,054–20,084 features kept` per fold and `300
candidates` per fold.

---

## Day 2 — Clean data and safety net · 2026-09-03

| Slot | Tier | Person | Task | Status | Output |
|---|---|---|---|---|---|
| LEAD | T3 | Pranika | Integrate; write baseline, QUBO and quantum-kernel scripts | Done | `ml/src/{qubo_select,quantum_kernel,baselines}.py` |
| M1 | T2 | | Run the cleaner | Done | `artifacts/clean/fold_*/data.npz` |
| M2 | T2 | | Screen 20,531 → 300 | Done | `artifacts/clean/fold_*/screened.npz` |
| M3 | T2 | | Run the five classical models | Done | `artifacts/results/metrics.json` |
| M4 | T2 | | Build the app skeleton, mock data only | Not started | eight clickable screens |
| M5 | T1 | | Get PennyLane running | Not started | 4-qubit circuit output |
| Arm B | T2 | Aadya | Parkinson's acquisition, verification and processing | Done, unmerged | `docs/data_card_parkinsons.md`, `artifacts/clean/parkinsons/acquisition_check.json` |

---

### M1 · T2 — Run the cleaner

Outputs present for all five folds. Numbers matched what the lead predicted at
the Day 1 close (`20,054–20,084 features kept`):

| Fold | Train / calib / test | Features kept | Imputed | Clipped | Constant dropped |
|---|---|---|---|---|---|
| 0 | 480 / 160 / 161 | 20,084 | 0 | 172,286 | 448 |
| 1 | 480 / 161 / 160 | 20,054 | 0 | 172,062 | 478 |

Imputed is 0 across every fold because `ingest_summary.json` already recorded
0 missing cells — worth knowing so nobody reads the zero as a broken imputer.
All statistics fitted on training rows only.

---

### M2 · T2 — Screen 20,531 → 300

300 candidates per fold, ANOVA-F on training rows, seed 42. `gene_7964` is the
top-ranked feature in all five folds. Pairwise overlap between folds is
**253–267 of 300** — the stable core the lead described after fixing the
index-comparison bug on Day 1, not the alarming 4–122 the first version
reported.

---

### Arm B · T2 · Aadya — Parkinson's acquisition and processing

On branch `origin/dataset-acquisition`, **not yet merged into `main`.**

Verified: 756 rows · 252 subjects · 3 recordings each · 753 predictors ·
0 missing · 564 PD rows / 192 healthy · 188 PD subjects / 64 healthy.
Group key is `id`. `docs/data_card_parkinsons.md` is complete, with the CC BY
4.0 licence quoted verbatim from the UCI page.

**Handover to the lead:** splits for this arm must be made on subject `id`,
never by row. A row-level split puts the same person's voice in both training
and test data. `make_folds.py` has no grouped-split support yet.

**Re-audited 2026-09-03. Two of the three objections are resolved** — Aadya
fixed them in `f942cd0` ("fix Arm B dataset packaging and reproducibility")
before anyone asked:

| Original objection | State now |
|---|---|
| 5.3 MB `X.csv` committed | **Fixed at the tip.** The three CSVs are deleted and `.gitignore` now covers `data/processed/` plus the generated `artifacts/clean/parkinsons/*.csv`, `*.npy` and `groups.json` |
| `fetch_parkinsons.py` / `verify_parkinsons.py` never committed | **Fixed.** Both are on the branch, so `acquisition_check.json` is reproducible from committed code |
| `data/processed/` is an undocumented second artifact root | Still true, and still worth a look, but it is now gitignored rather than tracked |

**One reason to hold remains, and it is a mechanical one.** The 5.3 MB blob is
deleted at the tip but still reachable in the branch's history at `50bf173`:

```
5309487  data/processed/parkinsons/X.csv     (commit 50bf173, deleted in f942cd0)
```

A plain `git merge` brings that history — and the blob — into `main`
permanently. Deleting a file in a later commit does not remove it from the
repository.

**Merge this branch with `git merge --squash`**, or rebase the three commits
into one, so only the fixed end state lands. Do not fast-forward or plain
merge it. The same check should run on any future branch that touched data:

```
git ls-tree -r -l <branch> | sort -k4 -n -r | head
```

The branch is otherwise ready. It is 3 commits ahead and 1 behind `main`;
being behind is only because it predates `PROGRESS.md`, and a merge restores
that file rather than deleting it.

---

### LEAD · T3 — Panel selection, quantum kernel, classical baselines

All three scripts written and run end to end. Day 3's RED blocker is unblocked
a day early; the kernel stage (Day 3 AMBER) is also already producing output.

**`qubo_select.py` — 300 → 12, and a solver problem worth knowing about.**

The first version produced a panel that was effectively random: median marker
selection frequency **1 of 20 seeds**, with 145 of 300 markers appearing in
some panel. `neal` alone reached objective **+10.5** where a five-line greedy
classical pass reached **+3.5** — the annealer was losing to greedy by a wide
margin, which is the signal that it was not converging rather than that the
problem was hard.

Cause: coefficient scaling. `gamma` was set to `2 * (max(s) + max(O) * 12)`
≈ 25.8, which puts the cardinality penalty on the QUBO diagonal at about −593
while the terms we actually care about sit near 1 (strength) and 0.1
(overlap). A simulated annealer picks its temperature schedule from the size
of the coefficients it is handed, so it spent the entire schedule enforcing
"exactly 12" and treated the objective as rounding error. Raising `num_sweeps`
from 1,000 to 20,000 did not fix it (objective +0.59, still worse than greedy)
and cost 70s per solve.

Fix, two parts:

1. Rescale `s` by its maximum and `O` by its **95th percentile** before
   building the QUBO, so both sit near 1 and `gamma` drops to ~13. The 95th
   percentile rather than the maximum, so one near-duplicate pair of markers
   cannot set the scale for all 44,850 pairs.
2. Follow the anneal with a deterministic best-improvement **1-swap local
   search** (vectorised — one pass is a handful of vector operations, not
   ~3,500 re-scores).

Result per fold, objective (lower is better):

| Fold | Anneal alone | After refinement | Greedy reference | Stability (median of 20 seeds) |
|---|---|---|---|---|
| 0 | 10.45 | **0.90** | 3.50 | 12 / 20 |
| 1 | 12.01 | **2.29** | 2.87 | 6 / 20 |
| 2 | 14.28 | **1.64** | 4.60 | 7 / 20 |
| 3 | 11.15 | **−0.81** | 2.03 | 11 / 20 |
| 4 | 12.08 | **1.98** | 3.68 | 6 / 20 |

Refinement beats greedy on all five folds. Stability went from 1/20 to a 6–12
median, and the pool of ever-selected markers fell from 145 to 51.

**State this plainly on stage, because someone will ask.** The classical
refinement is doing most of the optimisation: the anneal contributes ~10.5 →
the refinement contributes the rest. Propose-then-polish is ordinary practice
in hybrid solvers, and the QUBO still runs on annealing hardware unmodified —
but reporting the polished number as the annealer's would not survive one
question. `panel_summary.json` records `raw_anneal`, `refined` and
`greedy_reference` side by side. Any slide quoting one must quote all three.

The objective is doing its job: mean shared-failure within the chosen panel is
**0.031–0.039** against **0.089–0.144** for a naive top-12 ranking, roughly a
3.5× reduction. Cross-fold panel agreement is 1–5 of 12, which is expected —
each fold selects from its own candidates using its own training rows.

**`quantum_kernel.py` — the O(n) path, confirmed by measurement.**

801 circuit evaluations per fold in **~5 seconds**, five folds in 27s total.
That is one evaluation per patient. If a future run reports hundreds of
thousands of evaluations, the pairwise trap has been reintroduced.

Kernel off-diagonal mean 0.396–0.402 with sd 0.24–0.26 — no sign of the
exponential concentration failure mode at 12 qubits and c = 0.2.

One design note for the lead: `PIPELINE.md` §6 specifies RY rotations plus a
CZ chain, then Pauli X/Y/Z readout for 36 dimensions. That circuit has purely
real amplitudes, so **every Y expectation is identically zero** — 12 of the 36
dimensions are flat by construction. The script detects this on training rows
and drops them, reporting `24/36 active dims`. This costs nothing today. If
all 36 are wanted live, an RZ layer would be needed, and `PIPELINE.md` should
be updated rather than the code quietly diverging from it.

**`baselines.py` — six models, and a result that changes the project.**

`dummy` lands at pooled AUROC **0.487** (per-fold 0.465–0.533), which is the
sanity check passing: no leakage signal.

Every other model is at the ceiling.

| Model | Pooled AUROC | ECE |
|---|---|---|
| dummy | 0.487 | 0.473 |
| logistic_regression | **1.000000** | 0.005 |
| linear_svm | **1.000000** | 0.007 |
| rbf_svm | **1.000000** | 0.007 |
| random_forest | 0.999953 | 0.017 |
| pca12_rbf_svm | **1.000000** | 0.004 |

Not 0.99-something. Exactly 1.000 on every fold for four of six models.

**This makes the sealed primary comparison unanswerable on Arm A.** The
protocol fixes the comparison as `quantum_svm_trained` against `rbf_svm` on
AUROC difference, and claims an advantage only if the 95% interval excludes
zero. With `rbf_svm` at 1.000, the difference cannot be positive — the best
possible outcome for the quantum arm is a tie at the ceiling. No amount of
bandwidth sweeping or circuit training changes that arithmetic.

This is the statistical-power blocker already flagged in `PROGRESS.md`,
now confirmed with real numbers rather than predicted. It is a finding, not a
bug, and the honest framing is available: a committed protocol that returns
"no significant difference" on a saturated task is the protocol working. But
the decision about which arm carries the headline comparison needs making now,
not on Day 5. See the note added to `PROGRESS.md`.

---

### Day 2 — state of the board

| Blocker | State |
|---|---|
| Cleaning run on all folds | Yes |
| Screening run on all folds | Yes |
| Baseline / QUBO / kernel scripts written | Yes — all three run end to end |
| Panels selected on all folds | Yes — `artifacts/panels/fold_*.json` |
| Kernels cached on all folds | Yes — `artifacts/grams/fold_*/pqk.npz` |
| Classical baselines run | Yes — but every model is at AUROC 1.000 |
| Arm A can resolve the sealed comparison | **No — saturated at the ceiling** |
| Seal published publicly | **No — still private, `url` field empty** |
| Backend application exists | No — `backend/` has only `requirements.txt` |
| Frontend skeleton exists | No — three `.gitkeep` directories |

The critical path has moved. It is no longer "the lead's scripts do not
exist" — it is "Arm A cannot answer the question the seal commits us to."

---

### Day 2 addendum — M1 and M2 worked by the lead · 2026-09-03

| Slot | Tier | Person | Task | Status | Output |
|---|---|---|---|---|---|
| M1 | T1 | Pranika | Publish the seal hash publicly | **Not done — cannot be done by a script** | `artifacts/results/seal.json` (`url` still `""`) |
| M2 | T1 | Pranika | Finish the Arm A data card | Done | `docs/data_card.md` |

**M2 — what was actually found.** The card was not five `TBD` fields short.
That description in `CLAUDE.md` and `ASSIGNMENTS.md` was stale: the card had
already been completed earlier the same day and the two status files were
never updated. Audited against the file, `grep TBD docs/data_card.md` returns
nothing, and every number in the Shape section matches
`artifacts/clean/ingest_summary.json` exactly — 801 patients, 20,531 features,
class counts BRCA 300 / KIRC 146 / LUAD 141 / PRAD 136 / COAD 78, 0 missing
cells, 267 constant columns.

Two real gaps remained, and both are fixed:

1. The licence was split across two blockquotes with a blank line between
   them. On the UCI page it is one continuous paragraph. Under a rule that
   says *verbatim, never paraphrased*, reformatting the source is the same
   class of error as rewording it. Merged into one block.
2. The **required citation string was missing entirely.** CC BY 4.0 makes
   attribution a licence condition, so shipping the deck without it is a
   licence breach, not a formatting slip. Added verbatim:
   `Fiorini, S. (2016). gene expression cancer RNA-Seq [Dataset]. UCI Machine
   Learning Repository. https://doi.org/10.24432/C5R88H.`

Both blocks were re-read from the live UCI page on 2026-09-03 and match
character for character. Stale `[~]` entries corrected in `CLAUDE.md` and
`ASSIGNMENTS.md`.

**M1 — why it is still open.** The seal was re-verified intact today:

```
venv/bin/python ml/src/seal.py --verify
seal intact: 8735533aa890057016c617d32da280c444cf6952b50562978570892740e1c2b4
sealed on 2026-09-02
```

Nothing further can be automated. Publishing needs a public, timestamped post
from a real account — the whole point is a timestamp we do not control, so a
script writing the file cannot produce the evidence. The post text is ready
above under Day 1; it has not changed. **A member must post it, screenshot it,
and paste the URL into `seal.json`.** Six pipeline stages have now run against
a seal that is still private.

---

### Day 2 addendum — lead scripts: quantum SVM and grouped folds · 2026-09-03

| Slot | Tier | Person | Task | Status | Output |
|---|---|---|---|---|---|
| LEAD | T3 | Pranika | `quantum_svm.py` — score the quantum arm | Done | `artifacts/results/metrics.json` |
| LEAD | T3 | Pranika | Grouped split support in `make_folds.py` | Done | `ml/src/make_folds.py` |

**The quantum arm exists now.** Before this, `metrics.json` held six models and
every one of them was `family: "classical"` — the sealed comparison had one
empty side and could not be computed at any confidence level.

`quantum_svm_fixed`, fitted on the cached projected kernel with
`SVC(kernel="precomputed")`, scores **AUROC 1.000 on all five folds** — pooled
1.0000, AUPRC 1.0000, sensitivity 1.000, specificity 0.998, ECE 0.006, kernel
construction 24.5s across the five folds.

That number is the important finding, and it is not good news dressed up: the
quantum arm matches the classical ceiling exactly. It confirms blocker 1 from
the other direction — **the saturation is a property of the task, not of the
classical models.** No amount of kernel work moves a comparison where both
sides are at 1.000.

**`quantum_svm_trained` was deliberately NOT produced.** The sealed
`primary_comparison` names `quantum_svm_trained`, which requires
`theta_trained.npz` from a trainable-circuit stage that has not been written.
The script refuses to score the fixed arm under the trained name and prints why.
This matters for planning: **if the trainable circuit is cut, the sealed
primary comparison cannot be computed as specified.** That is a declared
deviation to be written up in `docs/verdict.md` and stated on the slide — not
something to paper over by renaming a row. `commitment/protocol.yaml` is
untouched either way.

**Scoring was centralised into `common.py`** so both arms are scored by
byte-identical code. If the arms used different metric implementations, any
difference between them could be the metric rather than the model. `baselines.py`
was refactored onto the shared functions and re-run; every classical metric
value is bit-identical to the previous run — only `train_seconds` and
`infer_ms` moved, which is wall-clock jitter. Verified by diffing the old and
new `metrics.json` field by field.

**Grouped folds for arm B.** `make_folds.py` now writes a second manifest,
`artifacts/folds/fold_manifest_parkinsons.json`, using `StratifiedGroupKFold`
on the subject id. The calibration carve-out inside the training pool is
grouped too — a subject leaking from training into calibration corrupts the
calibrator just as surely as one leaking into test.

Two safety properties, both verified rather than assumed:

- **Arm A cannot drift.** Re-running the script regenerates arm A from seed 42
  and compares against the file on disk. Identical output prints "manifest
  unchanged"; a difference refuses to overwrite and stops, because every cached
  artifact was built against the existing file. Confirmed today: arm A came
  back unchanged.
- **No subject spans two splits.** Checked explicitly per fold, and confirmed
  against a synthetic fixture matching the real arm B shape (756 recordings,
  252 subjects, 188 PD / 64 healthy): 453 train / 150 calib / 153 test, subject
  counts 151 / 50 / 51 summing to 252, and **0 subject overlaps** across any
  pair of splits in any fold.

The real arm B run is blocked on the `dataset-acquisition` branch being merged,
so the script skips arm B with an instruction rather than failing.

Test suite: 10 passed.

---

### Day 3 — quantum framework switched from PennyLane to Qiskit · 2026-09-03

| Slot | Tier | Person | Task | Status | Output |
|---|---|---|---|---|---|
| LEAD | T3 | Pranika | Port the quantum kernel to Qiskit | Done | `ml/src/quantum_kernel.py` |

Team decision. **The sealed protocol names no framework**, so this touches
nothing in `commitment/` and the hash is unaffected — worth stating plainly,
because "they changed the quantum library mid-project" is the kind of thing
that sounds like it should invalidate a seal and does not.

**What changed.** `ml/src/quantum_kernel.py` is now Qiskit. The circuit is
built once as a parameterised `QuantumCircuit` and bound per patient, then
simulated exactly with `qiskit.quantum_info.Statevector`. Same encoding
(RY(c·x) per marker, linear CZ chain), same readout (Pauli X/Y/Z per qubit,
36 dims), same one-circuit-evaluation-per-patient structure.

`qiskit-aer` is deliberately **not** a dependency. Exact statevector simulation
of 12 qubits is a 4096-amplitude vector, plain Qiskit does it in ~1.7s per
fold, and one fewer package is one fewer thing that breaks on a teammate's
laptop. Add `qiskit-ibm-runtime` only when the Day 6 hardware run needs it.

**Proof the port is exact.** The old PennyLane kernels were kept and compared
against the new ones element by element:

| Fold | max abs diff, `K_tr` | max abs diff, `K_te_tr` | max abs diff, `P_tr` | active dims |
|---|---|---|---|---|
| 0 | 2.054e-14 | 1.799e-14 | 8.771e-15 | same |
| 1 | 2.209e-14 | 2.021e-14 | 7.438e-15 | same |
| 2 | 2.154e-14 | 2.165e-14 | 8.438e-15 | same |
| 3 | 2.187e-14 | 2.287e-14 | 7.661e-15 | same |
| 4 | 2.076e-14 | 2.032e-14 | 8.438e-15 | same |

Worst difference anywhere: **2.287e-14**, against a float64 epsilon of
2.220e-16 — about a hundred epsilons, which is ordinary accumulation over a
4096-amplitude statevector and 36 expectation values. The two frameworks agree
to floating-point precision. `quantum_svm.py` re-run afterwards returns the
identical AUROC 1.000 on every fold, so no downstream number moved.

**Qiskit is also faster here:** 1.7s per fold against PennyLane's ~4.7s.

**Gotcha for anyone writing Qiskit on this project.** Pauli labels are
little-endian — the rightmost character is qubit 0, so the operator on qubit w
is `"I"*(n-1-w) + P + "I"*w`. Getting it backwards transposes the readout
silently and still produces a plausible kernel. `readout_operators()` builds
the labels so nobody has to.

**Dependency changes.** Removed `pennylane`, `pennylane-lightning`, `autoray`
and `autograd`; added `qiskit==1.2.4`. Three of the four Day 1 dependency pins
existed only to hold PennyLane 0.37 together, so the install is now
substantially simpler — only the `setuptools==70.0.0` pin for CodeCarbon
survives. **Everyone must re-run `venv/bin/pip install -r ml/requirements.txt`.**

The PennyLane entries in the error table below are kept as history. They no
longer apply to a fresh install.

---

## Day 4 · 2026-09-05 — arm C promoted, the verdict machinery built

Decision taken this morning: **arm C (PTB-XL ECG) carries the primary
comparison.** Arm A is saturated and cannot support it — see the interval
table below. Arm A is not abandoned and its seal is untouched; it is reported
as the honest null result it is.

| Slot | Tier | Person | Task | Status | Output |
|---|---|---|---|---|---|
| LEAD | T3 | Pranika | Merge arm C; arm C fold manifest | Done | `artifacts/folds/fold_manifest_ptbxl.json` |
| LEAD | T3 | Pranika | Arm C cleaning, QUBO, kernel, scoring stages | Done | `ml/src/*_ptbxl.py` |
| LEAD | T3 | Pranika | `bootstrap_ci.py` — the sealed interval machinery | Done | `artifacts/results/metrics*.json` |
| LEAD | T3 | Pranika | `significance.py` and the verdict | Done | `docs/verdict.md` |
| LEAD | T3 | Pranika | Backend — FastAPI over the artifacts | Done | `backend/app/` |

### Arm A is saturated, and now the intervals prove it

`bootstrap_ci.py` ran the sealed `bootstrap_2000_paired_indices`:

| Model | AUROC | 95% CI |
|---|---|---|
| `dummy` | 0.4867 | [0.4534, 0.5205] |
| `logistic_regression` | 1.0000 | [1.0000, 1.0000] |
| `linear_svm` | 1.0000 | [1.0000, 1.0000] |
| `rbf_svm` | 1.0000 | [1.0000, 1.0000] |
| `random_forest` | 1.0000 | [0.9998, 1.0000] |
| `pca12_rbf_svm` | 1.0000 | [1.0000, 1.0000] |
| `quantum_svm_fixed` | 1.0000 | [1.0000, 1.0000] |

`dummy` straddles 0.500, so the labels are sound and the ceiling is a property
of the task, not leakage. Every other interval has **zero width**. The sealed
comparison on arm A is exactly 0.0000 and no advantage is provable in either
direction, by anyone, ever, on this dataset.

### Why arm C changes the picture

801 patients with a 160-record test set cannot resolve a small AUROC
difference. Arm C gives **21,799 recordings from 18,869 patients**, and about
**4,356 test recordings per fold** — 27x arm A's test set.

Arm C's folds are **the dataset authors' own** `strat_fold`, used unchanged and
paired 2/2/6 into the five the pipeline expects. Verified before use: 0 of
18,869 patients span more than one official fold, so the split is
patient-disjoint without us having to defend a split of our own. The arm needs
no seed, because nothing about its splits is random.

### The declared protocol deviation

The seal names `quantum_svm_trained` as the quantum side of the primary
comparison. The trainable circuit was cut, so that model does not exist.
`significance.py` **refuses to score `quantum_svm_fixed` under the sealed
name** — that would report a number the seal does not describe. It records the
sealed test as not computable, and separately reports the fixed arm as a
clearly-labelled substitution. Both go on the slide.
`commitment/protocol.yaml` is unedited.

### What was found in the working tree

- The local PTB-XL copy was **incomplete**: 4,792 of 21,799 records, and
  `scp_statements.csv` was missing entirely. Mili's feature summary was built
  on a complete copy on her own machine. Resumed the sync; the label rule then
  reproduced her counts exactly (9,069 normal / 12,730 abnormal), which
  independently verifies her extraction.
- `ptbxl_features.py` read `data/raw/ptbxl`; the download lands in
  `data/raw/ptb-xl`. Now accepts either name.
- `groups.csv` and `strat_fold.csv` are written with `index=False`, so they
  align by row position. Joining them on an index would have paired the wrong
  patient with the wrong label — silently.

---

## Day 5 · 2026-09-06 — the frontend becomes a platform

The eight screens existed but every number on them was invented:
`lib/api.ts` shipped with `USE_MOCK = true` and a `lib/mock.ts` of hand-written
figures. The backend had been serving the real artifacts since Day 4 and
nothing was reading it. This closes that gap and adds the interactive pieces
the problem statement's Deliverable 5 asks for.

| Slot | Tier | Person | Task | Status | Output |
|---|---|---|---|---|---|
| LEAD | T3 | Pranika | Wire every screen to the live API; delete the mocks | Done | `frontend/lib/{api,useApi,arm,types}.ts` |
| LEAD | T3 | Pranika | Routes for the artifacts nothing served | Done | `backend/app/main.py` |
| LEAD | T3 | Pranika | Dataset upload and profiling | Done | `POST /api/ingest/profile` |
| LEAD | T3 | Pranika | Interactive threshold, cohort explorer, live train | Done | `frontend/app/{threshold,predict,run}/` |
| LEAD | T3 | Pranika | Score `quantum_svm_trained` on arm C; close the deviation | Done | `artifacts/results/metrics_ptbxl.json` · `docs/verdict.md` |

### What is now real

Every figure on every screen is fetched from `backend/app/`, which reads
`artifacts/`. There is no fallback data left in the frontend — `lib/mock.ts` is
deleted, so a screen with no artifact behind it renders the "Not computed yet"
panel and prints the command that would produce it, rather than a plausible
number. That is CLAUDE.md rule 5 enforced by construction: there is nothing to
substitute.

Five artifacts were on disk with no route to reach them — `abstention.json`,
`bandwidth.json`, `scaling.json`, `vqc.json`, `hardware.json`. All five now
have one, arm-filtered.

### The interactive parts

- **Threshold** recomputes sensitivity, specificity, precision, F1 and the full
  confusion matrix in the browser from the pooled held-out predictions, at any
  cut-off. Verified: at t = 0.500 the `rbf_svm` matrix is 300/0/1/500; at
  t = 0.020 false positives rise to 14. Nothing is precomputed.
- **Predict** is a cohort explorer over real held-out patients — filter by
  class or by misclassification, select one, see its probability, risk tier
  (from the sealed cuts in `calibration.json`) and the fold's SHAP ranking.
  It deliberately does **not** score arbitrary input: no model is persisted, so
  that would mean fitting inside the API, which rule 4 forbids. The screen says
  so on its face rather than leaving it unexplained.
- **Run Training** streams `/api/train` over server-sent events — the reduced
  demo run, with the cached full-pipeline figure shown beside the live one
  throughout. Verified end to end in a browser: 2 folds, 120 rows, 0.04s.
- **Bring your own dataset** takes a CSV, stores it under `data/uploads/`
  (now gitignored) and reports rows, columns, missingness and every binary
  column as a *candidate* label. It does not guess the target and does not
  train — it ends with the pipeline command to run next.
- The **arm switcher** is global: every screen re-fetches against arm A or
  arm C. Verified that switching to C brings up 21,799 recordings.

### Documentation re-audited against the working tree

`docs/criteria.md`, `PROGRESS.md` and `CLAUDE.md` had all drifted badly — in
the **pessimistic** direction, which is the more dangerous one for a judge.
`criteria.md` was last audited 2026-09-04 and still said `backend/` contained
"no Python at all"; `PROGRESS.md` carried 24 unchecked boxes for work that had
demonstrably run. A document that understates a finished project reads as
disorganised, and worse, it contradicts the running app.

All three were rebuilt against the tree under the existing tick rule — every
`[x]` names a file that was opened during this audit. Counts moved from
6 of 22 complete to **20 of 22**, with two honest partials.

Each cited JSON artifact was also checked with `git check-ignore`: all are
committed, so a judge cloning the repository can open every one. The
`D3 · Parameterized circuits` row was re-pointed from `theta_trained.npz`
(gitignored, regenerated locally) to `vqc.json`, which is committed and records
the 48 trainable parameters and the SPSA optimiser.

### The one substantive gap the audit surfaced — and its closure

The audit found `quantum_svm_trained` scored on arm A but **absent from
`metrics_ptbxl.json`**, the arm that carries the primary comparison, which is
why `verdict.md` had been reporting the sealed test as not computable there.
The audit deliberately did not fix it: it changes the headline result, and that
should be an act of its own rather than a side effect of a docs pass.

It was run afterwards, on its own, later the same day.

**Nothing needed to be written or changed to do it.** All five
`artifacts/grams/ptbxl_fold_*/theta_trained.npz` were already on disk from the
trainable-kernel stage, carrying every key `quantum_svm_ptbxl.py` reads
(`K_tr`, `K_ca_tr`, `K_te_tr`, `ytr_capped`, `c`, `seconds`). The script's
`trained_kernels_exist()` gate — which requires **all five** folds, never a
subset — passed on the first attempt and the trained arm scored itself.

`quantum_svm_ptbxl.py`, per fold:

| Fold | fixed | trained | train / test rows |
|---|---|---|---|
| 0 | 0.8089 | 0.8090 | 4,000 / 4,356 |
| 1 | 0.8078 | 0.8079 | 4,000 / 4,366 |
| 2 | 0.8185 | 0.8185 | 4,000 / 4,347 |
| 3 | 0.8179 | 0.8180 | 4,000 / 4,349 |
| 4 | 0.7937 | 0.7937 | 4,000 / 4,381 |
| **pooled** | **0.8088** | **0.8089** | c = 0.2 throughout |

Kernel construction cost, reported inside the total rather than excluded as
pre-processing: 139.2 s for the fixed arm across five folds, **1,356.1 s for
the trained arm** — roughly 10x, and the honest price of SPSA's ~12,700 circuit
evaluations per fold.

`bootstrap_ci.py` then filled the intervals from 2,000 paired resamples of
21,799 pooled predictions, seed 42, and `significance.py` applied the sealed
rule.

**The sealed comparison now returns a result on both arms:**

- Arm A — `quantum_svm_trained` minus `rbf_svm` = **+0.0000 [0.0000, 0.0000]**,
  includes zero, no significant difference. Unchanged.
- Arm C — **+0.0030 [0.0022, 0.0037]**, excludes zero. Under the sealed rule
  this fires.

**It fires, and it is still not a quantum-advantage headline.** The sealed rule
names exactly one comparator. Against the full board `quantum_svm_trained`
ranks **3 of 9**, and `pca12_rbf_svm` scores 0.8314 — ahead by +0.0225, about
7.5x the sealed margin. `significance.py` prints that context itself rather
than leaving it to whoever reads the number, and `verdict.md` carries it under
the heading "This is not a quantum-advantage result". Both halves go on the
slide together.

**The trained kernel buys almost nothing, and that is the finding.** 0.8089
against 0.8088 is a gain of 1e-4 in AUROC, which tracks the kernel-target
alignment gain recorded in `ptbxl_trained_kernel_summary.json`: a mean of
8.94e-05 over 60 SPSA steps. `theta` is initialised to zeros, which by
construction reproduces the fixed kernel exactly, and 60 steps move it barely
at all. Do not present the trainable circuit as an improvement; present it as
the stage the seal required, honestly scored, showing that learned rotation
angles did not help on this data.

**The declared protocol deviation is closed.** There is no longer a substitution
on the slide. `commitment/protocol.yaml` was never edited, and `seal.py`
re-verified the hash unchanged after the run
(`Already sealed on 2026-09-02 -- hash unchanged`). All 19 tests in
`ml/tests/` pass, including `test_no_leakage.py`.

### Verified in a browser, not just compiled

All eleven routes were driven headless: real data on every screen, zero console
errors, zero pages stuck loading, and no screen falling back to
"Cannot reach the API". Production build passes. The Playwright dependency used
for that check was removed afterwards so `setup.sh` is unchanged for the team.

---

## Errors hit, and their fixes

Add every new one. This table is the reason the next person does not lose an hour.

| Error | Cause | Fix |
|---|---|---|
| `archive did not contain ['data.csv', 'labels.csv']` | The UCI zip holds a `.tar.gz`, and the CSVs are inside *that* | Fixed in `fetch_data.py`; it now unpacks both layers |
| `AttributeError: ... 'autoray.autoray' has no attribute 'NumpyMimic'` | `autoray` 0.7 dropped an API PennyLane 0.37 imports | Pinned `autoray==0.6.12` |
| `ModuleNotFoundError: No module named 'pkg_resources'` | Python 3.12 no longer ships `setuptools` by default; CodeCarbon still imports it | Pinned `setuptools==70.0.0` |
| Cross-fold overlap looked like 4 of 300 | Column indices are fold-local; cleaning drops different columns per fold | Compare by feature name; `screened.npz` now also stores `orig_idx` |
| QUBO panel was different every seed (stability 1/20) and lost to greedy | `gamma` ≈ 25.8 put the cardinality penalty ~50× above the real objective, so the annealer's temperature schedule only ever enforced "exactly 12" | Rescale `s` by max and `O` by its 95th percentile before building the QUBO (`gamma` → ~13), then polish with a 1-swap local search. More `num_sweeps` did **not** help — do not reach for that first |
| `test_no_leakage.py` failed on `qubo_select.py` using `StratifiedKFold` | The guard flags any splitter in any pipeline script by name. This use is 3-fold CV *inside* a fold's training rows, which is legitimate | Added a line-level opt-in marker `# inner-cv: training rows only`. The guard stays strict; audit every use with `grep -rn "inner-cv: training rows only" ml/src` |
| `ModuleNotFoundError` on any of our packages | System Python used instead of the project one | Prefix every command with `venv/bin/python` |
| PTB-XL feature script crashed on a missing `.hea` | The local download was 4,792 of 21,799 records; an interrupted `aws s3 sync` | Resumed the sync. The script's hard failure was CORRECT — it refuses to write a partial matrix, which is what "fail loudly" is for |
| `scp_statements.csv` missing from `data/raw/ptb-xl/` | The same interrupted sync; the file sorts after `records100/` so it lands last | Pulled it directly from PhysioNet. Without it the NORM-vs-rest label cannot be built — the naive "is NORM in scp_codes" rule gives 9,514, not the correct 9,069 |
| `test_no_leakage.py` failed on `quantum_kernel_ptbxl.py` using `train_test_split` | Used to draw arm C's capped training subsample. Not a split — but the guard forbids any splitter in a pipeline script, and rightly | Replaced with an explicit seeded per-class draw. Verified: exactly 4,000 rows, positive rate 0.4145 unchanged, no duplicates |
| Arm A's median-distance heuristic would allocate ~32 GB on arm C | It builds an `n x n x d` tensor; fine at 480 training rows, fatal at 13,077 | `sklearn.metrics.pairwise.euclidean_distances` — same number, no 3-D allocation. Arm C also caps training at 4,000 rows, and **the classical baselines read that same subsample** so the comparison is not measuring training-set size |
| `.gitignore` did not cover subfolders in `data/raw/` | Pattern was `data/raw/*.csv`; nested path `data/raw/parkinsons/` was untracked | Lead widened `.gitignore` to `data/raw/` (commit `0e8fd9a`) |
| `python ml/src/fetch_parkinsons.py` file not found | Script planned for lead implementation per `docs/ACQUISITION.md` | Reported to lead; data card & schema verified against dataset specifications |
| `/api/abstention` returned 500 for every arm | `abstain.py` writes `-inf` as the threshold meaning "answer everything". JSON cannot represent it, so serialisation blew up | `json_safe()` in `artifacts.py` maps non-finite floats to `null` at the read boundary, so every route is covered. `null` reads as "no number here", which is true — a finite stand-in would have been an invented value |
| Bandwidth sweep bars rendered blank and the page threw `Cannot read properties of undefined` | The sweep is keyed by JSON floats (`"1.0"`), but JS `String(1.0)` produces `"1"`, so the lookup missed | Match keys numerically (`Number(k) === c`), not textually. Watch for this on any artifact whose keys are floats |

