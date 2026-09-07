# Day 3 task briefs

> **Historical record — written 2026-09-03, do not read as current state.**
> These briefs describe the repository as it stood on Day 3. Since then the
> backend was built, both dataset arms were merged, and the frontend was wired
> to real data — so statements here like "the backend does not exist" and
> "everything runs on mock data" are no longer true. For current state see
> [PROGRESS.md](../PROGRESS.md) and [criteria.md](criteria.md). Kept because it
> records what each member was actually asked to do.

**How to use this.** Find your name. Copy the fenced block into your AI
assistant, in a session opened **inside the repository**. The block is written
to be self-contained — it names the files, the rules and the traps, so the
assistant does not have to guess.

**Two rules that apply to everyone, without exception:**

1. Your assistant must read `CLAUDE.md` first. The non-negotiable rules in it
   override anything the assistant would otherwise do by default.
2. **Never invent a number.** If a value has not been computed, the answer is
   "not computed yet" — not a plausible-looking figure. A placeholder that
   looks real is worse than a blank.

**Log your work** in `documentation.md` the same day it lands: one row in the
day's table, plus any error you hit in the table at the bottom.

## Who has what

| Person | Owns | Day 3 |
|---|---|---|
| **Shaurya** | Arm A, cancer — pipeline done through the kernel | Merge both dataset branches, then the Arm B saturation check |
| **Mili** | Arm C, ECG / PTB-XL — verified only, no features yet | Arm C feature table, timeboxed to today |
| **Aadya** | Arm B, Parkinson's — processed, unmerged | **Busy.** Publish the seal (20 min), then on call for Arm B questions |
| **Rimjhim** | Frontend — nothing exists yet | Skeleton, all screens, mock data |
| **Ananya** | Qiskit — never run | Prove the environment, then the bandwidth sweep |

**The critical path runs through Shaurya today.** Aadya owns Arm B but is
busy, and the Arm B saturation check is the task four days of planning depend
on — so it moves to Shaurya, who has to merge Aadya's branch anyway and knows
the pipeline best. Aadya keeps only what genuinely needs her.

---

## Shaurya — merge the branches, then answer the question that gates the plan

Two tasks, in order. The second depends on the first, which is why they are
yours: the Arm B data does not exist on `main` until you put it there.

### S1. Merge the two dataset branches

```
I am working in the Sigil repository (Egreen Quanta, SIH26139). Read CLAUDE.md
first, then docs/CONTRACTS.md.

TASK: merge two unmerged dataset branches into main, without bringing a large
data file into git history.

CURRENT STATE:
- origin/dataset-acquisition is 3 commits ahead of main (Arm B, Parkinson's,
  written by Aadya). 1021 insertions across 10 files: ml/src/fetch_parkinsons.py,
  ml/src/process_parkinsons.py, ml/src/verify_parkinsons.py,
  ml/tests/test_process_parkinsons.py, docs/data_card_parkinsons.md,
  docs/processing_parkinsons.md, artifacts/clean/parkinsons/*.json,
  .gitignore, documentation.md
- origin/Mili/arm-c-ptbxl is 1 commit ahead of main (Arm C, PTB-XL ECG,
  written by Mili). 257 insertions: ml/src/verify_ptbxl.py,
  docs/data_card_ptbxl.md, docs/ptbxl_verification.txt

THE TRAP, and the reason this task exists:
Commit 50bf173 on dataset-acquisition committed a 5.3 MB CSV. A later commit
f942cd0 deleted it, so the file is absent from the branch TIP but is still
reachable in that branch's HISTORY. A plain `git merge` imports that history
and the blob is in main forever.

REQUIRED APPROACH:
- Merge dataset-acquisition with `git merge --squash`, which takes the file
  tree without the history, then commit it as one commit.
- Mili/arm-c-ptbxl commits no data and can be merged normally.

BEFORE YOU MERGE, verify my claim rather than trusting it:
  git log --oneline main..origin/dataset-acquisition
  git diff --stat main...origin/dataset-acquisition
  git rev-list --objects main..origin/dataset-acquisition \
    | git cat-file --batch-check='%(objecttype) %(objectsize) %(rest)' \
    | sort -k2 -n -r | head -20
The last command lists the largest objects the merge would bring in. Show me
the output and tell me the size of the largest blob before doing anything.

AFTER MERGING, confirm all of these and report the actual output:
- `du -sh .git` has not jumped by ~5 MB
- No .csv file is tracked: `git ls-files | grep -i '\.csv$'` returns nothing
- The test suite still passes: `cd ml && ../venv/bin/python -m pytest -q`
  (expect 10 passed, plus whatever Aadya's test file adds)
- .gitignore changes from both branches are present and not conflicting

Do NOT push until you have shown me the verification output.
Do NOT use a co-authorship trailer in the commit message (CLAUDE.md rule 9).
```

