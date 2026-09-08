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

# Day 6 — 2026-09-06

Three defects were found to be **shipping**, and one of them put a backwards
number on a screen. They were fixed before any new feature was built. Then the
platform got the thing it never had: a path that scores a single new patient.

| Slot | Person | Task | Status | Output |
|---|---|---|---|---|
| P0.1 | Lead | Fix the inverted risk tier on arm C | done | `backend/app/artifacts.py`, `frontend/lib/orientation.ts`, `frontend/app/predict/page.tsx`, `ml/tests/test_tier_orientation.py` |
| P0.2 | Lead | Delete the false hardware claim and the false energy claim | done | `docs/LIMITATIONS.md`, `docs/limitations_page.md`, `docs/FRONTEND.md` |
| P0.3 | Lead | Re-run `calibrate.py` and `robustness.py` for the missing arms | done | `calibration.json`, `robustness.json` |
| P0.4 | Lead | Record and seal the arms B/C protocol, separately and honestly | done | `commitment_addendum/protocol_addendum_arms.yaml`, `artifacts/results/seal_addendum.json`, `ml/src/seal.py`, `ml/src/significance.py` |
| P0.5 | Lead | Subject-overlap leakage assertion for the grouped arms | done | `ml/tests/test_no_leakage.py` (+5 tests) |
| P1-A | Lead | Export a fitted-model bundle for arm C | done | `ml/src/export_inference.py`, `artifacts/inference/` (8.7 MB) |
| P1-B | Lead | Live single-ECG inference + the replay proof | done | `ml/src/infer_ptbxl.py`, `ml/tests/test_live_inference.py` |
| P1-C | Lead | Backend routes and the Screening Clinic screen | done | `backend/app/live.py`, `backend/app/main.py`, `frontend/app/clinic/page.tsx` |
| P3 | Lead | Audit arm A against the "manufactured data" suspicion | done | `ml/src/audit_arm_a.py`, `docs/arm_a_audit.md` |
| P2 | Lead | Documentation | done | `CONTRACTS.md`, `PIPELINE.md`, `ARCHITECTURE.md`, `FRONTEND.md`, `LIMITATIONS.md`, `REFERENCES.md`, `FEASIBILITY.md`, `SCOPE.md`, `QNN_PLAN.md`, data cards |

## The three defects, and what they actually were

**D1 — the risk tier was inverted on arm C, on screen.** Arm C's task is
`norm_vs_rest`, so its positive class is `NORM` — the *healthy* class. Every
stored probability is P(normal), and the sealed tiers are cuts on it. Measured
in `calibration.json`: arm C `rbf_svm`'s `high` tier has
`observed_positive_rate: 0.7374`, i.e. **74% healthy people**.
`frontend/app/predict/page.tsx:57` rendered that under the label "Risk tier:
High". The colour ramp (green→red) and the sort order were wrong the same way,
so the healthiest patients sat at the top of the worklist in red.

It survived because it is *correct* on arm A, where positive = BRCA, and arm A
is the default arm.

Fixed by declaring the orientation once in `backend/app/artifacts.py`, serving
it on three routes, and reporting **both** scales everywhere: `sealed_tier` on
P(positive) so a reader can reconcile against `calibration.json`, and
`clinical_tier` for what it means to a patient.

**D2 — the headline model had no calibration on the headline arm.**
`quantum_svm_trained` was absent from `calibration.json` for arm C entirely, and
`ptbxl_calibrated_quantum_svm_trained.npz` did not exist. Diagnosis correction:
this was **not** a bug in `calibrate.py`'s arm discovery — `ARMS` at
`calibrate.py:51-55` listed all three arms all along. The artifact was simply
stale, written before `quantum_svm_trained` landed on arm C. Re-running the
stage fixed it.

**D3 — arm B had no permutation control.** `robustness.json` contained arms
`['A','C']` only, so the arm that *passes* the sealed test had no evidence on
disk that its result was not leakage. Re-running `robustness.py` covered it.

## Numbers actually seen

Calibration, after re-running — all three arms, `ECE before → after`:

- arm A: 9 models, every one improved. `quantum_svm_trained` 0.0061 → 0.0007.
- arm B: 8 models, every one improved. `rbf_svm` 0.0718 → 0.0513.
- arm C: 9 models, every one improved. `quantum_svm_trained` 0.0351 → 0.0065.

Robustness — **label permutation passed on every arm**, which is the direct
empirical test for leakage:

| Arm | Real AUROC | Permuted | Verdict |
|---|---|---|---|
| A | 1.0000 | 0.5229 | PASS |
| B | 0.7671 | **0.4260** | PASS — first time measured |
| C | 0.8059 | 0.4894 | PASS |

Arm A audit (`ml/src/audit_arm_a.py`) — the "synthetic data" suspicion tested
directly and **rejected**:

- decimal places used: 1, 8, 9, 10, 11, 12 → log2(RSEM+1) RNA-Seq output
- exact zeros 0.1422; **267 genes never expressed** in any patient; 1,259 >90% zero
- **0 exact duplicate rows**
- **max patient-to-patient correlation 0.81125, and 0 pairs above 0.95** — no
  technical replicates spanning a split
- **best single gene AUROC 0.995123**; only **3** genes reach 0.99 alone and
  **0** reach 0.999

So the 1.000 is real multivariate signal, not a give-away feature and not
leakage. The limitation is the task: BRCA (300) vs KIRC (146) / LUAD (141) /
PRAD (136) / COAD (78) is tissue-of-origin classification across four organs.

Export bundle — both guards returned **exactly 0.0** on all five folds:

- cleaning recompute vs `data.npz`: 0.0 (×5)
- refit vs stored predictions: 0.0 for `quantum_svm_trained`, `rbf_svm` and
  `pca12_rbf_svm` (×5 folds = 15 checks)
- 8.7 MB, 46.6 s, isotonic calibrators 122/124/130 knots over 21,799 rows

Live inference replay — 25 held-out recordings pushed through the **full path
from raw `.hea`/`.dat` bytes**:

- worst probability difference vs the stored pipeline: **6.35e-08** (tolerance 1e-6)
- worst standardised-vector difference: **4.01e-07** (tolerance 1e-5)
- one recording end to end over HTTP: **2.2–3.4 s**, almost all interpreter start

Seals, both verifying independently:

- arm A `8735533aa890057016c617d32da280c444cf6952b50562978570892740e1c2b4`, **unchanged**
- arms B/C addendum `4341cf0a032c810b4a8be37c4b05f4f6e8f79ed07d3fee8b4d506db93642f98d`, recorded 2026-09-06

Test suite: **19 → 41 passing**, 22 of them added today and none skipping.
Per file: `test_no_leakage` 8 → 13 (+5 grouped-arm assertions),
`test_tier_orientation` 10 (new), `test_live_inference` 7 (new),
`test_seal` 3, `test_process_parkinsons` 8.

Efficiency, restated in units we actually measured: the projected kernel used
801 circuit evaluations on arm A where the pairwise variant would need 384,480
(**480x**), and 12,722 on arm C against 50,888,000 (**4,000x**). Note this
corrects the "~400x" figure carried in `CLAUDE.md`.

## What broke, and one design reversal

`seal.py` hashes *every file* in `commitment/`. Dropping the arms addendum in
there would have changed the digest and broken verification of the arm A seal —
the one artifact in this project that genuinely predates its results. The two
files also have different epistemic status. They are now sealed separately, and
the separation is the point: merging them would launder a post-hoc record into
the credibility of a pre-registration.

The plan said "store plain arrays, not joblib", on the grounds that a pickle is
version-coupled and opaque. **That was reversed after measurement.** sklearn
stores `support_vectors_` as shape `(0, 0)` for a precomputed kernel, so a
rebuilt estimator has nothing to index — the attempt produced a decision
function wrong by 5.72. And `SVC.predict_proba` is not
`sigmoid(A·decision_function + B)`: libsvm runs `sigmoid_predict` then
`multiclass_probability`, a hand port was still 4.7e-3 off, and `predict_proba`
is not even a pure function of `decision_function` (2 of 4,355 rows are
non-monotonic in it). joblib reproduces the stored predictions at exactly 0.0.
The two real objections are answered rather than ignored: the fitted numbers are
*also* written to `transform.npz` as a readable audit copy, and `bundle.json`
records the library versions so a mismatch fails loudly.

---

## Day 6b · 2026-09-06 — the presentation rebuild

Tracked in `PROGRESS_V2.md`, which mirrors `PROGRESS.md`'s tick discipline. The
diagnosis behind it: the project had five real USPs and no argument. They are
five links in one chain about screening, and `docs/PITCH.md` is now the single
source of truth for every number any of them quotes.

| Task | Person | What | Status | Output |
|---|---|---|---|---|
| P0.1 | Lead | `README.md:28` false IBM free-tier claim; re-grep on behaviour, not on a remembered sentence | done | `README.md`, `Core-build-plain.md` |
| P0.2 | Lead | `docs/DEFENCE.md:171` "we pre-registered" said of arm C | done | `docs/DEFENCE.md` |
| P0.3 | Lead | Prevalence sweep scored the healthy class on arm C; orientation table added to `ml/src/common.py` | done | `ml/src/common.py`, `ml/src/robustness.py`, `robustness.json` |
| P0.4 | Lead | Pin the ml and backend orientation tables together | done | `ml/tests/test_tier_orientation.py` |
| P1.1 | Lead | The chain, the 30-second script, say/don't-say, the claims registry | done | `docs/PITCH.md` |
| P1.2 | Lead | Lead with the chain, not a seven-item feature list | done | `README.md` |
| P5.2 | Lead | The `~400x` sweep | done | 4 files |
| P5.3 | Lead | Stale arm B line; unverified npj citation | done | `PROGRESS.md`, `docs/EVALUATION.md` |
| P5.1 | Lead | Claims-consistency test, seeded with the four claims that drifted | done | `ml/tests/test_claims_consistency.py`, `ml/src/quantum_kernel.py`, `frontend/app/quantum/page.tsx` |
| P1.4 | Lead | The chain as data; "Link N of 5" on every screen | done | `frontend/components/LinkBadge.tsx`, 11 screens |
| P1.3 | Lead | Home page leads with the five links; evidence moves below, unchanged | done | `frontend/app/page.tsx` |
| P2.1 | Lead | Freeze a screening cohort the demo runs from | done | `ml/src/export_cohort.py`, `artifacts/cohort/ptbxl_screening.json`, `ml/tests/test_cohort.py` |
| P2.2 | Lead | `GET /api/screening/cohort` | done | `backend/app/artifacts.py`, `backend/app/main.py` |
| P2.3–P2.5 | Lead | `/screening` — worklist, patient card, the Reveal | done | `frontend/app/screening/page.tsx`, `frontend/components/Controls.tsx`, `frontend/components/Nav.tsx`, `frontend/lib/types.ts` |
| P2.6 | Lead | Every number with its human sentence | done | `frontend/components/Plain.tsx` |
| — | Lead | Re-run the stale abstention artifact, and guard the whole class | done | `artifacts/results/abstention.json`, `ml/tests/test_claims_consistency.py` |
| P3.1 | Lead | MI staging (positive) and the lead-time null, together | done | `ml/src/early_detection.py`, `artifacts/results/early_detection.json`, `ml/tests/test_early_detection.py` |
| P3.2 | Lead | `GET /api/early` + the `/early` screen | done | `backend/app/main.py`, `frontend/app/early/page.tsx`, `frontend/lib/types.ts`, `frontend/components/Nav.tsx` |
| P3.3 | Lead | The early-detection write-up | done | `docs/EARLY_DETECTION.md` |
| P5.5 | Lead | Three prepared answers | done | `docs/DEFENCE.md` §11a, §11b |
| P4.1 | Lead | Three-mode nav; the eleven screens demoted behind Evidence; a reachability guard | done | `frontend/components/Nav.tsx`, `ml/tests/test_claims_consistency.py` |
| P4.2 | Lead | Warm inference worker, with the cold path kept as a labelled fallback | done | `ml/src/infer_ptbxl.py`, `backend/app/live.py`, `backend/app/main.py`, `ml/tests/test_warm_worker.py` |
| P4.3 | Lead | Pre-warm on boot, reset button, one-command start, offline pinned by a test | done | `scripts/demo.sh`, `frontend/app/clinic/page.tsx`, `frontend/lib/useApi.ts`, `frontend/lib/types.ts`, `ml/tests/test_claims_consistency.py` |
| P5.4 | Lead | GLOSSARY plain tier bound to `Plain.tsx` by a test; PROBLEM_STATEMENT link map; criteria `L` column | done | `docs/GLOSSARY.md`, `docs/PROBLEM_STATEMENT.md`, `docs/criteria.md`, `ml/tests/test_glossary_plain_tier.py` |
| P5.6 | Lead | Doc index, contracts and pipeline stages for the new artifacts | done | `CLAUDE.md`, `docs/CONTRACTS.md`, `docs/PIPELINE.md`, `docs/FRONTEND.md`, `docs/ARCHITECTURE.md` |
| P5.7 | Lead | The demo script — six speakers, 8 minutes, bad news volunteered first | done | `docs/DEMO_SCRIPT.md` |
| — | Lead | All-arms verification pass; found and closed the arm B sealed-result gap | done | `docs/PITCH.md`, `docs/DEMO_SCRIPT.md`, `ml/tests/test_claims_consistency.py` |

### P5.1 — the numbers seen

`ml/tests/test_claims_consistency.py` binds `docs/PITCH.md` to `artifacts/` in
both directions and scans the repo for claims we have retired. **48 tests; the
suite went 46 → 94 passing.**

