# Dataset Acquisition — task sheet

**Status: plan, not yet actionable.** The two helper scripts named below
(`fetch_parkinsons.py`, `verify_parkinsons.py`) do not exist yet — the lead
writes them, per the Day 4 line in `docs/DATASETS.md`. Everything else here is
final: the sources, the commands, the numbers to expect, and the traps.

**Who this is for:** the member acquiring and checking the datasets.
**What you need:** a terminal, the repo cloned, and `scripts/setup.sh` already run.
**What you do not need:** to write any code, or to understand the quantum parts.

You are acquiring three arms. Arm A is already downloaded — you are verifying and
documenting it. Arm B is the real work. Arm C only if the lead says so.

Read `docs/DATASETS.md` if you want to know *why* these three. This sheet is *how*.

| Arm | What it is | Your job | Time |
|---|---|---|---|
| A | UCI 401, cancer gene expression | verify + write the data card | 30 min |
| B | UCI 470, Parkinson's voice features | download + verify + data card | 1 hour |
| C | PTB-XL, ECG | **do not start without the lead** | half a day |

## Ground rules

1. **Never put a downloaded file into git.** Check `git status` after every
   download. `.gitignore` currently covers `data/raw/*.csv` and `data/raw/*.zip`
   only — **it does not cover subfolders**, so `data/raw/parkinsons/` would show
   up as untracked. The lead must widen that pattern to `data/raw/` before arm B
   is downloaded. If `git status` ever shows raw data, stop and tell them.
2. **Never fix a number by hand.** If a script prints a count that disagrees with
   this sheet, that is the finding. Copy the output and send it. Do not edit the
   CSV, and do not edit the script's expected values to make it pass.
3. **Quote licences verbatim.** Copy and paste the exact words from the page.
   Never paraphrase, never summarise, never tidy the grammar.
4. **Log what you did** in `documentation.md` the same day, including anything
   that broke and how it got fixed.
5. Every script here takes **no arguments** and is run from the repo root.

---

## Arm A — UCI 401, gene expression cancer RNA-Seq

Already downloaded on Day 1. You are confirming it is intact and writing the
record that goes in front of judges.

### A1 — confirm the files are there

```
python ml/src/ingest.py
```

Expected, roughly:

```
dataset uci_401: 801 patients, 20531 features
```

plus class counts for BRCA, KIRC, COAD, LUAD, PRAD, and a line saying it wrote
`artifacts/clean/ingest_summary.json`.

**If it says the files are missing**, run `python ml/src/fetch_data.py` first,
then run `ingest.py` again.

### A2 — record the numbers

Open `artifacts/clean/ingest_summary.json` and copy the class counts out of it.
You will paste them into the data card in the next step. Do not retype them from
the screen — copy from the file, so a typo cannot creep in.

### A3 — write the data card

Fill in `docs/data_card.md`. Every `TBD` must be gone when you are finished.

- **Downloaded:** the date the file actually landed on the machine
- **Downloaded by:** your name
- **Class counts:** from `ingest_summary.json`, not from memory
- **Missing values:** from `ingest_summary.json`

For the licence, go to
<https://archive.ics.uci.edu/dataset/401/gene+expression+cancer+rna+seq>
and copy the licence sentence **word for word** into the block quote. As of
writing it reads:

> This dataset is licensed under a Creative Commons Attribution 4.0 International (CC BY 4.0) license. This allows for the sharing and adaptation of the datasets for any purpose, provided that the appropriate credit is given.

Check the page rather than trusting that quote. If the wording on the page
differs even slightly, **the page wins** — paste what the page says and tell the
lead it changed.

Leave the "Known limitations" section exactly as written. Those sentences are
deliberate and they are what keeps us honest on stage.

**Arm A is done when** `docs/data_card.md` has no `TBD` in it.

---

## Arm B — UCI 470, Parkinson's Disease Classification

This is the arm that lets us claim a platform rather than one cancer model, so
it matters more than its size suggests.

### What it is