### S2. Is Arm B saturated too? — **report the number before doing anything else**

This is ~10 minutes of compute and it decides where the next four days go.

```
I am working in the Sigil repository (Egreen Quanta, SIH26139). Read CLAUDE.md
first, then docs/EVALUATION.md.

WHY THIS TASK EXISTS: Arm A (cancer, my own arm) turned out to be trivially
separable — logistic regression, linear SVM, RBF SVM and a PCA arm ALL score
exactly AUROC 1.000 on all 5 folds, while the stratified dummy scores 0.487.
So it is genuine separability, not leakage, but it means the sealed comparison
(quantum minus classical, advantage claimed only if the 95% CI excludes zero)
cannot return a positive result there — you cannot beat a ceiling.

We are considering moving the primary comparison to Arm B (Parkinson's voice).
Before the team spends four days on that, we need to know Arm B is not ALSO
saturated.

DATA (produced by ml/src/process_parkinsons.py; needs the branch merged first,
which is my other task today):
  artifacts/clean/parkinsons/X.csv        756 rows x 753 predictors
  artifacts/clean/parkinsons/y.csv        1 = Parkinson's, 0 = healthy
  artifacts/clean/parkinsons/groups.csv   subject id, 3 rows per subject
  252 subjects: 188 Parkinson's, 64 healthy. 0 missing values.

METHOD:
- Write this as a scratch script. Put it in a scratch location, NOT in ml/src/.
  It is a throwaway diagnostic, not a pipeline stage.
- Use StratifiedGroupKFold on the subject id from groups.csv, 5 splits,
  random_state=42.
- CRITICAL: the group key is `id` and there are 3 recordings per subject. A
  row-level split puts the same voice in train and test and gives a
  meaninglessly high score. Grouping is the entire point of this check —
  if you get it wrong the answer is worthless.
- Standardise features fitting ONLY on training rows of each split.
- Run exactly two models: sklearn DummyClassifier(strategy="stratified") and
  SVC(kernel="rbf", probability=True). Nothing else. This is a diagnostic,
  not a benchmark.
- Report pooled AUROC and per-split AUROC for both.

DO NOT write anything into artifacts/folds/. The real fold manifest is
generated by ml/src/make_folds.py and is the single source of splits for the
whole project. This check uses a temporary in-memory split only.

WHAT THE ANSWER MEANS — tell me which of these we are in:
- dummy near 0.50 and RBF SVM roughly 0.75-0.95  -> GOOD, Arm B has headroom
  and can carry the comparison.
- RBF SVM at or above 0.99 -> BAD, Arm B is saturated like Arm A.
- dummy far from 0.50 -> the split or the labels are wrong, stop and debug.

Report the actual numbers. Do not round them into a story.
```

Send the two AUROC numbers to the lead the moment you have them. If Arm B is
also saturated, the fallback is Arm C and Mili's task below becomes urgent
rather than exploratory.

---

## Mili — Arm C feature table, **timeboxed to today**

You verified PTB-XL and caught that the circulated task brief's expected counts
were wrong for v1.0.3 — good. But the arm is verification-only: no features
have been extracted, so it cannot be fed to any model.

If this is not working by end of day, it stops and Arm C stays a
verification-only slide. Say so rather than running it into Day 4.