Twenty registry rows are checked against the artifact that proves them, and
every one reproduced: panel size 12 of 20,531 (arm A) and of 120 (arm C);
diversity gain **3.429x / 1.503x / 1.207x** on arms A / C / B, quoted in the
doc as 3.4x, 1.5x and 1.2x; circuit evaluations **801 vs 384,480** (480x) and
**12,722 vs 50,888,000** (4,000x); sealed abstention target 0.90; arm C's
screening yield PPV **0.0693** and **14.4** screened per true case at 1%
prevalence; permuted AUROC **0.5229 / 0.4260 / 0.4894**; `pca12_rbf_svm`
**0.8314** against `quantum_svm_trained` **0.8089**.

The pairwise count is derived, not asserted: `n_circuit_evaluations` times the
training-set width from the same `pqk.npz`. So 384,480 and 50,888,000 cannot
drift away from the arrays they describe.

Four structural guards go beyond arithmetic. The seal prefix in `PITCH.md` must
still be `seal.json`'s hash and `seal.json` must still cover exactly two files —
that is the "never add anything to `commitment/`" rule made mechanical.
`PROB_TOL` in `test_live_inference.py` must stay at or below 1e-6, because the
6.35e-08 replay claim rests on that assertion staying tight. And a test asserts
that no quantum model leads arm C: if that ever fails it is good news, but it
means `PITCH.md`, `docs/verdict.md` and the defence script are all wrong and
must be changed deliberately rather than discovered on a slide.

The retired-claim scan works on **paragraphs, not lines**, because the sentence
that retires a claim is usually a line or two away from the quotation of it —
`CLAUDE.md`'s "The false hardware claim is gone" paragraph quotes the dead claim
verbatim. Three files are excluded by name (`documentation.md`, `PROGRESS_V2.md`,
`Core-build-plain.md`): they exist to record what was wrong, and rule 8 requires
it. Verified as a negative control by re-introducing "roughly 400x slower" into
`PITCH.md`, which the scan caught at `docs/PITCH.md:170`.

**It found two live copies of the retired `400x` claim that the P5.2 sweep
missed** — `ml/src/quantum_kernel.py:15` and `frontend/app/quantum/page.tsx:79`,
both saying the pairwise variant is "roughly 400x slower". Both now carry the
measured pair with its arm. That is the mechanism paying for itself on the day
it was written.

Seals re-verified unchanged: arm A `8735533a…`, addendum `4341cf0a…`.
`npx tsc --noEmit` clean.

### P1.3 / P1.4 — the numbers seen

`frontend/components/LinkBadge.tsx` holds the chain once, as data: five links,
each with the question, the one-line answer, the measured backing **with its
arm named**, and the screen that proves it. `<LinkBadge n={…} />` now sits under
`<PageHead>` on all eleven screens — 12 insertions, since the clinic has a
second `PageHead` on its not-ready path. `/dataset` 1 · `/markers` 2 ·
`/quantum` and `/run` 3 · `/clinic`, `/predict`, `/threshold` 4 · `/envelope`,
`/scoreboard`, `/robustness`, `/limitations` 5. The home page carries none,
because it is the chain.

`app/page.tsx` opens on "The argument, in five links". Everything that was on
it is still on it, directly below and unchanged. The lede simply stops being
"a classical model won" — honest, and the worst possible opening sentence.

**A third pre-registration falsehood turned up while doing it.** P0.2 fixed the
sentence in `docs/DEFENCE.md`; the same claim was live on two *screens* —
"Pre-registered verdict" on the home page and "Pre-registered primary
comparison" on the scoreboard — both above a **global arm switcher**, so both
were served over arms B and C. Neither matched the P5.1 scan, because the
wording is not "we pre-registered". Both branch on the arm now. Two guards were
added so neither can rot: a screen may say "pre-registered" only if it also
branches on `arm === "A"`, and every screen but the home page must render a
`LinkBadge`.

Suite **94 → 96 passing**. `npx next build` clean, 15 routes.

### P2 — the demo, and the numbers seen

The Reveal, on held-out records with real cardiologist labels:

| Who picks the 20 | How many really had something |
|---|---|
| The platform | **12** |
| Picking by age alone | 8 |
| Picking at random | 4 |

40 of the 200 on the list were abnormal. A judge ticking 20 rows from the
middle of the worklist, driven in a headless browser, found **8**.

`artifacts/cohort/ptbxl_screening.json` is 843 KB and committed: 200 held-out
recordings, patient-disjoint, each with the calibrated probability from the
fold that held that patient out, the sealed and clinical tiers, the
answer-or-decline decision, the cardiologist's superclasses, and 250 points of
lead II in mV. The route serves it in 382 KB, or **54 KB** with `traces=false`.

**The one constructed thing in it.** PTB-XL is a referral population — 58.4% of
its recordings are abnormal — and a worklist at 58% prevalence is not a
screening worklist. The cohort is drawn at **0.20**, read out of
`commitment/protocol.yaml`'s sealed `prevalence_sweep` rather than restated, so
it cannot drift from the seal. Re-weighting changes which patients are present
and no patient's probability. Both prevalences and the reason are in the file
and on the screen.

**Abstention is not doing the work.** The platform skips the 31 patients it
declines to score. Ranking them anyway gives **12** — identical, because they
sit near p = 0.5 and were never in the top 20. `test_cohort.py` asserts that
gap stays within 1: "it looks good because it refused the hard ones" is the
first thing a sharp judge reaches for, and now it has a measured answer.

**A wording overclaim, caught by reading it aloud.** The declined panel first
said these patients "do not resemble what the system was trained on". The rule
is `|2p - 1|` — distance from the decision boundary. It says the model is
unsure, not that the patient is out of distribution. Those are different
things and only the first is computed; the screen now says so explicitly.

**A screen fixed to one arm must not show an arm switcher.** `/screening` is
arm C only and `PageHead` rendered the global switcher over it, inviting a
judge to switch to arm A and see identical numbers. `PageHead` gained
`arms={false}` plus a `strapline`; the screen names its own arm.

`ml/tests/test_cohort.py` re-derives every summary in the artifact from the
patient rows beneath it — if `reveal_at_capacity` ever disagrees with the rows
it claims to count, it fails. Suite **96 → 123 passing**. All thirteen routes
driven headless: zero console errors.

### P3 — early detection, and the numbers seen

Both analyses reproduced the numbers that had been validated read-only before
any code was written — which is the point of validating them that way.

**A · recent infarction vs chronic.** 2,182 records / 1,967 patients, 259 early
vs 1,923 late, on `infarction_stadium1` — a column the pipeline has never read.

| Model | Mean AUROC | Pooled 95% CI |
|---|---|---|
| `logistic_regression` | 0.7445 | [0.707, 0.771] |
| `rbf_svm` | 0.6459 | [0.611, 0.689] |
| `quantum_svm_trained` | 0.6443 | [0.606, 0.690] |
| `quantum_svm_fixed` | 0.6443 | [0.608, 0.688] |
| `age_only` | 0.4884 | [0.428, 0.503] |

`rbf_svm` per fold: 0.686 / 0.572 / 0.609 / 0.708 / 0.654. The age control comes
back at chance with a CI straddling 0.5.

**PTB-XL's age column has a sentinel, and it matters here.** 293 records carry
`age = 300`, the dataset's code for ">89". A raw mean over that column puts the
staging groups at **75.9 and 74.0** — which reads as a real age gap and is not
one. The medians are **69 and 68**. The artifact now carries the medians, a
mean over the 89-and-under rows, the sentinel count, and a sentence saying
which to quote. Anyone who had reported the mean would have concluded, wrongly,
that the staging result was confounded.

**Logistic regression beats both SVMs at 0.7445.** Same shape as the main
comparison, where `pca12_rbf_svm` beats the quantum arm. Reported the same way,
on the screen and in the docs: the panel carries the result, not the kernel.

**B · lead time — the null.** 193 converters vs 436 stable, median lead 24 days,
54 beyond six months. Model **0.5643** [0.5151, 0.6128], which excludes chance.
Age alone **0.6754**. Fitted together the model's coefficient over age is
**[−0.055, 0.298]** — includes zero. `verdict: "explained_by_age"`. Scored from
stored predictions, so nothing was retrained.

**How the quantum arm was put on this task fairly.** The cached projections
cover only each fold's capped 4,000-row training subsample, so reusing them
would have trained the quantum arm on 836 staging rows against the panel arm's
1,355 — the gap would have been a data-volume artefact, not a kernel result.
The staging rows are instead projected fresh through
`trainable_kernel.project` at each fold's stored `c`, `gamma` and `theta`.
Nothing is refitted for the new task, which is conservative rather than tuned.
About two minutes for 2,182 records x 5 folds x 2 thetas at ~2.1 ms each.

`ml/tests/test_early_detection.py` pins the cohorts, the exclusion arithmetic
(16,187 + 3,430 + 2,182 = 21,799) and the verdict, and asserts **the age
control keeps failing** — if `age_only` ever rises above 0.55 the staging
result is age in a costume and every sentence about it has to change. Suite
**123 → 147 passing**.

---

### P4 — restructure and harden, and the numbers seen

**The nav is three modes.** Screening (do the job) · Build (make a panel) ·
Evidence (prove it). The old sidebar was the *pipeline's* order — "1 · Data"
through "12 · Limitations" — which is how we built it and not how a judge reads
it. `/predict` was not in the plan's table (it listed twelve of thirteen
screens); it is link 4 and went under Screening. `/envelope` moved from
Pipeline to Evidence. Each row carries an `L`*n* chip so the chain is visible
in the sidebar, not only on the screen.

**The warm worker: ~1,785 ms cold → ~195 ms warm, measured on this machine.**
The plan predicted 2–3 s → ~50 ms. Both ends were out, and the breakdown is why:

| | ms |
|---|---|
| cold call, end to end | ~1,785 |
| interpreter start + qiskit import + unpickling five folds | ~1,500 |
| `pd.read_csv(ptbxl_database.csv)`, 21,799 rows, **per request** | 120 |
| occlusion over 12 markers | 140 |
| the statevector simulation itself | ~10 |

The worker removes the ~1.5 s. Memoising the PTB-XL index removed another
120 ms — invisible in a one-shot script, a third of the warm request. The
remaining ~195 ms is a WFDB read and twelve re-projections for the explanation,
so **~50 ms was never available** without dropping the occlusion deltas.

`ml/src/infer_ptbxl.py --worker` takes job **directory paths** on stdin and
still writes `response.json`; stdout carries only `EGREEN_WORKER_READY` and
`OK <dir>`, with everything that prints redirected to stderr. A payload sharing
a stream with a qiskit deprecation warning is a wrong number rather than an
error. `_serve()` is reused verbatim. Rule 3 holds: still a subprocess, still
no second simulator in `backend/`.

**Hardening.** Pre-warm at boot in a thread (inline would make `uvicorn` look
hung for two minutes). Cold fallback labelled in amber on the clinic rather
than hidden. `POST /api/live/reset` and a *Restart worker* button. The frontend
already referenced zero external URLs; that is now pinned by a test.
`bash scripts/demo.sh` starts both services, waits for both, polls until warm,
and prints the URL.

**Verified in a browser.** Fourteen routes headless: zero console errors, three
modes on every page, a `LinkBadge` on all thirteen non-home screens. The clinic
cycle traced at the network level — `POST /live/reset` → badge "cold" →
`POST /live/predict` (`path: "warm"`) → `GET /live/status` (`warm: true`) →
badge "warm".

Suite **147 → 156 passing**.

### P5.4 / P5.6 / P5.7 — the docs, and the numbers seen

**The plain tier is enforced, not documented.** `docs/GLOSSARY.md` gains
thirteen terms with the sentence to say and the paraphrase to avoid.
`frontend/components/Plain.tsx` already *claimed* the glossary was its source;
`ml/tests/test_glossary_plain_tier.py` (8 tests) makes that true by normalising
both files and comparing the distinctive phrases. Negative control: changing
"a wasted follow-up" to "a needless recall" in `Plain.tsx` was caught on the
`ppv` case. The failure this prevents is a presenter contradicting the screen
behind them, live.

**`docs/criteria.md` gains an `L` column** across all 22 rows, plus two rows for
work that had none — refusal-to-answer, and detecting-earlier at `[~]`, marked
partial for one reason: **neither early-detection analysis is sealed.**

**`docs/FRONTEND.md` and `docs/ARCHITECTURE.md`** carried the eleven-screen map
and did not mention `/screening` or `/early`. Both now carry the three-mode
map, the warm-worker protocol, the demo path, and the offline guarantee with
the test that enforces it.

**`docs/DEMO_SCRIPT.md`** — six speakers, 8 minutes, per-screen wording, with
the losses volunteered in the first two minutes: third of nine, arm A only for
pre-registration, the lead-time null, no hardware run. Every number references
PITCH.md's registry.

Suite **156 → 164 passing**. Both seals re-verified. `npx tsc --noEmit` and
`npx next build` clean, 14 routes.

## Day 7 · 2026-09-07 — arm D built, then parked as future work

Arm D (TCGA breast cancer) was built end to end and scored, and then **not
shipped**. That was the decision taken this morning and it is the whole content
of the day: the arm exists, its numbers are real, and it is deliberately not
part of the pitch.

| Task | Person | What | Status | Output |
|---|---|---|---|---|
| D.1 | Lead | Arm D fetch → folds → clean → screen → QUBO → kernel → trainable → baselines → quantum SVM → bootstrap → significance | Done | `ml/src/*_brca.py`, `artifacts/results/metrics_brca.json` |
| D.2 | Lead | Measure every candidate BRCA label against the arm A audit's own criteria | Done | `ml/src/audit_brca_labels.py`, `docs/brca_label_audit.md` |
| D.3 | Lead | **Decision: park arm D as future work** rather than ship it on a circular label | Done | this section |
| D.4 | Lead | De-list arm D from the served arms so nothing unchecked reaches a screen | Done | `backend/app/artifacts.py` |
| D.5 | Lead | Make `docs/verdict.md` state arm D's status where its numbers are | Done | `ml/src/significance.py`, `docs/verdict.md` |

