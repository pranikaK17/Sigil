# Work log

Running record of who did what, on which day, and what it produced. One row
per task in the daily plan. Update this the same day the work lands — the
evening standup is the natural moment.

**How to add an entry.** Append to the day's table, then write a short section
underneath if there is anything worth knowing beyond "it ran". Record the
numbers you actually saw, not the numbers you expected. If something did not
work, log that too; a failed attempt that is written down saves the next
person from repeating it.

Slot names (`LEAD`, `M1`…`M5`) come from [Core-build-plain.md](Core-build-plain.md).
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
| M3 | T1 | *unassigned* | Get the data · write the data card | Data in place, card pending | `docs/data_card.md` |
| M4 | T1 | *unassigned* | Get everyone installed | Pending | every member passes `check_env.py` |
| M5 | T1 | *unassigned* | Email the SPOC · start the criteria table | Pending | `docs/criteria.md` |

M3–M5 are member tasks that need people, not code. The download half of M3 was
automated by the lead (`ml/src/fetch_data.py`) because M1 could not start
without data; the data card itself — **licence quoted verbatim, never
paraphrased** — is still to be written.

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

**Published hash**

```
8735533aa890057016c617d32da280c444cf6952b50562978570892740e1c2b4
```

Recorded in `artifacts/results/seal.json`. The hash is the SHA-256 of a
deterministic tar of `commitment/` — file order, timestamps, ownership and
permissions are all forced to constants, so the digest depends on the file
*contents* alone and any machine reproduces it.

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

## Day 2 — Data and safety net · pending

| Slot | Tier | Person | Task | Status | Output |
|---|---|---|---|---|---|
| LEAD | T3 | | Integrate; write baseline, QUBO and quantum-kernel scripts | Not started | three runnable scripts |
| M1 | T2 | | Run the cleaner | Not started | `artifacts/clean/fold_*/data.npz` |
| M2 | T2 | | Screen 20,531 → 300 | Not started | `artifacts/clean/fold_*/screened.npz` |
| M3 | T2 | | Run the five classical models | Not started | `artifacts/results/metrics.json` |
| M4 | T2 | | Build the app skeleton, mock data only | Not started | eight clickable screens |
| M5 | T1 | | Get PennyLane running | Not started | 4-qubit circuit output |

---

## QUBO panel selection (stage 5) · 2026-09-06

| Slot | Tier | Person | Task | Status | Output |
|---|---|---|---|---|---|
| LEAD | T3 | | QUBO panel selection — 300 candidates → 12 markers, 20-seed stability | Done | `artifacts/panels/fold_0..4.json`, `fold_0..4.npz`, `ml/src/qubo_select.py` |

Command: `venv\Scripts\python ml\src\qubo_select.py`

```
fold 0: picked ['gene_3966', 'gene_5578', 'gene_5814', 'gene_6030', 'gene_6041', 'gene_6849',
                'gene_8598', 'gene_11585', 'gene_13801', 'gene_15922', 'gene_15987', 'gene_19913']
         strength range 0.625-0.999, gamma 25.8
         20-seed stability: 0 markers in all 20 panels, mean pair overlap 0.9/12
fold 1: picked ['gene_89', 'gene_352', 'gene_1462', 'gene_1516', 'gene_6594', 'gene_11346',
                'gene_11358', 'gene_12946', 'gene_13890', 'gene_14092', 'gene_16372', 'gene_18391']
         strength range 0.630-0.991, gamma 25.8
         20-seed stability: 0 markers in all 20 panels, mean pair overlap 0.8/12
fold 2: picked ['gene_635', 'gene_2894', 'gene_5633', 'gene_5731', 'gene_7040', 'gene_8560',
                'gene_12946', 'gene_15066', 'gene_17801', 'gene_17904', 'gene_18391', 'gene_20179']
         strength range 0.612-0.995, gamma 25.7
         20-seed stability: 0 markers in all 20 panels, mean pair overlap 1.0/12
fold 3: picked ['gene_2747', 'gene_4041', 'gene_4773', 'gene_6926', 'gene_6940', 'gene_8995',
                'gene_10548', 'gene_10646', 'gene_10731', 'gene_10921', 'gene_15795', 'gene_18970']
         strength range 0.664-0.992, gamma 25.7
         20-seed stability: 0 markers in all 20 panels, mean pair overlap 1.0/12
fold 4: picked ['gene_628', 'gene_2598', 'gene_2721', 'gene_3663', 'gene_5578', 'gene_5633',
                'gene_8836', 'gene_9645', 'gene_12290', 'gene_13149', 'gene_17368', 'gene_17801']
         strength range 0.610-0.996, gamma 25.7
         20-seed stability: 0 markers in all 20 panels, mean pair overlap 1.0/12
```