```
I am working in the Sigil repository (Egreen Quanta, SIH26139). Read CLAUDE.md
first, then docs/CONTRACTS.md and docs/DATA.md.

CONTEXT: Arm C is PTB-XL, 21799 12-lead ECG records over 18869 patients,
v1.0.3, CC BY 4.0. I acquired and verified it — ml/src/verify_ptbxl.py exists
and passes. No features have ever been extracted. The waveform data lives
under data/raw/ and is gitignored; it must never be committed.

TASK: write ml/src/process_ptbxl.py, producing a numeric feature table that
the existing pipeline can ingest.

REQUIREMENTS:
- Zero command-line arguments. Print a clear success line. Fail loudly with a
  useful message if the raw data is missing — never substitute a default.
- random_state=42.
- Use the 100 Hz records, not 500 Hz. Speed matters more than resolution here.
- Per record, extract simple, defensible time-domain and frequency-domain
  features per lead (e.g. mean, sd, RMS, min, max, and band power). A few
  hundred columns total is the right order of magnitude. Do NOT attempt deep
  learning or a published biomedical feature set — there is not time, and
  simple features are easier to defend to a judge.
- Binary target: MI (myocardial infarction) vs rest, read from the
  scp_statements / ptbxl_database metadata that ships with the dataset.
- CRITICAL — the group key is patient_id, NOT the record index. One patient
  can have several records. Write patient_id out per row so a grouped split is
  possible later. A row-level split would put the same patient in train and
  test and invalidate every Arm C number.

OUTPUTS, mirroring what Arm B's ml/src/process_parkinsons.py produces:
  artifacts/clean/ptbxl/X.csv
  artifacts/clean/ptbxl/y.csv
  artifacts/clean/ptbxl/groups.csv          <- patient_id per row
  artifacts/clean/ptbxl/feature_names.json
  artifacts/clean/ptbxl/processing_summary.json

processing_summary.json must record, all read from the data and none typed by
hand: n rows, n features, n patients, rows-per-patient distribution, class
counts by row AND by patient, missing value count, target column, target
encoding, group key.

Read ml/src/process_parkinsons.py first and follow its structure and printing
style closely — it is the reference implementation for this task. It will be
on main once the branch merge lands today; if it is not there yet, read it
with: git show origin/dataset-acquisition:ml/src/process_parkinsons.py

Do NOT generate any train/test split. Splits come only from a fold manifest.
```

---

## Aadya — busy, so you get the two things only you can do

Both are short. Together they are well under an hour.

### A1. Publish the seal — **20 minutes, no AI, highest value per minute on the board**

An assistant cannot do this. The whole point is a timestamp *you do not
control*, so a script writing a file proves nothing.

1. Open `documentation.md` and find the ready-to-post text (search for
   "Egreen Quanta (SIH26139) — evaluation protocol sealed"). Post it verbatim.
2. Post it somewhere public with a timestamp you cannot edit. A repository
   commit is **not** sufficient — we could have backdated it.
3. Screenshot the post **with the date visible**. That screenshot goes on a
   slide and gets printed for Day 6.
4. Paste the post URL into the `url` field of `artifacts/results/seal.json`.
5. **Do not run `ml/src/seal.py` again afterwards.** The published digest must
   keep matching `commitment/`.

The hash, verified intact on 2026-09-03:
`8735533aa890057016c617d32da280c444cf6952b50562978570892740e1c2b4`

Six pipeline stages have now run against a seal that is still private. Of
everything outstanding on this project, this is the one that gets *harder to
do honestly* with each day rather than just later.

### A2. On call for Arm B

You wrote `process_parkinsons.py`, so you are the only person who knows why it
does what it does. Two things:

- **Shaurya is running a saturation check on your data today.** If his dummy
  classifier does not land near 0.50, or the RBF SVM comes back at 0.99, he
  needs you to look at it — that pattern usually means the labels or the group
  key are being read wrong, and you will spot it in minutes where he would
  lose an hour.
- **Confirm the group key story once**, in writing, so nobody re-derives it:
  `id` is the subject, 3 recordings per subject, 252 subjects, 188 Parkinson's
  / 64 healthy. Anyone splitting at row level invalidates the arm.

Nothing else is assigned to you today. If you free up, the next thing is
running the grouped fold manifest once the lead lands grouped-split support in
`make_folds.py` — output `artifacts/folds/fold_manifest_parkinsons.json`,
matching the existing schema, and then verify yourself that no subject id
appears in more than one split of any fold rather than trusting the script's
success message.

---

## Rimjhim — frontend skeleton

Nothing exists yet: `frontend/app`, `frontend/components` and `frontend/lib`
each contain only a `.gitkeep`. You are starting from zero, which means you
are blocked by nobody — you can work all day without waiting on anyone. The
backend does not exist either, so everything today runs on mock data.