### The decision, and why it went this way

`ml/src/audit_brca_labels.py` measured five candidate labels. Only one clears
all four of the criteria the arm A audit itself asks:

| Label | Ground truth from | 12-marker AUROC | spread | best 1 gene | verdict |
|---|---|---|---|---|---|
| PAM50 LumA/LumB | expression classifier | 0.8981–0.9268 | 0.0288 | 0.9075 | **label computed from the features** |
| histology ductal/lobular | pathologist | 0.9365–0.9520 | 0.0155 | 0.9064 | **usable** |
| HER2 | IHC / FISH | 0.9183–0.9465 | 0.0281 | 0.9383 | one gene matches the panel |
| ER | IHC | 0.9430–0.9574 | 0.0144 | 0.9611 | one gene **beats** the panel |
| stage I/II vs III/IV | pathology | 0.5204–0.5582 | 0.0379 | 0.6032 | near chance at 12 markers |

Arm D as built carries **PAM50 Luminal A vs B, which is the circular one**.
PAM50 calls are produced by an expression classifier, so predicting them from
expression means the "ground truth" is an algorithm reading the same numbers
the model reads. That is *not* train/test leakage — the folds are
patient-grouped, 0 patients span a split, and the permutation control passes
(real 0.8216 → permuted 0.4958) — but it will not survive **"your label comes
from your features"**, which is exactly the question this project is built to
pre-empt.

Two defensible paths existed: keep PAM50 and declare it a **panel-compression**
benchmark ("can 12 genes reproduce a 50-gene clinical call?"), or switch to
ductal-vs-lobular, the only fully defensible label, at the cost of a ~25 minute
re-run of thirteen stages.

**Neither was taken. Arm D is parked as a future perspective**, and the seven
days remaining go to the three arms that are finished. This is a scope
decision, not a verdict on the arm — the code, the artifacts and the audit all
stay in the repo, and `docs/brca_label_audit.md` records the open choice for
whoever picks it up.

### Parking an arm is work, not a no-op

An arm that is built but not endorsed is more dangerous than one that does not
exist, because it is reachable. Arm D was registered in
`backend/app/artifacts.py`'s `ARMS`, and every screen carries a **global arm
switcher** — so a judge could have clicked to arm D and seen numbers with no
`commitment_addendum/` entry, no data card, and **no row in PITCH.md's
registry**, meaning no claims test was checking them. That is the same shape as
the arm B sealed-rule gap caught on Day 6b, and the tier-inversion bug before
it: a claim scoped to some arms, served over all of them.

So parking was done properly:

- Arm D's entry is removed from `ARMS` and kept in the file as a commented
  `ARM_D_PARKED` block, with the four conditions for re-enabling it written
  next to it. `/api/arms` now serves A, B, C; every arm-keyed route returns the
  existing `bad_arm` response for D. The frontend takes its arm list from that
  route, so the switcher de-lists it with no frontend change.
- `ml/src/significance.py` gained an `ARM_CAVEATS` table, and arm D's caveat is
  printed **directly under its heading in `docs/verdict.md`**, above its
  numbers. A caveat in a different file is a caveat the reader does not see.
- The pre-registration paragraph in `verdict.md` said "arms B and C" were
  recorded post-hoc. Arm D is in **neither** file, and now says so.
- `vqc.py:149`, `shap_panel.py:76` and `scaling.py:68` still raise
  `unknown arm 'D'`. Left as they are, on purpose: they raise only when asked
  for arm D, and nothing asks. Arm B has no VQC either and that is stated, not
  hidden.

### Numbers actually seen

Arm D as built (PAM50), reproduced from `artifacts/results/metrics_brca.json`
by re-running `significance.py` today. **These are recorded here as a working
log and are not quotable** — they have no registry row.

| Stage | Result |
|---|---|
| data | 613 samples / 613 patients / 20,530 genes |
| folds | 5, patient-grouped, **0 leakage**; the A/B/C manifests reproduced unchanged |
| clean | 19,874–19,974 genes kept, 0 imputed, 0 blanks |
| screen | 300 per fold, cross-fold overlap 254–271 |
| QUBO | shared failure 0.243–0.280 vs 0.568–0.659 naive — **~2.4x**, second only to arm A |
| kernel | 613 evaluations per fold in 1.3 s, no concentration, 24/36 active dims |
| trainable | alignment **+0.0063**, roughly 60x arm C's ~1e-4 |
| baselines | rf 0.9662 · pca12 0.9624 · linear 0.9619 · logreg 0.9612 · rbf 0.9606 · dummy 0.4582 |
| quantum | fixed **0.8248** → trained **0.9626** (+0.138 — the first arm where training the circuit does real work) |
| sealed rule | **+0.0020 [−0.0003, 0.0045] → no significant difference.** Quantum ranks **2 of 8**; `random_forest` leads by +0.0036 |
| leakage | real 0.8216 → permuted 0.4958, **PASS** |

The sealed rule across all four arms, for the record:

| Arm | Δ (quantum_svm_trained − rbf_svm) | Outcome | Rank |
|---|---|---|---|
| A gene | +0.0000 [0.0000, 0.0000] | null (saturated) | tied at 1.000 |
| B voice | +0.0077 [0.0041, 0.0115] | **fires** | 4 of 8 |
| C ECG | +0.0030 [0.0022, 0.0037] | **fires** | 3 of 9 |
| D gene (parked) | +0.0020 [−0.0003, 0.0045] | null | 2 of 8 |

On B and C the best classical model beats the quantum arm with an interval
that **excludes zero**. A sealed result is never quoted without its ranking;
three tests enforce it.

### Verification after the change

| Check | Result |
|---|---|
| `pytest ml/tests -q` | **170 passed** (was 174) |
| `seal.py --verify` | intact, `8735533a…`, sealed 2026-09-02 |
| `seal.py --addendum --verify` | intact, `4341cf0a…`, recorded 2026-09-06 |
| `npx tsc --noEmit` | clean |
| served arms | `['A', 'B', 'C']` |

**The four tests that disappeared are the point, not a regression.** They are
`test_tier_orientation.py`'s four `@parametrize("arm", sorted(ARMS))` cases for
arm D; de-listing the arm de-parameterises them. Coverage on the served arms is
unchanged, and arm D's orientation stays pinned in `ml/src/common.py`, because
`test_ml_and_backend_agree_on_orientation` compares the two **class-name sets**
rather than the arm keys. Checked by collecting the suite before and after and
diffing the test ids, not by trusting the count.


## Day 7b · 2026-09-07 — the teammate notebook, and four defects inside it

The notebook was the outstanding deliverable: a plain-language walk through the
whole project so five members with limited coding experience can prepare for the
pitch. A 62-cell notebook already existed and was committed **with its outputs
stored**. Reading it against the current repo found four defects, all committed,
and three of them the same bug wearing different clothes.

| Task | Person | What | Status | Output |
|---|---|---|---|---|
| N.1 | Lead | Extend the claims scan to `.ipynb` — the notebook was an unscanned claims surface | Done | `ml/tests/test_claims_consistency.py` |
| N.2 | Lead | Fix the six live instances of the retired `~400x` claim | Done | `notebooks/egreen_quanta.ipynb` |
| N.3 | Lead | Scope every pre-registration sentence to arm A | Done | notebook cells 32, 36, 61 |
| N.4 | Lead | Sealed verdict: fix the key bug, add arm B | Done | notebook cells 36, 37 |
| N.5 | Lead | Fix the fold table printing 0/0/0 for every arm | Done | notebook cell 14 |
| N.6 | Lead | Correct "arm B has no model scored"; widen the rule that missed it | Done | notebook, `test_claims_consistency.py`, `PROGRESS.md` |
| N.7 | Lead | Add the five-link chain, the arm A audit, early detection incl. the null, arm D's parked status | Done | 4 new cells |
| N.8 | Lead | Guard the notebook's stored outputs against the artifacts | Done | `ml/tests/test_notebook_outputs.py` |

### The notebook was a claims surface nobody was scanning

`ml/tests/test_claims_consistency.py` scanned `.md`, `.py`, `.ts` and `.tsx`.
It did not scan `.ipynb` — so the one document **five teammates rehearse from**
was outside the mechanism entirely. Adding `.ipynb` to `SCANNED_SUFFIXES` (with
a `_readable()` that flattens cell sources, because raw notebook JSON is one
enormous line and paragraph-level exemptions collapse on it) immediately found
**eight live retired claims**.

This is the `~400x` lesson a second time. That claim was swept out of four docs
by grepping the docs, and came back because `quantum_kernel.py` and
`quantum/page.tsx` said it in prose. The fix then was "a claim in code comments
and UI copy is still a claim". The fix now is the same sentence with one more
clause: **and so is a claim in a notebook.**

### Defect 1 — the sealed verdict cell printed nothing, and had been committed

Section 9 is the credibility argument. Its output, in the committed notebook,
was:

```
ARM A -- quantum_svm_trained minus rbf_svm
  NOT COMPUTABLE: unknown

ARM C -- quantum_svm_trained minus rbf_svm
  NOT COMPUTABLE: unknown
```

The cell read `pc.get("delta")`. The artifact key is **`delta_auroc`**. So a key
mismatch was rendered as "this stage was never run" — a plausible, wrong, and
*reassuring* message, in the one cell the entire project rests on. `.get("reason",
"unknown")` supplied the "unknown".

**This is the failure this project forbids by name**: never silently substitute
a default; a placeholder that looks real is worse than a blank. The cell now
branches on the artifact's own `computed` flag and indexes required keys
directly, so a rename raises instead of printing an excuse.

### Defect 2 — the fold table showed every split as zero

Section 3's table printed `train 0, calib 0, test 0` for all three arms. Same
shape: it read `train` / `calibration` / `test` with `.get(..., 0)`, and the
manifest keys are **`train_ids` / `calib_ids` / `test_ids`**. A zero reads as
data. Now 480/160/161, 453/150/153 and 13,077/4,366/4,356, with a `KeyError` if
the keys move.

### Defect 3 — the sealed rule was reported on one arm when it fires on two

The verdict loop ran over arms A and C. **The rule fires on arm B**
(+0.0077 [0.0041, 0.0115], quantum 4 of 8). This is the third occurrence of the
exact shape caught on Day 6b and in P1.3: a claim scoped to one arm, served
where the reader can see all of them.

### Defect 4 — "Arm B has no model scored"

Still in the notebook, a day after arm B was scored — and, it turned out, still
in `PROGRESS.md`'s open-risk list too. The `arm_b_unscored` rule existed and
matched neither phrasing. **The rule was widened to match the claim rather than
one wording of it**, and it then caught `PROGRESS.md:363` on its own.

Note what was *not* done: the correction paragraph in the notebook quotes the
retired sentence in order to retire it, and tripped the widened rule. It was
reworded to use "previously" — a negation marker the scanner already recognises
— rather than adding an exemption. Same precedent as the `DEMO_SCRIPT.md`
negation-lookbehind fix: **weakening a rule to accommodate the person who hit
it is how the rule stops working.**

### What was added

- **The five links** (new section A\*). The notebook had no mention of the chain
  at all — it predates the presentation rebuild — and the chain is the argument.
  Includes the 30-second script, the say/never-say table, and an explicit note
  that **AUROC is a ranking, not an accuracy**, because that is the sentence
  most likely to be said wrong under pressure.
- **The arm A audit**, as a live cell reading `arm_a_audit.json`: 0 duplicate
  rows, max patient correlation 0.8112, 3 of 20,531 genes reaching 0.99 alone,
  and all fifteen tasks the dataset can pose with the hardest at 0.9982. Arm A
  is presented as a **declared saturation control**, not apologised for.
- **Early detection, both halves** (new section 14b): the staging result at
  0.6459 with its age control at **0.4884 — chance** — and the lead-time
  **null**, where age alone (0.6754) beats the model (0.5643) and the model's
  coefficient over age includes zero. `sealed: false` is printed first.
- **Arm D's parked status**, stated in the arms section: built, not served,
  label is circular, do not put it on a slide.

### The guard — `ml/tests/test_notebook_outputs.py`, 8 tests

The defect was that **broken output was committed**, so the tests read the
stored outputs rather than executing the notebook: every code cell executed, no
stored errors, no "NOT COMPUTABLE", each arm's printed sealed delta equal to the
one in `metrics_*.json`, all three arms present in the verdict section, and no
zero in the fold table.

**Negative-controlled against the previously-committed notebook: 6 of the 8
fail**, catching all three silent-default defects. The other two were controlled
by injecting an unexecuted cell and a stored traceback; both fire.

This makes the notebook a **stale-artifact surface with a test on it**, which is
the fourth time this repo has needed one and the first time the notebook has
had it.

### Numbers actually seen

The notebook now executes end to end in ~5 s and every cell's output is stored.

| Cell | Was | Now |
|---|---|---|
| sealed verdict, arm A | `NOT COMPUTABLE: unknown` | +0.0000 [+0.0000, +0.0000] `no_significant_difference` |
| sealed verdict, arm B | *arm absent* | +0.0077 [+0.0041, +0.0115] `quantum_advantage` |
| sealed verdict, arm C | `NOT COMPUTABLE: unknown` | +0.0030 [+0.0022, +0.0037] `quantum_advantage` |
| ranking, arm B | *absent* | quantum 4 of 8; `random_forest` +0.0345, 4.5x the margin |
| ranking, arm C | 3 of 9, no ratio | quantum 3 of 9; `pca12_rbf_svm` +0.0225, 7.5x the margin |
| fold table A / B / C | 0/0/0 for all three | 480/160/161 · 453/150/153 · 13,077/4,366/4,356 |