756 voice recordings from 252 people (188 with Parkinson's, 64 healthy). Each
person was recorded saying a sustained "aaa" **three times**, so each person
appears as three rows. 753 numeric predictors per recording — gender, plus 752
voice measurements (pitch, intensity, formants, MFCCs, wavelet and TQWT
coefficients).

**A number that will look wrong and is not.** The UCI page advertises "754
features". The file has 755 columns: `id`, `gender`, 752 measurements, `class`.
UCI's count includes the `id` column, which is a subject key and must never be
fed to a model. Our scripts say 753 predictors. Both are describing the same
file — do not "fix" either one.

### B1 — download

```
python ml/src/fetch_parkinsons.py
```

Expected: a "Downloaded ... bytes" line, an "extracted" line, and

```
OK: arm B raw data in place. Next: python ml/src/verify_parkinsons.py
```

The file lands at `data/raw/parkinsons/pd_speech_features.csv` (about 2 MB).

**Why there is an "unpacking" line.** UCI ships a `.zip` that contains a
`.rar`, not a CSV — an odd choice on their part, and one that trips up the
obvious one-line download. The script calls whichever unpacker your machine
has. On a Mac that is `bsdtar` at `/usr/bin/bsdtar`, already installed, and you
will not notice it happening. If it reports that nothing on the machine can
open a `.rar`, run `brew install unar` and try again.

**If the download fails** (no network, UCI down, TLS error), the script tells you
the URL. Download it in a browser from
<https://archive.ics.uci.edu/dataset/470/parkinson+s+disease+classification>,
unzip it, and put the CSV at exactly that path yourself. Then carry on at B2.

**Note:** every number in B2 below was read off the real file during planning,
not copied from the UCI page. If the script stops with a `PROBLEM:` line, that
is a genuine finding about the download, not your mistake. Send the output to
the lead.

### B2 — verify

```
python ml/src/verify_parkinsons.py
```

Expected:

```
note: skipped the decorative feature-group header row
rows 756 · features 753 · subjects 252
rows per subject: [3]
class 1 (PD) 564 rows · class 0 (healthy) 192 rows
subject-level: 188 PD of 252 subjects
of those 753 predictors, 1 is gender (demographic) and 752 are voice measurements
missing values 0 · non-numeric columns 0

wrote artifacts/clean/parkinsons/acquisition_check.json
OK: arm B verified. 756 rows, 252 subjects, 3 rows each, 753 predictors, no gaps.
```

Anything that disagrees is printed as a `PROBLEM:` line and the script stops.
**Do not work around it.** Copy the whole output to the lead.

The line to actually look at is **`rows per subject: [3]`**. If that ever reads
anything else, tell the lead immediately — the entire arm B plan assumes it.

### B3 — write the data card

Create `docs/data_card_parkinsons.md` using the template at the bottom of this
sheet. Same rules as arm A: counts copied from
`artifacts/clean/parkinsons/acquisition_check.json`, licence pasted verbatim from
<https://archive.ics.uci.edu/dataset/470/parkinson+s+disease+classification>.

The three limitation bullets in the template are not optional and are not to be
softened. In particular the grouped-rows one — see below.

### B4 — tell the lead one specific thing

Message the lead: **"arm B verified, 252 subjects × 3 rows, group key is `id`."**

That sentence is the handover. It tells them the fold generator must split on
subject, not on row. Splitting on rows would put the same person's voice in both
training and test data, the model would be recognising the person rather than the
disease, and every number we report would be worthless. It is the single most
likely way this project gets taken apart in questioning.

You are not fixing that — the lead writes the grouped-split code. You just have
to make sure they know.

**Arm B is done when** `verify_parkinsons.py` prints its OK line, the data card
exists with no `TBD`, and the lead has that sentence.

---

## Arm C — PTB-XL (do not start unsupervised)

Only begin if the lead explicitly says arm B is finished and arm C is on.

| Property | Value |
|---|---|
| Source | <https://physionet.org/content/ptb-xl/1.0.3/> |
| Version | **1.0.3** — pin it; the counts differ between versions |
| Contents | 21,799 twelve-lead ECGs, 18,869 patients, 10 seconds each |
| Size | ~3 GB |
| Licence | CC BY 4.0 |
| Credentialing | **None.** PTB-XL is open — no CITI training, no DUA. |

Download, from the repo root:

```
wget -r -N -c -np -nH --cut-dirs=4 -P data/raw/ptbxl https://physionet.org/files/ptb-xl/1.0.3/
```

You will get a `records500/` and `records100/` tree plus `ptbxl_database.csv`.
Check `ptbxl_database.csv` has 21,799 rows and a `strat_fold` column with values
1 to 10. Those are the official patient-wise folds — we use them rather than
making our own.

**Stop there.** Turning ECG waveforms into a table of features is a coding task
the lead owns. Your job ends at "the files are on disk and the row count is right".

---

## Datasets you may be told to get — and should not

If anyone suggests one of these, point them at `docs/DATASETS.md` rather than
downloading it.

| Dataset | Why not |
|---|---|
| MIMIC-IV | Needs PhysioNet credentialing, CITI training and a per-dataset agreement. Reviews are currently running up to 45 days. |
| UK Biobank, ADNI, PPMI | Formal applications, weeks to months. |
| CODE-15% | ~46 GB across 18 files. Will not fit our machines or our week. |
| Cleveland heart disease, Wisconsin breast cancer | Small and used by an enormous fraction of student QML projects. Weak in the room. |
| TCGA with stage labels | Genuinely the best science available, but our evaluation protocol was sealed against arm A on Day 1 and cannot be repointed now. It goes on the roadmap slide. |

If you find yourself about to make an account, sign an agreement, or wait for an
approval email — **stop and ask**. That is the signal you are on the wrong dataset.

---

## Data card template — copy this into `docs/data_card_parkinsons.md`

```markdown
# Data Card — Arm B, Parkinson's Disease Classification

**Name:** Parkinson's Disease Classification
**Source:** UCI Machine Learning Repository, dataset 470
**URL:** https://archive.ics.uci.edu/dataset/470/parkinson+s+disease+classification
**Origin:** Sustained phonation recordings collected at the Department of
Neurology, Cerrahpasa Faculty of Medicine, Istanbul University
**Downloaded:** TBD
**Downloaded by:** TBD

## Licence (verbatim)

> PASTE EXACT TEXT FROM THE UCI PAGE HERE

## Shape

- Recordings (rows): 756
- Subjects: 252
- Recordings per subject: 3
- Predictors: 753, all numeric (gender + 752 voice measurements)
  (the UCI page says "754 features"; that count includes the `id` column)
- Feature families: baseline, intensity, formant, bandwidth, vocal fold,
  MFCC, wavelet, TQWT
- Header: the CSV has a decorative feature-group row above the real column
  names; read it with `header=1`
- Class counts (rows): TBD
- Class counts (subjects): TBD
- Missing values: TBD

## Our task

Binary: Parkinson's vs healthy. Positive class is 1.

## Known limitations

- **Rows are grouped by person.** Each subject contributes three recordings.
  Splits must be made on subject id, never on row. A row-level split lets the
  same voice appear in training and test data and invalidates every result.
- **Heavily imbalanced.** About 75% of rows are Parkinson's, so accuracy is
  close to meaningless here. Judge this arm on AUROC, sensitivity, specificity
  and the prevalence sweep — see `docs/EVALUATION.md`.
- **Diagnosed patients, not early detection.** Everyone in this dataset already
  has a diagnosis. As with arm A, our contribution is marker-panel design and
  risk stratification, not detecting disease before a clinician could.
- **Voice features are not a clinical test.** Nothing here is validated for
  diagnosis. The research-prototype disclaimer applies to every screen showing
  this arm.
```

---

## When you are finished

Add a row to today's table in `documentation.md` — day, slot, your name, the
task, status, and the output file — plus a short note of the numbers you actually
saw. If anything broke, it goes in the errors table at the bottom **even after it
was fixed**. That table is part of what we show, not an embarrassment.