```
I am working in the Sigil repository (Egreen Quanta, SIH26139). Read CLAUDE.md
first, then docs/FRONTEND.md and docs/CONTRACTS.md.

CONTEXT: this is a hybrid quantum-classical ML platform for early disease
detection, built for a hackathon. The frontend is at zero — three empty
directories. The backend does not exist yet either, so everything I build
today runs on mock data.

STACK (already decided, do not substitute): Next.js 15, TypeScript, Tailwind,
Recharts.

TASK: scaffold the app with all screens clickable on mock data. The screen
list is in docs/FRONTEND.md — build screens 1 to 8. Screens 9 and 10 are
explicitly optional and must not be started until 1-8 are finished.

REQUIREMENTS:
- Every mock value must be OBVIOUSLY fake — round numbers, or a visible
  "MOCK DATA" badge on each panel. On Day 6 someone has to remove every fake
  number, and anything that looks plausibly real will survive that sweep and
  end up in front of a judge. This is the single most important instruction
  in this brief.
- Put all mock data in one file, frontend/lib/mock.ts, so it can be deleted in
  one move. Do not scatter literals through components.
- Every panel needs a real empty state. When the backend returns
  {"ready": false} the panel shows the empty state — it never shows a
  placeholder number.
- Type the API responses now, from the schemas in docs/CONTRACTS.md
  (metrics.json, panels/fold_k.json, calibration.json, abstention.json,
  robustness.json, shap/fold_k.json, seal.json). Put them in
  frontend/lib/types.ts. Getting these right now means wiring the real backend
  later is a small change instead of a rewrite.

Do not build a backend. Do not import anything from ml/. The frontend reads
the backend over HTTP and nothing else.
```

---

## Ananya — Qiskit, then the bandwidth sweep

Your Day 2 task was never done, so your environment is unproven. Fix that
first — the second task depends on it, and so does anything else quantum we
give you.

### N1. Prove the environment

```
I am working in the Sigil repository (Egreen Quanta, SIH26139). Read CLAUDE.md
and SETUP.md first.

TASK: get Qiskit running and prove it, having never run it here before.

CONTEXT: this project moved from PennyLane to Qiskit on Day 3. If you find an
older instruction anywhere telling you to install PennyLane, autoray or
pennylane-lightning, it is stale — ignore it and tell me where you saw it.
The pinned version is qiskit==1.2.4.

- Use the project interpreter for everything: prefix commands with
  venv/bin/python. Using system python is the single most common failure on
  this project.
- Run `venv/bin/pip install -r ml/requirements.txt`, then
  `venv/bin/python scripts/check_env.py` and show me the full output. The
  qiskit line must read ok.
- Then write and run a minimal 4-qubit Qiskit circuit — an RY rotation per
  qubit, a CZ chain, and a Pauli-Z expectation per qubit. Print the four
  expectation values. Use qiskit.quantum_info.Statevector, NOT qiskit-aer:
  Aer is deliberately not a dependency on this project, because exact
  statevector simulation is enough at this size and it is one fewer package
  to break. Read ml/src/quantum_kernel.py first — it does exactly this at 12
  qubits and is the reference for how we build and read out circuits here.

ONE TRAP WORTH KNOWING: Qiskit Pauli labels are little-endian, so the
RIGHTMOST character of the string is qubit 0. The operator on qubit w is
"I"*(n-1-w) + "Z" + "I"*w. Getting this backwards silently transposes your
readout and still produces plausible-looking numbers.

KNOWN DEPENDENCY TRAP still live on this project:
- "ModuleNotFoundError: No module named 'pkg_resources'" -> Python 3.12 does
  not ship setuptools. The pin is setuptools==70.0.0.

Then sign the environment table in documentation.md — 5 of 6 members still
have no record, and mine is one of the missing ones.
```

### N2. Bandwidth sweep — after N1 passes

```
Same repository. Read CLAUDE.md, docs/PIPELINE.md and docs/EVALUATION.md.

CONTEXT: ml/src/quantum_kernel.py already runs. It encodes a 12-marker panel
as RY rotations on 12 qubits with a linear CZ chain, reads out Pauli X/Y/Z
expectations per qubit (36 dims, of which 24 are active — the Y expectations
are zero by construction for an RY+CZ circuit), and builds an RBF kernel over
those projections. It does ONE circuit evaluation per patient — 801 per fold,
about 5 seconds.

artifacts/grams/kernel_summary.json already lists sweep_values
[0.05, 0.1, 0.2, 0.4, 0.7, 1.0] with c currently fixed at 0.2.

TASK: sweep the encoding scale c over those six values and select the best.

THE TRAP, and it is the whole task: selection must happen on TRAINING ROWS
ONLY, independently per fold. If you pick c by looking at test performance you
have leaked the test set, and leakage is the failure mode that invalidates
this entire project. Use inner cross-validation within each fold's training
rows, or the calibration split — never the test split.

CONSTRAINTS:
- Do NOT change the one-circuit-evaluation-per-patient structure. A pairwise
  variant needs 480x more circuit evaluations on arm A (4,000x on arm C) and
  is a known trap on this project.
- random_state=42. Zero command-line arguments. Print the selected c per fold.
- Write results into artifacts/grams/, following docs/CONTRACTS.md — the
  existing npz keys are K_tr, K_ca_tr, K_te_tr, c, gamma, seconds.

Report the chosen c per fold and whether the folds agree. If they disagree,
say so — do not average them into a single tidy number.
```