### Verification

| Check | Result |
|---|---|
| `pytest ml/tests -q` | **178 passed** (170 + 8 notebook guards) |
| `seal.py --verify` | intact, `8735533a…` |
| `seal.py --addendum --verify` | intact, `4341cf0a…` |
| `npx tsc --noEmit` | clean |
| `npx next build` | clean, 14 routes |
| notebook execution | end to end, no errors, outputs stored |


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
| Arm C's "Risk tier: High" meant "healthy" | Positive class on `norm_vs_rest` is `NORM`. Sealed tiers are cuts on P(positive), so `high` is the high-confidence-HEALTHY band — measured 74% healthy. The screen labelled it "Risk tier". Correct on arm A, which is why nobody caught it | Declare orientation once in `backend/app/artifacts.py`, serve it on `/api/results`, `/api/predictions`, `/api/calibration`, and report `sealed_tier` and `clinical_tier` separately. Pinned by `ml/tests/test_tier_orientation.py` |
| `quantum_svm_trained` missing from `calibration.json` on arm C | **Not** a bug in `calibrate.py` — its `ARMS` table always listed all three arms. The artifact was stale, written before the model landed | Re-run `python ml/src/calibrate.py`. When an artifact looks like it has a code bug, check its timestamp first |
| Arm B absent from `robustness.json` | Same cause: stale artifact, never re-run after arm B landed | Re-run `python ml/src/robustness.py`. Arm B's permuted AUROC is 0.4260 — it passes |
| Adding a file to `commitment/` would break the arm A seal | `seal.py` globs `COMMITMENT.rglob("*")`, so the hash covers the whole directory | Put the arms addendum in `commitment_addendum/` with its own hash and a `--addendum` flag. Never widen `protocol_hash()` |
| Rebuilt `SVC` from plain arrays gave a decision function off by 5.72 | sklearn stores `support_vectors_` as `(0, 0)` for `kernel="precomputed"`; there is nothing for `support_` to index | Use joblib and pin the sklearn version. Write the fitted arrays alongside as an audit copy so the bundle is still readable |
| Hand port of libsvm probability was 4.7e-3 off | `SVC.predict_proba` is not `sigmoid(A·decision_function + B)` — libsvm runs `sigmoid_predict` then `multiclass_probability`, and `predict_proba` is not even a pure function of `decision_function` | Do not re-derive library arithmetic. Round-trip the estimator and assert `== 0.0` against the stored artifact |
| `TypeError: unsupported operand type(s) for /: 'str' and 'str'` in `infer_ptbxl.py` | `ptbxl_features._find_raw()` returns a `str`, not a `Path`; `os.path.join` is used throughout that module | Use `pf.RAW` / `pf.DB` as given rather than assuming a `Path` |
| A raw mean over PTB-XL's `age` column invents an age gap | 293 records code age as **300**, the dataset's sentinel for ">89". The staging groups' raw means are 75.9 and 74.0, which reads as confounding; the medians are 69 and 68 | Clip at 90 before any model sees it, and report the median, a sentinel-excluded mean and the sentinel count together. Never average a column with a sentinel in it without checking for one first |
| `abstention.json` was missing `quantum_svm_trained` on arm C | The third stale artifact of exactly this shape, after `calibration.json` (arm C) and `robustness.json` (arm B). `abstain.py` iterates the models in `metrics_ptbxl.json` and always would have picked it up — the artifact simply predated the model | Re-run `ml/src/abstain.py`: 86.0% coverage at the sealed 90% target. `test_claims_consistency.py` now asserts every model in `metrics_*.json` reached `calibration.json` and `abstention.json` on every arm, so the fourth one fails a test instead of reaching a slide |
| A retired claim came back in two files after the sweep that removed it | `~400x` was swept out of four docs by grepping the docs. `ml/src/quantum_kernel.py` and `frontend/app/quantum/page.tsx` said "roughly 400× slower" in prose and were never scanned | `ml/tests/test_claims_consistency.py` scans `.md`, `.py`, `.ts` and `.tsx` alike. A claim that lives in code comments and UI copy is still a claim |
| The retired-claim scan flagged `CLAUDE.md` and `docs/DEFENCE.md` for claims they were explicitly denying | A line-level scan cannot see that the next sentence retires the claim, and `## 4. "Did you run on real quantum hardware?"` is a question, not an assertion | Scan paragraphs, not lines, and exempt a block containing a negation. Per-rule `unless` phrases cover the rest (`did you run`, and `arm a` for the pre-registration rule) |
| `test_positive_rate_rises_with_the_sealed_tier` failed on arm A, then arm B | First version asserted the argmax tier; arm A's saturated task ties `medium` and `high` at 1.0. Second version asserted strict monotonicity; arm B's `pca12_rbf_svm` has **4 patients** in its low tier, 2 positive, reading 0.50 against 0.36 | Assert non-decreasing, and only over bands with `n >= 30`. Both failures were the test being wrong, not the data |
| `scripts/demo.sh` printed its full "everything is up" banner while both processes it started were dead | Servers from an earlier session held 8000 and 3000, so `uvicorn` failed to bind and exited — and the readiness poll succeeded against the **old** server, which did not have the routes being demoed. Ctrl-C would have stopped nothing | Refuse to start when either port is in use, and print the `lsof` row. Same family as the stale artifacts: the check passed against something that was not the thing under test |
| The claims scan flagged `docs/DEMO_SCRIPT.md` for saying "we have **not** run on real quantum hardware" | The `hardware_run_happened` pattern matched the verb phrase and could not see the negation. That sentence is the one we *want* said | A negation lookbehind in the pattern, not an `unless` exemption — flagging a correct sentence is how a rule gets weakened by whoever hits it next. Negative control re-run: the positive claim is still caught |
| A warm worker is a cache over a clinical number, and a cache is where answers quietly start to differ | Nothing broke, but reusing the `Bundle`, the circuit object and the readout operators across requests is exactly the shape that yields a stale or mutated array | `ml/tests/test_warm_worker.py` asserts warm and cold payloads are identical field for field, and that a record re-scored after other records gives the same answer. Speed is asserted only as "materially faster than cold" — a millisecond threshold would fail on a loaded laptop and teach everyone to skip the file |
| `worker.up_seconds` read 11248.4 once on a freshly booted API | Not reproduced. Three clean boots gave 1.0 / 3.1 / 5.1, incrementing correctly | Recorded rather than explained away. Cosmetic — the field is displayed, never used in a decision. This repo has been wrong three times about something that "looked like a bug" |
| The sealed rule fires on arm B as well as arm C, and only arm C was written down | `docs/verdict.md` reported arm B correctly, but PITCH.md's registry, `DEMO_SCRIPT.md` and the quantum-leads guard all scoped to arm C. Every screen carries a **global arm switcher**, so a judge clicking to arm B would see a second sealed pass with no prepared sentence behind it — the same shape as the "Pre-registered verdict" bug from P1.3 | Four registry rows, a second prepared answer, an arm-switcher warning on the scoreboard beat, and three guards: the quantum-leads test parameterised over all three arms, a test binding a `quantum_advantage` verdict to a classical model still leading with an interval excluding zero, and a test failing the build if a sealed pass has no registry row. All three negative-controlled |
| Comparing test collection before/after a change by `git stash`-ing one file reverted **further than intended** | `backend/app/artifacts.py` already had uncommitted changes from earlier sessions, so the stash rolled back to `HEAD`, not to the start of the session. The diff showed all 15 `test_tier_orientation.py` tests appearing, which is nonsense | Copy the file to the scratchpad and edit the copy, or diff against an explicit known revision. `git stash` on a dirty file is not an undo of *your* edit. No harm done — the stash popped cleanly and the working tree was re-verified — but the conclusion drawn from it was wrong and had to be re-derived |
| Arm D was fully built, scored and **registered in the served `ARMS`** with no addendum entry, no data card and no PITCH.md registry row | Nothing had broken yet; the arm simply had not been finished. But every screen has a global arm switcher, so a reachable arm with no registry row is a set of numbers no claims test is checking — the arm B sealed-rule gap and the tier inversion are both this same shape | De-list it from `ARMS` (kept as a commented `ARM_D_PARKED` block with its re-enable conditions), and print its caveat directly under its heading in `docs/verdict.md` via a new `ARM_CAVEATS` table in `significance.py`. **A built arm is not a shipped arm**, and the gap between the two is where this repo's defects live |
| The notebook's sealed-verdict cell printed `NOT COMPUTABLE: unknown` for every arm — **committed** | It read `pc.get("delta")`; the artifact key is `delta_auroc`. `.get("reason", "unknown")` then supplied the excuse. A **key mismatch was rendered as a missing artifact**, in Section 9, the cell the whole credibility argument rests on. This is precisely the silent substitution the project forbids: a placeholder that looks real is worse than a blank | Branch on the artifact's own `computed` flag; index required keys directly so a rename raises. `ml/tests/test_notebook_outputs.py` asserts the string "NOT COMPUTABLE" never appears in stored output, and that each arm's printed delta equals `metrics_*.json` |
| The notebook's fold table printed train/calib/test as **0 for every arm** | Same shape: `.get("train", 0)` against a manifest whose keys are `train_ids` / `calib_ids` / `test_ids`. A zero reads as data, not as a bug | Index the real keys and raise on absence. A guard asserts no split size in that table is zero |
| The notebook ran the sealed comparison over arms **A and C only** | The rule fires on arm B too. Third occurrence of the Day 6b shape — a claim scoped to one arm, served where the reader sees all of them | Loop over all three arms; a guard asserts all three appear in the verdict section |
| `~400x` was live in **six** places in the notebook, and "Arm B has no model scored" in one | `test_claims_consistency.py` scanned `.md`, `.py`, `.ts`, `.tsx` — **not `.ipynb`**. The single document five teammates rehearse from was outside the mechanism. The `~400x` sweep had grepped the docs; the notebook was never in scope | Add `.ipynb` to `SCANNED_SUFFIXES` with a `_readable()` that flattens cell sources first — raw notebook JSON is one long line, which collapses the paragraph-level negation exemptions. Eight retired claims surfaced immediately |
| The widened `arm_b_unscored` rule then flagged **`PROGRESS.md:363`** and my own correction paragraph | The stale PROGRESS.md item was real and is now closed. The correction paragraph quotes the retired sentence in order to retire it | Reword the paragraph to use "previously", a negation marker the scanner already recognises, rather than adding an exemption. Same precedent as the `DEMO_SCRIPT.md` lookbehind: weakening a rule for whoever trips it is how the rule stops working |

## Day 7c · 2026-09-07 — the clinical workup application

The platform proved a method across fourteen research screens. It could not
answer *"what would this look like in a clinic?"* — the question judges
actually feel. So: a **separate application** (`clinical/`, port 3001) against
the same FastAPI backend, four new condition heads on the kernel that was
already paid for, and a measured escalation ladder that replaces the
test-ordering feature this data cannot support honestly.

| Task | Person | What | Status | Output |
|---|---|---|---|---|
| C.1 | Lead | CORS for :3001; `clinical/` Next app scaffold, theme, copied API client | Done | `backend/app/main.py`, `clinical/` |
| C.2 | Lead | `POST /api/live/predict/upload` — wires the existing unrouted `predict_by_path` | Done | `backend/app/live.py`, `main.py` |
| C.3 | Lead | Four condition heads (MI, STTC, CD, HYP) on the cached Gram, both exact guards | Done | `ml/src/condition_heads_ptbxl.py`, `artifacts/results/condition_heads.json` |
| C.4 | Lead | Extend the inference bundle with the heads + per-condition calibrators | Done | `ml/src/export_inference.py`, `artifacts/inference/` |
| C.5 | Lead | `conditions` block in live inference — one kernel row, five answers | Done | `ml/src/infer_ptbxl.py` |
| C.6 | Lead | The escalation ladder, replayed retrospectively, with its null | Done | `ml/src/escalation_ladder.py`, `artifacts/results/escalation.json` |
| C.7 | Lead | `/api/clinical/{conditions,escalation,workup,stream,batch}` | Done | `backend/app/clinical.py`, `main.py` |

### Guard A earned its place on its first run

`condition_heads_ptbxl.py` rebuilds the NORM label through manifest order → the
4,000-row training subsample → the Gram rows, and demands **0** mismatches on
all three splits of all five folds before it will fit anything. Pointed at the
multi-hot `NORM` column, it reported **1,303 mismatches and stopped**.

The cause is a genuine trap. `artifacts/clean/ptbxl/labels.csv` carries **two
NORM columns and they are not the same column**:

* `NORM` (multi-hot) is 1 whenever NORM is present, **including alongside
  another superclass**;
* `label_norm_vs_rest` is 1 only when NORM is the recording's **only**
  superclass.

They disagree on **445 of 21,799 records**. `label_norm_vs_rest` is the sealed
arm C task — the column `clean_ptbxl.py` stored and `quantum_svm_ptbxl.py`
fitted — so the NORM head uses it. Had the guard not been written first, four
heads would have trained beside a NORM head measuring a subtly different task,
and every number would have looked entirely plausible.

Guard B then refits the NORM head and reproduces
`ptbxl_preds_quantum_svm_trained.npz` at **exactly 0.0**, which is what lets us
say the heads *are* the measured pipeline. The four new heads differ from it in
exactly one argument: the label column.

### The five heads, measured

Zero new circuit evaluations — a Gram matrix is a function of the features and
the circuit, not of the labels.