**What was seen, honestly.** The sealed objective selects exactly 12 markers per fold and the panels have AUROC-strength members (all 300 screened candidates score `s` between ~0.61 and ~0.999 — the ANOVA top-300 are uniformly strong). But the **20-seed stability requirement is NOT met**: no marker appears in all 20 panels, and the mean pairwise overlap between seed-panels is 0.8–1.0 of 12. The reason is structural, not a bug: with every candidate nearly equally strong, the objective is near-degenerate — hundreds of *different* 12-marker panels have almost identical energy (verified: annealer energies sit at the floor of 3,000 random panels, spread across seeds < 1 unit). This is a genuine weakness of the sealed objective *on this screened pool*, and it matters: an unstable panel cannot be defended in questioning. Do **not** paper over it by hand-picking a seed. Options to raise with the lead: narrow the candidate pool below 300 before annealing, or weight strength more heavily (both change the sealed protocol — require an unsealing decision, not a code fix).

**Implementation notes (for whoever reads the code later).**
- `L` (error matrix) is built in-sample per PIPELINE.md stage 5 — that stage prescribes 3-fold CV for the strength `s` only, and says nothing about CV for `L`.
- `screened.npz` deliberately has no labels (see CONTRACTS.md), so training labels are read from `clean/fold_k/data.npz` (`ytr`). Same patients, same order.
- `num_sweeps` is not part of the seal (only `num_reads=500` is). We used `num_sweeps=200`, verified to give the same energy as the 1000-sweep default on the real fold-0 QUBO; otherwise the 100 anneal runs would take ~40 minutes. Recorded in `fold_*.json`.
- QUBO construction was validated against brute-force search on a 15-candidate instance: annealer found the exact optimum (12/12 markers).

---

## Errors hit, and their fixes

Add every new one. This table is the reason the next person does not lose an hour.

| Error | Cause | Fix |
|---|---|---|
| `archive did not contain ['data.csv', 'labels.csv']` | The UCI zip holds a `.tar.gz`, and the CSVs are inside *that* | Fixed in `fetch_data.py`; it now unpacks both layers |
| `AttributeError: ... 'autoray.autoray' has no attribute 'NumpyMimic'` | `autoray` 0.7 dropped an API PennyLane 0.37 imports | Pinned `autoray==0.6.12` |
| `ModuleNotFoundError: No module named 'pkg_resources'` | Python 3.12 no longer ships `setuptools` by default; CodeCarbon still imports it | Pinned `setuptools==70.0.0` |
| Cross-fold overlap looked like 4 of 300 | Column indices are fold-local; cleaning drops different columns per fold | Compare by feature name; `screened.npz` now also stores `orig_idx` |
| `ModuleNotFoundError` on any of our packages | System Python used instead of the project one | Prefix every command with `venv/bin/python` |
| `KeyError: 'ytr is not a file in the archive'` | `screened.npz` holds no labels by design (CONTRACTS.md lists only `idx, Xtr, Xca, Xte`) | Read `ytr` from `clean/fold_k/data.npz` instead |
| Seal test fails: `assert ... 8735533a... == 0ffc1197...` | Recomputing the deterministic-tar hash on this machine yields a different digest even though `git status` on `commitment/` is clean — a reproducibility issue in `seal.py`, environment/Python-version dependent, present before the QUBO work | Do **not** re-seal. Report to the lead; the team must agree on one interpreter/OS for the seal or the seal test fails on other machines too |