---

## What the lead has already landed

Two of these were blocking people. Both are done as of 2026-09-03.

| Landed | What it means for you |
|---|---|
| **`ml/src/quantum_svm.py`** | The quantum arm exists. `quantum_svm_fixed` scores **AUROC 1.000 on all five folds** — the same ceiling as every classical model. The saturation is a property of the task, not of the classical baselines. |
| **Grouped splits in `ml/src/make_folds.py`** | Aadya's fold manifest is unblocked. Run `venv/bin/python ml/src/make_folds.py` once the Arm B branch is merged and it writes `artifacts/folds/fold_manifest_parkinsons.json`. Arm A is guarded — re-running cannot change it. |

Still with the lead: `bootstrap_ci.py` (every CI in `metrics.json` is `null`)
and the backend application.

**One consequence everybody should know — since resolved, but the principle
stands.** The sealed `primary_comparison` names `quantum_svm_trained`, which
needs a trainable circuit. While that circuit was cut, `quantum_svm.py`
deliberately refused to score the fixed arm under the trained name: a
pre-registered comparison we cannot compute is a **declared deviation** to be
stated in `docs/verdict.md` and on the slide, never hidden by renaming a row.
The circuit was later written and both arms are scored under their own names
(2026-09-06), so no deviation is outstanding. `commitment/protocol.yaml` was
not edited at any point, and would not have been either way.

---

## Verification — how the lead checks each task is actually done

Tick nothing on a status report. Every row below is a command whose output you
can look at. This is the same rule `PROGRESS.md` runs on: a box ticked because
somebody said the task was done is worse than an empty box, because it hides
the gap until Day 7.

| Task | Command | What proves it |
|---|---|---|
| **Shaurya S1** merge | `git ls-files \| grep -i '\.csv$'` <br> `du -sh .git` | No output from the first. `.git` has not grown by ~5 MB. |
| **Shaurya S1** merge | `ls ml/src/process_parkinsons.py ml/src/verify_ptbxl.py` | Both files exist on `main`. |
| **Shaurya S1** merge | `cd ml && ../venv/bin/python -m pytest -q` | Passes. Was 10 before the merge; Aadya's test file adds more. |
| **Shaurya S2** saturation | his reported numbers | `dummy` near 0.50 **and** RBF SVM below 0.99. If dummy is off, the split or labels are wrong and the result is void. |
| **Mili** Arm C | `cat artifacts/clean/ptbxl/processing_summary.json` | Row count, patient count and class counts by row **and by patient** all present and read from the data. |
| **Mili** Arm C | `head -2 artifacts/clean/ptbxl/groups.csv` | Header is the patient id, not a record index. Without this the arm cannot be split safely. |
| **Aadya A1** seal | `cat artifacts/results/seal.json` | `url` is a real link, not `""`. Open it. The visible date must be on or before today. |
| **Aadya A1** seal | `venv/bin/python ml/src/seal.py --verify` | Still prints `seal intact` with the same hash the post shows. |
| **Aadya A2** folds | `venv/bin/python ml/src/make_folds.py` | Prints `grouped-leakage check: 0 subjects shared`. Arm A prints `manifest unchanged`. |
| **Rimjhim** frontend | click every screen | Every panel carries a visible MOCK badge, and all mock values live in `frontend/lib/mock.ts` alone. |
| **Rimjhim** frontend | `grep -rn "0\.\|[0-9]%" frontend/app frontend/components` | Numbers appear only via `mock.ts` imports, never inline in a component. |
| **Ananya N1** env | `venv/bin/python scripts/check_env.py` | The `qiskit` line reads `ok`, and Ananya has signed the table in `documentation.md`. |
| **Ananya N2** sweep | her reported c per fold | Selection justified on training rows only. Ask which rows chose `c` — if the answer involves test, it is leakage and the result is void. |

**The one question to ask everybody at end of day:** *which file proves it?*
If there is no file, the task is not done.

---

## Newly unblocked — assign as they free up

| Task | Who | Depends on |
|---|---|---|
| Run the Arm B grouped fold manifest | Aadya | Shaurya's merge |
| Run the full pipeline on Arm B (clean → screen → QUBO → kernel → baselines → quantum SVM) | Shaurya | the manifest above, and his own saturation result |
| Fill `auroc_lo` / `auroc_hi` | anyone | lead's `bootstrap_ci.py` |
| Criteria table sweep — 6 of 22 rows now closed | Mili, if Arm C stops | nothing |