| Head | AUROC | 95% CI | Prevalence | Best classical | `dummy` |
|---|---|---|---|---|---|
| NORM (sealed) | 0.8089 | [0.8033, 0.8146] | 0.416 | `pca12_rbf_svm` 0.8314 | 0.5016 |
| CD | 0.7980 | [0.7900, 0.8053] | 0.225 | `pca12_rbf_svm` 0.8066 | 0.4975 |
| MI | 0.7449 | [0.7364, 0.7526] | 0.251 | `pca12_rbf_svm` 0.7735 | 0.5039 |
| HYP | 0.7314 | [0.7190, 0.7442] | 0.122 | `pca12_rbf_svm` 0.8058 | 0.5022 |
| STTC | 0.6798 | [0.6711, 0.6886] | 0.240 | `pca12_rbf_svm` 0.7251 | 0.5035 |

The NORM row is 0.8089 because it **is** `quantum_svm_trained` — guard B forces
that identity rather than hoping for it.

Two things ship with these numbers or they do not ship at all. **STTC is the
weakest head at 0.6798**, and it is labelled as such on the gauge itself.
**`pca12_rbf_svm` beats the quantum head on all five conditions**, which is the
same finding the scoreboard already carries on the sealed comparison, restated
per condition rather than quietly dropped. The plan expected HYP to be weakest
(it has the fewest positives, ~489 per fold); the measurement says STTC. Both
facts are in the payload.

The heads are **independent one-vs-rest** — 5,144 of 21,799 records carry more
than one superclass, and the 411 carrying none are kept as a negative for all
five rather than dropped. The five probabilities **do not sum to 1**, and the
artifact, the bundle and the API payload all say so.

### The escalation ladder, and the null it volunteers

Per-patient test ordering was rejected, on the record. All 120 markers come out
of the same ten-second recording, so "we recommend also measuring `V4_min`"
would be recommending a number computed forty milliseconds ago; and the three
arms are disjoint cohorts, so no patient here has ever had two modalities
measured. What ships instead is a ladder over models that already exist, with
the rule read from the **sealed** abstention thresholds rather than chosen.

| Rung | Model | Resolved | Accuracy |
|---|---|---|---|
| 1 · screen | `rbf_svm`, 12 QUBO markers | 82.5% | 0.7753 |
| 2 · full model | `quantum_svm_trained` | 4.7% | 0.5665 |
| 3 · clinician | human over-read | 12.8% | (model would have scored 0.5434) |

**The null, volunteered rather than extracted.** On the 17,978 recordings the
cheap screen resolved, the full quantum model scores **0.7751** against the
screen's **0.7753**. The ladder buys **latency, not accuracy** — and that is
the headline sentence for this stage.

### The out-of-distribution rule was wrong until it was measured

The planned live escalation condition was "any marker was clipped to the
training range". Counting it first: **58.0% of held-out recordings have at
least one clipped feature**, because the clip bounds *are* the 1st and 99th
training percentiles and 121 features are checked against them. That rule would
have sent most of a cohort to a cardiologist and made every fraction above
meaningless — and the first live workup we ran did exactly that, escalating a
confidently-screened recording to rung 3 over 3 clipped features.

Replaced with a threshold on the **count**, fitted on **training rows only** at
the 99th percentile (19 features) and applied unchanged to test: **1.0%** of
test recordings are flagged, taking rung 3 from 12.8% to 13.8%. The artifact
reports both, and `why_not_any_clipping` records the 58% so nobody reinstates
the simpler rule.

This also corrects the plan on a point of fact: the plan assumed the OOD flag
could not be replayed retrospectively. It can be, from `features.csv` and the
stored clip bounds — so the replay now brackets the live system rather than
being an unquantified lower bound. Only the **fold spread** is genuinely
live-only, because every stored record was scored by the one fold that held it
out.

### Live inference: one simulation, five answers

`infer_ptbxl.py` now computes the kernel row **once** per fold and hands it to
the sealed NORM model and all four heads. Measured on a held-out record:

| Stage | ms |
|---|---|
| read the 12-lead waveform | 1.5 |
| extract 120 markers | 0.6 |
| **quantum kernel + all five heads** | **8.5** |
| calibrate and decide | 1.4 |
| per-marker occlusion (12 more simulations) | ~100–155 |

Those timings are measured wall clock inside the inference process and are what
`/api/clinical/stream` emits — a progress display with real numbers on it
rather than an animation. Backward compatibility held: `p_norm`/`p_abnormal`
are untouched, heads load only **if present**, and a bundle without them scores
exactly as before.

### Backend

Five new routes, all HTTP 200 with `{"ready": false, "needs": "<command>"}`
when an artifact is missing, and all reaching inference by **subprocess** —
rule 3 holds, nothing imports `ml/src`, nothing fits anything.

`POST /api/clinical/workup` returns the prediction, the five conditions, the
ladder rung with the sealed thresholds that decided it, and the intake echoed
back with `"scored": false` welded to **every** field server-side. That flag is
structural: a future UI cannot forget it.

**The upload route was asserting something it had not checked.** The first
version returned `"known_to_ptbxl": false` unconditionally — but PTB-XL records
are named `<ecg_id>_lr`, so a teammate demonstrating the feature will very
often upload a recording that *is* in the dataset, and it would have been
scored by the four folds that **trained** on it. It now passes a numeric
basename through as a candidate `ecg_id` and lets the inference process route
it; a coincidental match on a genuinely new recording is harmless, because any
single fold is valid for a record no fold has seen.

### Verification

| Check | Result |
|---|---|
| `pytest ml/tests -q` | **178 passed** |
| `seal.py --verify` | intact, `8735533a…` |
| `seal.py --addendum --verify` | intact, `4341cf0a…` |
| `export_inference.py` guards | `clean 0.0`, every model `0.0`, `heads 0`, all five folds |
| `condition_heads_ptbxl.py` guards | 0 alignment mismatches, reproduction `0.0` |
| live routes, end to end | workup, SSE, batch and upload all exercised against a running API |

The bundle is now **9.4 MB** (was 8.4 MB): four extra heads per fold plus four
calibrators. It was re-exported once, verified, and left alone.

---

## Day 7d · 2026-09-07 — the plain-language layer

| Day | Slot | Person | Task | Status | Output |
|---|---|---|---|---|---|
| 7 | d | Pranika | Plain-language layer for both frontends | done | `backend/app/plain.py`, `clinical/components/Headline.tsx`, `clinical/components/Signals.tsx` |
| 7 | d | Pranika | Pin the marker vocabulary to the extractor | done | `ml/tests/test_plain_marker_vocabulary.py` |
| 7 | d | Pranika | Ship the seven numberless plain-tier sentences | done | `frontend/components/Plain.tsx` |

### The problem

A judge with no ML background reads `V1_bp_lo` and `0.374` as noise. The
platform had a rehearsed plain tier in `docs/GLOSSARY.md`, but only **six of
its thirteen sentences** could be rendered, and the per-marker explanation on
both live screens was a raw feature code next to a bar.

### What was built

**One vocabulary, in the backend.** `backend/app/plain.py` is welded onto every
live payload at `live._run`, the single chokepoint both `/api/live/*` and
`/api/clinical/*` pass through. Two apps render a workup — `frontend/` on :3000
and `clinical/` on :3001 — and they are separate npm packages, so a vocabulary
written in a component cannot be shared. Two copies of a sentence drift; this
repo has already lost four claims that way.

It ships two things: a plain name for each of the 120 markers (12 leads x 10
statistics, transcribed from `ml/src/ptbxl_features.py`), and a three-line
headline — verdict, why, what happens next — derived from `decision` and
`clinical_tier` only.

**Three layers, not one number.** The clinical findings screen now opens with
the sentence, then the top three markers that moved the result, then the
numbers. Nothing is hidden behind a toggle.

### What was deliberately NOT built

The proposal that prompted this work asked for several things that would have
asserted claims this project measured and did not find. Each is now blocked by
a test, not just by a decision:

| Asked for | Why refused |
|---|---|
| "Early signs consistent with X — follow up within N days" | The lead-time experiment is a **null**: model 0.5643, age alone 0.6754, increment CI [−0.055, 0.298] includes zero |
| "Traditional detection catches this at stage 3, we catch it at stage 1" | That comparison was never run. No artifact behind it |
| Plain names like "irregular heartbeat rhythm" | A clinical reading of a summary statistic. `III_std` is how much the trace swings; no artifact maps it to a rhythm finding |
| Drop the probability, show only the tier | Removing the number is exactly how `sealed_tier` and `clinical_tier` stopped being reconcilable with `calibration.json` — the Day 6 bug |
| Call the occlusion deltas SHAP | They are occlusion, not additive, and do not sum to the prediction |
| A red alarm state | `Ui.tsx` rejected this deliberately: the model does not diagnose, and a palette that shouts makes a claim the numbers do not support |
| "Our detection engine" for the quantum part | Hiding the quantum component is the opposite of the honest framing in link 2 |

`test_plain_marker_vocabulary.py` checks the shipped sentences — not the file
text, which legitimately names the forbidden shapes in order to forbid them —
against a list of banned phrases, and allows "diagnosis" only in negated form.

### A bug this caught

`test_warm_worker.py::test_warm_and_cold_agree_field_for_field` failed on the
first full run. Its `_cold` helper calls `live._run_cold` directly, bypassing
`live._run` — where the plain layer is attached. In production **both** paths
go through `_run` (cold is the fallback branch inside it), so the helper was
comparing a raw inference payload against a served one. Fixed in the helper,
which now re-applies the same step, so the comparison stays field-for-field
across all the new fields too.

### Numbers actually seen

- `ecg_id 13`: P(abnormal) 0.3205, `answer`, headline "This recording looks
  like the normal ones." Top mover Lead III trace swing at +3.8 pts.
- `ecg_id 1`: P(abnormal) 0.3740, `low_concern` on a `high` sealed tier — the
  inversion the headline now states in words rather than leaving to be read
  off two tier names.

### Verification

| Check | Result |
|---|---|
| `pytest ml/tests -q` | **190 → 210 passed** |
| `npx tsc --noEmit`, both apps | clean |
| `npx next build`, both apps | clean |
| Live payload, `/api/clinical/workup` | headline and plain marker names present |

### Day 7d (cont.) — the notes stripped for the judge-facing demo

All 11 `<Note>` blocks are gone from the clinical app, plus the explanatory
paragraphs in Findings and Next step. ~2,800 characters of copy removed across
`clinical/app/page.tsx`, `Signals.tsx`, `Headline.tsx` and
`frontend/app/clinic/page.tsx`.

Four things survived as short labels rather than paragraphs, because deleting
them changes what the screen asserts rather than how much it says:

| Kept as | Was |
|---|---|
| `Disclaimer` bar, unchanged | It is the only remaining statement that this is not a diagnostic device and not a claim of detection sooner than a clinician. It is pinned, visible without scrolling, and it now carries alone what six cards used to repeat |
| "occlusion, not SHAP — not additive" (11 words, on the Signals heading) | A six-line paragraph |
| "percentile — unusual, not abnormal" (on the marker heading) | A three-line Note |
| The simulator disclosure in the quantum card | unchanged — it is served, not hard-coded |

**Removed on request, and worth knowing before the room:** the amber "result we
volunteer before anyone asks" card carrying `the_null.statement`, and the
"We may not claim: …" line. Both were the on-screen form of PITCH.md's answer
to *"so do you actually detect disease early?"*. The answer is still in
`docs/PITCH.md` and `docs/DEMO_SCRIPT.md` for the presenter to give verbally,
and the Disclaimer bar still states the substance; but the screen no longer
volunteers it unprompted.

**A test caught a regression during the edit.** `test_clinical_app.py`'s banned
phrase scan (`\bearl(y|ier|iest)\b`) fired on a code *comment* added in
`Headline.tsx` that quoted the caveat verbatim. Reworded. The scan reads
comments as copy, which is correct — a comment quoting a banned claim is one
copy-paste away from being rendered.

| Check | Result |
|---|---|
| `pytest ml/tests -q` | **210 passed** |
| `npx tsc --noEmit`, both apps | clean |
| `npx next build`, both apps | clean |

### Day 7e · 2026-09-07 — plain language, the ML/QML split, tooltips

| Day | Slot | Person | Task | Status | Output |
|---|---|---|---|---|---|
| 7 | e | Pranika | Served vocabulary + `/api/clinical/vocabulary` | done | `backend/app/plain.py`, `backend/app/main.py` |
| 7 | e | Pranika | (i) tooltips in layman terms | done | `clinical/components/Explain.tsx` |
| 7 | e | Pranika | "Which part is quantum?" card | done | `clinical/components/Pipeline.tsx` |
| 7 | e | Pranika | "What this result does and does not mean" | done | `clinical/components/Meaning.tsx` |
| 7 | e | Pranika | Replace the amber disclaimer bar | done | `clinical/components/Ui.tsx` |

### The three gaps this closed

**1. The screen never said which half was quantum.** `Pipeline.tsx` lists all
eight steps with a per-step badge: two quantum, six ordinary ML, matching
CLAUDE.md's "only two stages are quantum". Each quantum step states *why* it is
quantum. The card ends with the loss volunteered — the quantum steps did not
produce a more accurate model — and with `hardware.json`'s `completed: false`
stated as "no quantum hardware was used".

**2. The screen never said what the result meant for detecting disease sooner.**
`Meaning.tsx`: what it is (a screening result about one recording), what it is
not (the lead-time null, with 0.5643 against age at 0.6754), and where the
argument actually lives (upstream, in choosing markers that do not fail on the
same patients — which matters most when the signal is faint and varies by
patient). This is PITCH.md's five-link argument, said once, on the screen a
judge is actually looking at.

**3. No term explained itself.** `Explain.tsx` is an (i) that opens on hover,
focus and tap and closes on Escape. Thirteen terms, each with a layman sentence
and — where there is one — the *misreading*, named, because the misreading is
usually the reader's first guess. `sealed_tier`'s entry states the NORM
inversion outright rather than leaving two contradictory tier names on screen.

### The amber bar is gone

Replaced by a grey `Research prototype · not a diagnostic device` chip in the
header, carrying the full sentence in its tooltip. The bar shouted and was the
first thing anyone saw; the words still have to exist somewhere, because this
screen puts a probability next to a patient.

### A guard gap this created, and closed

Moving the clinical app's prose into the backend took it **out of the reach of
`test_clinical_app.py`**, which scans `clinical/*.tsx` for words this dataset
cannot support. The words still render on the same screen — they arrive over
HTTP now. `test_plain_marker_vocabulary.py` applies the same scan at the new
source, and it immediately caught `HEADLINE_CAVEAT` saying "caught **earlier**
than a clinician". The original disclaimer bar had said "**sooner**" for exactly
this reason; the new sentence now does too. That copy had been rendering in the
app since Day 7d, ban and all, purely because it travelled over the network.

Three further guards were added: exactly two stages may be labelled quantum and
each must say why; the pipeline verdict must state the quantum arm did not win
on accuracy and that no hardware was used; the meaning card must carry the
lead-time numbers rather than a bare apology.

| Check | Result |
|---|---|
| `pytest ml/tests -q` | **210 → 215 passed** |
| `npx tsc --noEmit`, both apps | clean |
| `npx next build`, both apps | clean |
| `/api/clinical/vocabulary` | 13 terms, 8 stages (2 quantum), 5 meaning fields |

### Day 7f · 2026-09-07 — project renamed to Sigil

The display name "Egreen Quanta" is now **Sigil** everywhere it is shown: both
app titles and headers, the printable report, `README`, `CLAUDE.md`, the docs,
`setup.sh`/`demo.sh` banners, and all three notebooks. `notebooks/egreen_quanta.ipynb`
→ `notebooks/sigil.ipynb` (git mv; stored outputs intact, `test_notebook_outputs.py`
still green). The worker handshake constants `EGREEN_WORKER_READY` /
`EGREEN_INFER_REQUEST` → `SIGIL_WORKER_READY` / `SIGIL_INFER_REQUEST`, changed in
`live.py` and `infer_ptbxl.py` together so the warm worker keeps handshaking.

**`commitment/protocol.yaml` was NOT touched.** It carries an internal slug
`project: egreen_quanta_sih26139` on line 11. That string is referenced by
nothing — not `seal.py`, not the backend, not a test — and it sits inside the
sealed tarball behind hash `8735533a…`. Editing it would break that hash and
its two-commit git history from 2026-09-02, which is the single artifact
proving the seal predates every result (PITCH.md, verdict.md, the backend seal
route all rest on it). CLAUDE.md rule 6 forbids it outright. The old slug
staying put is positive evidence the seal predates the rename. Same for
`commitment_addendum/` — it contains no occurrence anyway.

### Same day — three demo-prep trims

- The amber "not a diagnostic device" tail is off the header chip; it now reads
  just **Research prototype**, full sentence still in its tooltip (and still in
  `Ui.tsx`, so `test_the_disclaimer_is_in_the_page_chrome` holds).
- The per-field **"recorded · not scored"** chips are gone from the intake grid
  and the printable report. One quiet line — "Context for the report — every
  field optional, none used by the model" — carries it now, with an (i).
- **Infarction stage** is a dropdown of PTB-XL's own six labels plus a blank
  default, not a free-text box. New tooltip explains what the staging means
  (Stadium I acute → III old scar) and that the field is optional and unscored.
  Backend `EXPLAIN` gained `intake` and `infarction_stage` entries.

### Day 7g · 2026-09-07 — the ECG viewer and the progress stepper

| Day | Slot | Person | Task | Status | Output |
|---|---|---|---|---|---|
| 7 | g | Pranika | 12-lead ECG preview, slide-over | done | `ml/src/infer_ptbxl.py --waveform`, `backend/app/live.py:waveform`, `/api/live/waveform/{id}`, `clinical/components/EcgViewer.tsx` |
| 7 | g | Pranika | AI-style pipeline progress stepper | done | `clinical/components/RunProgress.tsx`, `STAGES` gained a `kind` |

**The viewer.** Picking a held-out recording now opens a right-hand slide-over
showing all 12 leads drawn as SVG (no library, no network beyond one call),
standard limb-then-chest grid, fixed 1 mV scale so a flat lead does not look
dramatic. "Score this recording" in the footer is what actually runs the
pipeline. `Esc` or the scrim closes it and changes nothing.

`ml/src/infer_ptbxl.py --waveform <ecg_id>` emits the millivolt samples through
the pipeline's own `pf.read_header` / `pf.read_signal` — no second WFDB parser,
no bundle loaded, nothing scored. `backend/app/live.py:waveform` shells out to
it (rule 3), caches per process. `test_the_waveform_preview_scores_nothing_and_says_so`
fails if `waveform_json` ever loads `Bundle()` or mentions `p_abnormal`.

**"Pick and choose which leads to use" was declined, and the panel says why.**
All 120 features come from all 12 leads, and the 12-marker panel was fixed by
the sealed QUBO stage before any recording was seen. A lead-drop control would
either do nothing to the result (a lie on screen) or feed the model an input it
was never measured on (rule 5). The lead toggles in the viewer only change what
the clinician sees; the panel states this in one line with an (i).

**The progress stepper.** The stream already computes everything in one call
then replays the stages it ran, each with a stopwatch-measured millisecond
count. `RunProgress.tsx` reveals those one at a time (~260 ms apart) for
legibility, badges each `classical` / `quantum` to match the pipeline card, and
still says every number was measured after the step finished. `STAGES` in
`clinical.py` gained a `kind` field; `test_the_progress_stages_agree_with_the_pipeline_card`
binds it to `plain.PIPELINE` so the stepper and the card cannot disagree about
which steps are quantum. Exactly one streamed stage is quantum — marker
selection is the other quantum step and is not per-recording.

| Check | Result |
|---|---|
| `pytest ml/tests -q` | **215 → 217 passed** |
| `npx tsc --noEmit`, both apps | clean |
| `npx next build`, both apps | clean |
| `/api/live/waveform/2` | 200, 12 leads x 1000 samples |

### Same day — infarction field removed

The workup assumes a healthy screening subject, so **infarction stage** is off
the intake form entirely: dropped from the `Intake` type, `EMPTY_INTAKE`,
`backend/app/clinical.py:INTAKE_FIELDS`, and the `infarction_stage` /
`intake` entries in `plain.EXPLAIN`. The intake grid is now age, sex, height,
weight — four optional context fields, no helper line above them. The report's
intake echo carries the same four.

### Day 7h · 2026-09-07 — findings rework, quantum graph, report + local save

| Task | Output |
|---|---|
| Remove the WFDB-spec block from Recording | `clinical/app/page.tsx` |
| Per-marker (i) tooltips on "what moved the result" | `clinical/components/Signals.tsx` |
| ML vs QML, same recording, prominent | `backend/app/clinical.py:model_comparison`, `clinical/components/ModelCompare.tsx` |
| "What diagnostic groups are" — the five named | `plain.EXPLAIN["superclass"]`, rendered inline |
| Credible quantum graph | `/api/quantum` kernel diagnostics → `clinical/components/QuantumViz.tsx` |
| Next step: ranked condition groups + rung | `backend/app/clinical.py:_condition_next_steps` |
| Report simplified + save to device | `clinical/app/report/[id]/page.tsx` |

**ML vs QML for the same recording.** `model_comparison` in the payload:
`quantum_svm_trained` alongside `rbf_svm` and `pca12_rbf_svm`, each with what it
said about *this* recording and its pooled test-set AUROC. `best_auroc_model`
is `pca12_rbf_svm` (0.8314 vs the quantum arm's 0.8089) and the served note
says the quantum model "is not the best on the board". `ModelCompare.tsx`
renders it in the findings, badged QML / ML, not buried at the bottom. Two
guard tests hold the framing.

**The quantum graph.** `QuantumViz.tsx` pulls `/api/quantum/0` and draws the
60×60 kernel-similarity slice as a heatmap, plus the off-diagonal spread
(mean 0.381, SD 0.220 — a collapsed kernel would have ~0 spread), the 24-of-36
active projection directions, and the 12,722 one-per-patient circuit
evaluations. Every number is from the sealed scoring artifact; nothing is
computed in the browser.

**Next step.** `_condition_next_steps` ranks the four non-NORM condition heads
by this recording's probability, each with its AUROC, under the caveat "where
the model would have a clinician look first, not what the patient has". It
names no disease and points to no test — `test_next_step_names_no_disease_and_recommends_no_test`
enforces that, since CLAUDE.md rule 5 and `test_clinical_app.py` both forbid
marker→disease inference here. The user asked for "possible diseases to test
for"; this is the defensible form of that.

**The lead-time-null card was removed from the demo screen** (`Meaning.tsx`
deleted) at the user's decision. The `SCREENING_MEANING` constant and its guard
test stay in the backend — invisible to the demo — and the **report still
carries the null in full** ("model 0.5643, age alone 0.6754, reported as a
negative result"). The report is the formal artifact; the demo slide is not.
PITCH.md rule 7 coverage is preserved through the report + the Pipeline card's
"did not win on accuracy" verdict, both still shipping.

**Report.** Rewritten: Patient / Impression / Diagnostic groups (ranked table) /
Disposition / a three-line Methods-and-limits footer. "Save to this device"
writes the full workup to `localStorage` (`sigil.reports.<id>`) with a small
index and a "Saved on this device" list; try/catch throughout, nothing leaves
the browser.

| Check | Result |
|---|---|
| `pytest ml/tests -q` | **217 → 219 passed** |
| `npx tsc --noEmit`, both apps | clean |
| `npx next build`, both apps | clean |
| `/api/clinical/workup` | `model_comparison`, `condition_next_steps` present |

### Day 7i · 2026-09-07 — cancer and Parkinson's clinical routes

| Task | Output |
|---|---|
| Replay backend for arms A and B | `backend/app/replay.py`, 4 routes under `/api/replay/*` |
| Parkinson's voice screening route | `clinical/app/parkinsons/page.tsx` |
| Gene expression panel route | `clinical/app/cancer/page.tsx` |
| Three-arm nav | `clinical/components/ArmNav.tsx` |
| Guards | `ml/tests/test_replay_arms.py`, 12 tests |

**Neither arm can score live, and both say so.** `artifacts/inference/` holds a
fitted bundle for arm C only. Arms A and B serve the probabilities the scoring
run already produced, each from the fold that held that subject out.
`REPLAY_NOTE` ships on every payload and names the ECG arm as the only live one,
so a reader cannot assume none of them are.

**The row-to-subject mapping is checked, not assumed.** The pooled
`*_preds_*.npz` arrays are fold-major, not source order. `_pooled()` rebuilds
the subject order from the fold manifest and **refuses** if the reconstructed
fold labels disagree with the stored ones — the guard is lifted from
`ml/src/export_cohort.py:load_pooled()`, which exists because a silently
shuffled cohort attaches the right probability to the wrong subject.

**Arm B (Parkinson's) is a genuine screening route.** 756 recordings from 252
people, healthy controls present, and it does not saturate: `random_forest`
0.8094 against `dummy` 0.4659, quantum 0.7748. The screen shows the plain
verdict, the calibrated probability, the sealed tier, answer-or-decline, and
the quantum-vs-classical comparison for that same subject. Because this replays
a **scored test set**, the recorded answer exists — so it is shown, and when the
model is wrong the screen says "the model was wrong here". The first subject
checked (`row_26`, true label parkinsons, p 0.121) is exactly such a miss.

**Arm A is NOT a cancer screening route, and the code enforces it.** Its task is
`BRCA_vs_rest` over 801 tumour samples — BRCA 300, KIRC 146, LUAD 141, PRAD 136,
COAD 78 — with **no healthy controls at all**, and every model reaches AUROC
1.000. `docs/arm_a_audit.md` reports it as a declared saturation control. So
`/cancer` has **no probability, no risk tier and no patient card**; it is a
panel-selection showcase for link 2, where this arm is strongest: 20,531 genes →
300 candidates → 12 chosen by annealing, shared failure **0.031–0.039 vs
0.089–0.144 naive** (ratio computed from the artifact, 3.33, never typed in).
The 1.000 is shown and labelled a solved task rather than omitted — a judge
finding it in the artifacts after it was left off the screen is the worst
version of that conversation.

Four guard tests hold that line: `test_the_cancer_route_shows_no_risk_score`
fails if `p_disease`, `clinical_tier`, `sealed_tier`, `abstain_threshold` or
`ReplaySubject` ever appear in the cancer page's code.

**Two of my own guards were wrong on first run and were fixed rather than
loosened blindly:** the ml-import ban flagged `"python ml/src/baselines.py"`,
which is the *needs* string rule 5 requires, so it now bans imports and fitting
calls rather than the word; and the existing `early` scan in
`test_clinical_app.py` correctly caught that word in a new code comment, which
was reworded.

| Check | Result |
|---|---|
| `pytest ml/tests -q` | **219 → 231 passed** |
| `npx tsc --noEmit`, both apps | clean |
| `npx next build`, clinical | clean, 5 routes |
| `/`, `/parkinsons`, `/cancer` | all 200 |

### Day 7j · 2026-09-08 — pipeline explainers and demos for arms A and B

| Task | Output |
|---|---|
| Per-arm pipeline, measured per stage | `backend/app/replay.py:pipeline`, `/api/replay/pipeline` |
| Subject input view (arm B) | `backend/app/replay.py:subject_input`, `/api/replay/input` |
| Voice marker vocabulary | `plain.VOICE_FAMILIES`, `describe_voice_marker` |
| Pipeline card + walkthrough demo | `clinical/components/ArmPipeline.tsx` |
| Marker slide-over (arm B) | `clinical/components/MarkerViewer.tsx` |
| Guards | `ml/tests/test_replay_arms.py` 12 → 18 tests |

**The pipeline is now explained per arm, with real numbers at every stage.**
Seven stages, two of them quantum, each carrying a figure read from an artifact
and naming which one: arm A `20,531 → 20,084 kept → 300 candidates → 12 markers
→ 801 circuit evaluations`; arm B `753 → 696 → 300 → 12 → 756`. Both quantum
stages state *why* they are quantum.

**Each arm now has a demo.** On `/parkinsons`: pick a subject → a slide-over
shows the **twelve measurements the model actually reads**, each with a plain
description and its percentile against that fold's training rows → "Score this
subject" walks the seven stages one at a time → the result appears. That is the
same shape as the ECG route's viewer-then-run flow. On `/cancer` there is no
subject to score, so the walkthrough itself is the demo: press "Walk the
pipeline" and the funnel from 20,531 to 12 reveals stage by stage.

**The walkthrough does not pretend to be a live run.** The probability is
fetched and final before the first stage appears; the animation is presentation
only. `measured_when` is rendered on every walkthrough and says the figures come
from the scoring run across all five folds, not from a request happening now —
guarded by `test_the_pipeline_says_its_numbers_are_from_the_scoring_run`.

**Arm B's markers turned out to have real names**, unlike arm A's anonymised
gene indices — `DFA`, `ppq5Jitter`, `tqwt_TKEO_std_dec_12` and so on. They are
described by family in `plain.VOICE_FAMILIES` under the same contract as the
ECG leads: what the number *measures*, never what it means clinically.
`test_every_voice_marker_in_every_panel_has_a_plain_description` checks the
descriptions against the panels **actually selected across all five folds**, so
a re-run of `qubo_select.py` that picks a new feature family fails here rather
than on stage. All 34 distinct markers across the five folds are covered.
`test_the_voice_descriptions_state_no_clinical_reading` bans "tremor",
"breathy", "hoarse", "symptom" and similar.

**Row alignment was verified before being trusted, again.** `subject_input`
maps a global subject index to (fold, row) and then checks the stored feature
matrix's label against the stored prediction's label for that row — refusing if
they disagree, because the values would otherwise belong to someone else. The
alignment was confirmed against all five folds on both arms before the code was
written.

**Arm A refuses the subject view outright.** `subject_input("A", …)` returns a
refusal: every sample on that arm is an already-diagnosed tumour, and a
per-subject card there is how a saturation control starts looking like a cancer
risk workup.

| Check | Result |
|---|---|
| `pytest ml/tests -q` | **231 → 237 passed** |
| `npx tsc --noEmit`, both apps | clean |
| `npx next build`, clinical | clean |
| `/`, `/parkinsons`, `/cancer` | all 200 |

### Day 7k · 2026-09-08 — the gene arm reframed: generalisation, not cancer

| Task | Output |
|---|---|
| Arm A narrative reframed as method transfer | `backend/app/replay.py:REPLAY_ARMS["A"]` |
| Per-arm answer wording, served not invented | `wording` on `/api/replay/overview`, `/api/replay/subject` |
| Arm A subject view opened, with no biology | `replay.subject_input`, `plain.describe_gene_marker` |
| `/cancer` rebuilt as a walkable demo | `clinical/app/cancer/page.tsx` |
| Jargon reduced on the voice route | `clinical/app/parkinsons/page.tsx`, `MarkerViewer.tsx` |
| Guards rewritten from "no number" to "no risk wording" | `ml/tests/test_replay_arms.py` 18 → 21 tests |

**What changed and why.** `/cancer` was a static report: no sample to pick, no
answer, nothing to walk. That made the arm hard to present beside the ECG route
even though the pipeline behind it is the same five stages, unmodified — which
is the whole reason the arm is worth a route. It now runs the same shape as the
other two: pick a held-out sample → see the twelve gene readings the model
reads → walk the stages → see the answer, with every model's score on the same
sample beside it.

**The framing moved from "cancer" to "the method is not built around one
disease."** The page leads with the same five stages, pointed at a measurement
that looks nothing like an ECG, and the honesty box — *this is not a cancer
test* — still sits above every number on the page.

**The answer is a class call, and the wording is served, not written by the
screen.** `REPLAY_ARMS[arm]["wording"]` carries the question, the label for the
probability and, on arm A, the sentence "it is not a chance of having cancer —
every sample here already has one." Arm A declares `kind: "class_call"`; arm B
declares `risk_score`. `/cancer` renders no risk tier at all, because on this
arm a high score means *looks like breast tissue*, not *high risk* — the same
shape as the arm C tier inversion this project already shipped once.

**The arm A subject view is no longer refused.** It used to return a refusal on
the grounds that a per-subject card reads as a cancer risk workup. What that
actually cost was the one view showing the pipeline is input-agnostic. The
values are now served with `is_risk_score: false`, and every marker reports
`known: false` — the release ships anonymised indices, so `describe_gene_marker`
says what the number is (*how strongly gene 1750 was being read out*) and
nothing about what the gene does. The refusal was protecting the framing, which
is now fixed in `wording` instead.

**A real bug surfaced while opening it.** Arm A's `screened.npz` holds feature
columns only; its labels live in `data.npz` beside it. The label cross-check —
the guard that stops one sample's measurements being shown against another's
answer — would have crashed on `yte`. `_clean_fold` now pulls labels from
whichever file has them and refuses if the two files disagree about the split
size.

**The tests were rewritten, not deleted.** Five guards banned `p_disease`,
`clinical_tier` and `ReplaySubject` from the page outright; that banned the demo
rather than the overclaim. They are replaced by guards on the wording: arm A
must declare `class_call`, must ship the not-a-risk sentence, must render it,
and must carry no tier. Two new guards check the anonymised-marker contract and
the label cross-check.

**Jargon reduced on `/parkinsons` too**, at the user's request: "held-out
subject" → "someone the model never trained on", fold badges dropped, `f0…f4`
and "fold" → "split", `AUROC` column → "score", "sealed tier 'high'" hint
removed, "decision boundary" → "the line the model draws", and the marker
percentile now reads `42%` with a legend saying what it means.

| Check | Result |
|---|---|
| `pytest ml/tests -q` | **237 → 240 passed** |
| `npx tsc --noEmit`, clinical | clean |
| `npx next build`, clinical | clean |
| `/api/replay/{overview,subjects,subject,input}?arm=A` | all 200, all `ready` |

**Same day, follow-up: the warning block came off and the prose was cut.** The
amber *"Read this first: this is not a cancer test"* panel sat above the demo
and was four sentences long. The fact still has to be on the page, so it is now
one line in the opening card, in the quiet grey: *the question here is which
organ a sample came from, not whether anyone is ill — there are no healthy
people in this dataset, so it is not a cancer test.* The guard changed shape
with it: `test_the_cancer_route_states_it_is_not_screening` now checks the
backend says the sentence **and** the page renders it, rather than looking for
the words typed into the page. Every narrative string on both replay arms and
`REPLAY_NOTE` were shortened; the long footers on `/cancer` and `/parkinsons`
were cut to a line each.

**The stale server, which is what was actually on screen.** The API on port
8000 had been running since 00:24 without `--reload`, so the browser was
showing the *old* narrative and `/api/replay/input?arm=A` was still returning
the old refusal — which is what surfaced as "this sample has not run" when a
sample was clicked. Nothing was wrong with the code. Restarted with `--reload`;
arm A's input route now returns `ready: true` with twelve markers.

| Check | Result |
|---|---|
| `pytest ml/tests -q` | **240 passed** |
| `npx next build`, clinical | clean |
| `/api/replay/input?arm=A&index=0` on :8000 | `ready: true`, 12 markers |

**Same day, second follow-up: replay banner removed on /parkinsons, upload
removed from /, "New workup" added everywhere.** The amber "Stored answers,
not live scoring" banner on `/parkinsons` is gone; the fact still surfaces once,
quietly, next to the result card via `subject.replay_note` -- same pattern as
arm A's disclaimer, which also moved from a warning block into ordinary text.
`test_the_parkinsons_route_renders_the_replay_note` now checks the served
sentence still says the number isn't being recomputed, rather than pinning the
banner's exact heading.

**"Or upload a pair" is removed from `/`.** The `.hea`/`.dat` file picker,
`runUpload`, the `files` state and the `Upload` icon import are gone from
`clinical/app/page.tsx`; picking a held-out recording is the only path into
step 2 now. `POST /api/clinical/workup/upload` is untouched on the backend --
no test or other screen depended on the frontend control, so removing the
button does not touch rule 3 or 4.

**"New workup" now exists on all three clinical routes.** It was ECG-only.
`/parkinsons` and `/cancer` each gained the same header button and a `reset`
that clears the picked subject/sample and its result without re-fetching the
subject list or pipeline explainer -- those are the same for whoever looks
next.

| Check | Result |
|---|---|
| `pytest ml/tests -q` | **240 passed** |
| `npx tsc --noEmit`, clinical | clean |
| `npx next build`, clinical | clean |

---

## Day 8 (2026-09-08) — IBM Quantum hardware path for arm C

| Day | Slot | Person | Task | Status | Output |
|---|---|---|---|---|---|
| 8 | AM | Pranika | Arm C hardware validation script | built, untested against a real QPU | `ml/src/hardware_run_ptbxl.py` |
| 8 | AM | Pranika | Side environment for the runtime SDK | done | `scripts/setup_hardware.sh`, `venv-hw/` |

**Why a second venv.** `qiskit-ibm-runtime` 0.49.0 requires Qiskit 2.x; the
pipeline is pinned to 1.2.4 and every number in `artifacts/` was produced under
that pin. Installing the runtime into `venv/` would have silently changed the
simulator underneath the measured results, so `venv-hw/` sits beside it and is
used only for hardware runs.

**The pin change was checked, not assumed.** The reference projections for the
8 sampled recordings were computed under both interpreters and compared:
**max |Qiskit 1.2.4 − Qiskit 2.4.2| = 0.0**, exactly, same discipline as the
`export_inference.py` guards.

**The old `ibm_quantum` channel is retired.** `hardware_run.py` (arm A) still
calls `QiskitRuntimeService(channel="ibm_quantum", ...)`, which no longer
authenticates. The arm C script uses `channel="ibm_quantum_platform"` with the
API key from quantum.cloud.ibm.com and an optional `QISKIT_IBM_INSTANCE` CRN.
**Arm A's script has the same defect and has not been fixed yet.**

**Rehearsed against a fake device.** `FakeGuadalupeV2` (16 qubits), 8
recordings × 36 observables, 4096 shots: circuit depth **12 → 48** after
transpilation, max |fake − simulator| 0.0586, mean 0.0091, 99.3% within 3×
shot noise. That fake backend is noiseless, so this validates the *plumbing* —
transpilation, `apply_layout` on the observables, `evs` parsing — and says
nothing about what a real noisy device will return. Expect real hardware to
disagree by considerably more than shot noise; there is no error mitigation.

| Check | Result |
|---|---|
| No-token guard, `venv-hw` | exits 0, writes `completed: false`, invents nothing |
| Qiskit 1.2.4 vs 2.4.2 projections | max abs diff **0.0** |
| Fake-backend rehearsal, `FakeGuadalupeV2` | 8×36 evs returned, depth 12 → 48 |

### Same day: the run happened, on `ibm_fez`

| Day | Slot | Person | Task | Status | Output |
|---|---|---|---|---|---|
| 8 | AM | Pranika | Arm C QPU validation run | **done** | `artifacts/results/hardware_ptbxl.json` |
| 8 | AM | Pranika | Claims sweep across every hardware surface | done | 8 docs/code files, 2 tests |

**The numbers actually seen.** Backend `ibm_fez` (156-qubit Heron r2), 2 jobs
queued at submit, job id `dafoa4d1ierc738nkpfg`, 87.7 s wall clock. 8
recordings × 36 observables = 288 expectation values, 4096 shots, no error
mitigation. Circuit depth **12 → 15** after transpilation — much better than
the 12 → 48 the 16-qubit fake device needed, because `ibm_fez` has 156 qubits
and the transpiler found a near-linear chain that matches our CZ topology.

| | |
|---|---|
| max \|hardware − simulator\| | 0.1387 (8.9× shot noise) |
| mean \|hardware − simulator\| | **0.0153** |
| shot noise, 1/√4096 | **0.0156** |
| within 3× shot noise | **93.8%** (270 of 288) |

The mean difference landing *just under* shot noise is better than expected for
an uncorrected device. The tail is real though: 18 of 288 values sit outside 3×
shot noise and the worst is 8.9×, which is device noise, not sampling. Reported
as measured.

**What was claimed, and what was refused.** The permitted sentence is "the
circuit was validated on hardware". "The results were produced on hardware" is
false and stays forbidden — the run had 8 unlabelled training recordings and
produced no score, and no metrics file was touched.

**`test_claims_consistency.py`'s retired-claim rule was rewritten, not
deleted.** `hardware_run_happened` used to forbid claiming any hardware run,
because there had never been one. There has now, so the rule became
`hardware_produced_the_results` and guards the claim that is *still* false —
that a reported metric came off a device. Deleting it would have removed the
guard exactly when a real run made over-claiming likely for the first time.
Eight registry rows now bind the job ID, backend, patient count and agreement
figures to the artifact, including `hardware_is_not_a_score`, which fails if
the artifact ever grows an `auroc` or `labels` key.

**Two tests pinned wording that had become incomplete**, and both were fixed by
checking substance rather than a fixed phrase — `test_replay_arms.py` and
`test_plain_marker_vocabulary.py` both asserted the literal string "no quantum
hardware".

**One real imprecision was caught doing it.** `replay.py` serves arms A and B,
whose data has never touched a device. The first draft of its plain-language
line said "the circuit was checked once on a real IBM quantum machine" on those
screens, which implies *that arm* ran. It now says "on the ECG arm, not this
one", and the test asserts that qualifier is present whenever the string
mentions IBM.

**Surfaces updated:** `docs/LIMITATIONS.md` (claim moved from *may not* to *may
make*, in its narrow form, with a second forbidden claim added),
`docs/PITCH.md` (registry row + say/never-say row), `docs/SCOPE.md`,
`docs/DEMO_SCRIPT.md` (the close, the volunteer-the-bad-news line, the
never-say table), `docs/limitations_page.md`, `backend/app/plain.py`,
`backend/app/replay.py`, `backend/app/main.py`,
`frontend/app/limitations/page.tsx` (device, job ID, depth and agreement now
render, with an amber panel stating the limit on the same screen),
`notebooks/sigil.ipynb`.

| Check | Result |
|---|---|
| `pytest ml/tests -q` | **240 → 256 passed** |
| `npx tsc --noEmit`, frontend | clean |
| `hardware_ptbxl.json` | `completed: true`, job id present |

### Same day: results audit and the terminal presenter

| Day | Slot | Person | Task | Status | Output |
|---|---|---|---|---|---|
| 8 | PM | Pranika | Audit — what is actually wrong with the results | done | this section |
| 8 | PM | Pranika | Terminal presentation of the live artifacts | done | `scripts/present.py` |
| 8 | PM | Pranika | Notebook Section 9 printed a bare `quantum_advantage` | **fixed** | `notebooks/sigil.ipynb` cell 36 |

**The third defect in the sealed-verdict cell.** Cell 36 has now had three. It
printed the artifact token `verdict: quantum_advantage` on arms B and C and
stopped — no ranking, no comparator context. That token is the sealed rule's
machine-readable outcome against **one named comparator**; `significance.py`
never writes it into `docs/verdict.md` without the full-board ranking beside
it, and `docs/PITCH.md` forbids the bare claim outright. Printed alone, in
**stored** notebook output, it asserted the one thing every other surface in
this repo is written to avoid. The cell now computes the ranking itself and
prints both lines together, ending in `=> NOT a quantum-advantage result`. The
stored output was regenerated by executing the cell against the real artifacts,
not typed.

Worth noting why the claims scan did not catch it: `test_claims_consistency.py`
scans for retired *prose*. `quantum_advantage` is a legitimate artifact key, so
it is not a retired string — the defect was a true value printed without its
mandatory context, which no string scan can see.

**`scripts/present.py` — the results, in the terminal, read live.** Eleven
screens, Enter to advance, `b` back, `q` quit; piped, it prints everything and
exits. It computes nothing and fabricates nothing — a missing artifact prints
"not computed" and the command that would produce it. The structural rule it
enforces: **the sealed test and the full-board ranking are the same screen** and
cannot be shown apart, which is the failure mode `docs/verdict.md` warns about.
A tie is reported as a tie — arm A prints "cannot resolve a difference in
either direction" rather than a meaningless rank inside a 1.0000 tie.

**The audit, in order of how hard each is to answer.**

| # | Finding | Where |
|---|---|---|
| 1 | `pca12_rbf_svm` 0.8314 beats quantum 0.8089 by 8x the sealed margin — and it is the *direct classical analogue* of our pitch (squeeze to 12 dimensions, then RBF) | `metrics_ptbxl.json` |
| 2 | The sealed comparator `rbf_svm` ranks 5 of 9 on arm C. The rule was pre-registered, so this is honest — but it is a mid-table comparator | `commitment/protocol.yaml` |
| 3 | +0.0030 AUROC is significant only because n is large. On ~4,356 test recordings a clinically meaningless difference clears the interval | `metrics_ptbxl.json` |
| 4 | Training the circuit bought +0.0001 (0.8089 vs 0.8088). The learned angles do nothing | `metrics_ptbxl.json` |
| 5 | `vqc` 0.5555 on arm C — a quantum model barely above chance, shipped rather than dropped | `metrics_ptbxl.json` |
| 6 | The flagship diversity gain is 3.4x on arm A, which saturates; 1.5x and 1.2x on the arms that discriminate | `*_panel_summary.json` |
| 7 | Abstention misses its sealed 0.90 target by 0.040 on arm C | `abstention.json` |
| 8 | Only arm A was pre-registered, and arm A returned the null | `commitment/`, `verdict.md` |

Findings 1 and 6 are the two that need a rehearsed answer; the rest are already
volunteered on a screen.

| Check | Result |
|---|---|
| `pytest ml/tests -q` | **256 passed** |
| `venv/bin/python scripts/present.py` | 11 screens, all render from artifacts |
| Notebook cell 36 stored output | regenerated by execution, matches artifacts |

### Same day: the hardware run is arm C only

| Day | Slot | Person | Task | Status | Output |
|---|---|---|---|---|---|
| 8 | PM | Pranika | Restrict the QPU record to arm C | done | `artifacts.py`, `main.py`, `hardware_run_ptbxl.py` |
| 8 | PM | Pranika | Guard it | done | `ml/tests/test_hardware_is_arm_c_only.py` |

**The defect, and it was mine.** `hardware_run_ptbxl.py` mirrored arm C's
completed run into `artifacts/results/hardware.json` so the existing
`/api/hardware` route would pick it up. That route takes no `arm` parameter, so
the Limitations screen reported **`completed: yes, ibm_fez`, with arm C's job
ID, while arm A or arm B was selected** — a QPU run claimed for data that never
left the simulator.

Same shape as the tier inversion: a true value rendered against data it does
not describe. Worse here, because "we ran on quantum hardware" is the most
over-claimable sentence in the project.

**The fix.** `hardware` is now a per-arm key in `backend/app/artifacts.py`
(A → `hardware.json`, B → `None`, C → `hardware_ptbxl.json`);
`/api/hardware?arm=` is arm-aware and returns an explicit "no hardware run has
been written for this arm" for arm B rather than falling back to another arm's
file; the mirror is deleted from `hardware_run_ptbxl.py`, which now writes one
file; and `frontend/app/limitations/page.tsx` passes the selected arm.

| route | attempted | completed | backend |
|---|---|---|---|
| `/api/hardware?arm=A` | true | **false** | — |
| `/api/hardware?arm=B` | false | **false** | — |
| `/api/hardware?arm=C` | true | **true** | `ibm_fez` |

**`test_hardware_is_arm_c_only.py` pins four things:** no arm but C reports
`completed`; arm C's device name and job ID appear on no other arm's response;
`hardware.json` never holds an arm C payload; and the *writer* never touches
`hardware.json` — the mirror was one line, so guarding only the output would
let it come back.

**Arm A's record carried a stale reason.** It said "no `QISKIT_IBM_TOKEN` in
the environment", which was true when written and is not true now — a token
exists. Arm A cannot run because `hardware_run.py` targets the `ibm_quantum`
channel IBM retired in 2025. The `reason` and `note` strings were corrected to
say that, and the record was tagged `"arm": "A"`. No number was touched; arm A
was **not** submitted to a device, because that would have spent QPU time on an
arm nobody asked to run.

| Check | Result |
|---|---|
| `pytest ml/tests -q` | **256 → 260 passed** |
| `npx tsc --noEmit`, frontend | clean |
| `/api/hardware` across A/B/C | only C completed |

### Same day: teammate brief for the hardware run

| Day | Slot | Person | Task | Status | Output |
|---|---|---|---|---|---|
| 8 | PM | Pranika | Handoff brief for whoever presents the QPU section | done | `docs/brief_hardware_run.md`, shared page |

Ten sections: what happened, the numbers table, what to show, the word-for-word
script, six anticipated questions with answers, the six sentences that must
never be said, the arm C warning, how to reproduce, and a live-failure table.
Written for someone who will read it under time pressure and cannot debug.

Two things it exists to prevent. **The arm switcher** — the QPU card only
belongs on screen while arm C is selected, and the brief says to check before
pointing at it. **"We ran our model on a quantum computer"** — the single most
likely slip, so `circuit ≠ results` is stated three times and the closing
one-sentence version carries the caveat inside it.

Every figure is quoted from `artifacts/results/hardware_ptbxl.json`;
`test_claims_consistency.py` scans the new doc and passes, so no retired claim
entered with it. Indexed in `CLAUDE.md`.

| Check | Result |
|---|---|
| `pytest ml/tests/test_claims_consistency.py -q` | 102 passed |
| `pytest ml/tests -q` | **260 passed** |

### Same day: 83 patients scored on a QPU

| Day | Slot | Person | Task | Status | Output |
|---|---|---|---|---|---|
| 8 | PM | Pranika | Score real patients from hardware-measured features | done | `artifacts/results/hardware_score_ptbxl.json` |
| 8 | PM | Pranika | Containment guard for the new experiment | done | `ml/tests/test_hardware_score_is_separate.py` |

**The design.** The kernel needs projections for training and test rows. 4,000
training circuits would exhaust the free plan before a single patient was
scored, so the training kernel and the fitted SVM are reused **unchanged** from
`grams/ptbxl_fold_0/pqk.npz`, and only the **test** projections are measured.
That split is legitimate because the projection is per-patient and independent
— patient *i*'s 36 numbers do not depend on any other patient — so it is
exactly the deployment story: trained model, new patient, one circuit.

**Rehearsed before spending anything.** The scoring path was run end to end
with the simulator standing in for the QPU: it reproduced the published
full-fold **0.8089** exactly. A bug here would have burned quota that cannot
be recovered.

**The numbers actually seen.** Device **`ibm_marrakesh`** (not `ibm_fez` —
`least_busy` picked differently), 15 jobs queued at submit. Budget calibrated
at **5.011 s/patient** from job `dafoa4d1ierc738nkpfg`, giving 420 s of the
600 s plan and **83 patients**. Four jobs, 742 s wall clock.

| | AUROC | 95% CI |
|---|---|---|
| Hardware features | **0.8253** | [0.7334, 0.9061] |
| Simulated features, same 83 patients | 0.8286 | [0.7369, 0.9124] |
| Difference | **−0.0033** | |

| | |
|---|---|
| mean \|projection difference\| | 0.0100 |
| max \|projection difference\| | 0.0827 |
| **mean \|probability difference\|** | **0.0175** |

**Report the probability difference, not the AUROC.** It is paired — the same
patient scored both ways — so it is not limited by n. The AUROC interval is
**±0.09**, wide enough to cover arm C's entire classical board
(0.7953–0.8314), so the AUROC supports "consistent with our simulator" and
nothing stronger. This was predicted before the run and stated in advance
rather than discovered afterwards.

**Containment.** `quantum_svm_hardware_test` is in no metrics file.
`test_hardware_score_is_separate.py` asserts that, asserts the sealed
comparison still names `quantum_svm_trained` vs `rbf_svm`, asserts the record
declares which half was measured, and carries a deliberate tripwire: if a
future run's interval tightens below 0.02 the test fails, so the registry
wording gets revisited on purpose instead of inherited.

**Six registry rows** bind the backend, patient count, both AUROCs, the
probability difference and the *simulated-training-kernel* fact to the
artifact — that last one because if the training kernel ever stops being
simulated, the claim has silently become a much larger one.

| Check | Result |
|---|---|
| Rehearsal, simulator in place of QPU | reproduced published 0.8089 exactly |
| `pytest ml/tests -q` | **260 → 277 passed** |
| `quantum_svm_hardware_test` in any metrics file | absent, asserted |

## Day 8b · 2026-09-08 — slide-deck briefs committed, and the scanner gap they found

| Day | Slot | Person | Task | Status | Output |
|---|---|---|---|---|---|
| 8 | b | Pranika | Commit the slide-deck briefs and clear the claims scan | done | `ppt.md`, `ppt_one_prompt.md` |

`ppt.md` (1,353 lines, five deck variants) and `ppt_one_prompt.md` (327 lines,
the whole deck in one paste) had been sitting untracked. Committing them puts
them under `test_claims_consistency.py`'s repo scan for the first time — which
is the point of committing them rather than keeping them on one laptop.

**The scan failed immediately, on eight lines, and all eight were false
positives.** The `hardware_produced_the_results` rule fired on lines that
*forbid* the claim:

> Never write **"our results were produced on quantum hardware"**.
> Box 9 must say the circuit was checked and must never say results were
> produced on quantum hardware.
> No card says results came from quantum hardware.

The paragraph-level `NEGATIONS` exemption already existed for exactly this, but
carried only `"never say"` and `"do not say"`. These files address a slide
generator rather than a speaker, so they say **"never write"**, **"must never"**
and **"no card says"** — three wordings of the same prohibition that the list
had never seen. Added.

Two more hits were the *permitted* sentence, not a prohibition:

> Results are exact simulation; the circuit itself was checked on IBM hardware.

The regex spans up to 80 characters but cannot cross a full stop, so the
semicolon let "Results" and "on IBM hardware" land in one match. Fixed by
splitting the sentence at a full stop in both files rather than by loosening
the pattern — the sentence reads the same and the scanner stays strict. An
exemption keyed on "exact simulation" was considered and rejected: it would
have blinded the rule inside any paragraph that mentions simulation, which is
most of them.

| Check | Result |
|---|---|
| `pytest ml/tests/test_claims_consistency.py -q` | 1 failed → **114 passed** |
| `pytest ml/tests -q` | **277 passed** |
| `seal.py --verify` | intact, `8735533a…`, sealed 2026-09-02 |
| `seal.py --addendum --verify` | intact, `4341cf0a…` |

No claim was changed to make a test pass. The scanner was wrong about the
prohibition wordings and the punctuation; the numbers it guards are untouched.
