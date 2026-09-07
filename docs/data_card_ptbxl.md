# Data Card — Arm C: PTB-XL (ECG)

**Name:** PTB-XL, a large publicly available electrocardiography dataset
**Version:** 1.0.3
**Source:** PhysioNet — https://physionet.org/content/ptb-xl/1.0.3/
**DOI:** https://doi.org/10.13026/kfzx-aw45

**Required citation.** PTB-XL is CC BY 4.0, which *requires* attribution. Cite
the dataset paper, and PhysioNet alongside it:

> Wagner, P., Strodthoff, N., Bousseljot, R.-D., Kreiseler, D., Lunze, F. I.,
> Samek, W., Schaeffter, T. (2020). PTB-XL, a large publicly available
> electrocardiography dataset. *Scientific Data* 7, 154.
> https://doi.org/10.1038/s41597-020-0495-6

> Goldberger, A. L., Amaral, L. A. N., Glass, L., et al. (2000). PhysioNet:
> components of a new research resource for complex physiologic signals.
> *Circulation* 101(23), e215–e220.

**Verify both against the live PhysioNet page before either ships.** See
`docs/REFERENCES.md`.
**Downloaded on:** 2026-09-03
**Downloaded by:** Mili
**Method:** `aws s3 sync --no-sign-request s3://physionet-open/ptb-xl/1.0.3/` with
`--exclude "records500/*"` (AWS CLI 2.36.38, installed via Homebrew)
**Local path:** `data/raw/ptbxl/` (NOT committed — excluded via `.gitignore` line `data/raw/`)
**Size on disk:** 612 MB (records100 only; the full set including records500 is ~3.0 GB)

**Access policy:** Open. No credentialing, no data use agreement, no ethics
training. This is why it was chosen over MIMIC-IV, whose approval takes days
to a week and was judged unacceptable schedule risk.

**Licence:** Creative Commons Attribution 4.0 International (CC BY 4.0).
Quoted verbatim from `data/raw/ptbxl/LICENSE.txt` as downloaded:

> Creative Commons Attribution 4.0 International Public License
>
> By exercising the Licensed Rights (defined below), You accept and agree
> to be bound by the terms and conditions of this Creative Commons
> Attribution 4.0 International Public License ("Public License"). To the
> extent this Public License may be interpreted as a contract, You are
> granted the Licensed Rights in consideration of Your acceptance of
> these terms and conditions, and the Licensor grants You such rights in
> consideration of benefits the Licensor receives from making the
> Licensed Material available under these terms and conditions.

The full licence text ships with the download at `data/raw/ptbxl/LICENSE.txt`.

## Verified contents

Produced by `ml/src/verify_ptbxl.py`; full output in `docs/ptbxl_verification.txt`.

| Property | Expected | Observed | Status |
|---|---|---|---|
| ECG records | 21,799 | 21,799 | PASS |
| Unique patients | 18,869 | 18,869 | PASS |
| Columns | 27 (+ `ecg_id` index) | 27 (+ `ecg_id` index) | PASS |
| `strat_fold` values | 1–10 | 1–10 | PASS |
| `.dat` / `.hea` in `records100` | 21,799 each | 21,799 / 21,799 | PASS |
| `.dat` / `.hea` in `records500` | 21,799 each | not downloaded | excluded by choice |
| Blank cells in metadata | some expected | 207,475 | expected |

**On the blank cells.** 207,475 empty cells is not a failure. Height, weight,
`infarction_stadium`, and several free-text clinical fields are genuinely
optional in PTB-XL. The number is recorded here as observed, not corrected.

**On the expected counts.** The Arm C task brief circulated to the team quoted
21,837 records and 18,885 patients. Those figures are wrong for v1.0.3. The
dataset as published and as downloaded contains 21,799 and 18,869. The observed
numbers are reported here; no number was adjusted to match an expectation.

**Recordings per fold:** 2,173–2,198 per fold across folds 1–10 (near-uniform).

**Format:** 12-lead ECG (I, II, III, aVR, aVL, aVF, V1–V6), ~10 seconds per
recording, WFDB format. Provided at 100 Hz (`records100`) and 500 Hz
(`records500`).
**Key files:** `ptbxl_database.csv` (one row per recording, keyed by `ecg_id`),
`scp_statements.csv` (diagnostic code dictionary).
**Labels:** 71 SCP-ECG statements, collapsible into 5 diagnostic superclasses.

## Why records500 was not downloaded

`records500` holds the same 21,799 recordings at 500 Hz and accounts for roughly
2.4 GB of the dataset's ~3.0 GB. The planned tabular ingestion adapter derives
interval durations, amplitudes and HRV statistics, all of which are recoverable
from the 100 Hz signals. Excluding it was a deliberate disk-space decision, and
it is recorded here so that nobody later mistakes the absence for a failed
download. If a downstream stage genuinely needs 500 Hz, re-run the sync without
the `--exclude` flag; `aws s3 sync` will fetch only the missing files.

## CRITICAL — grouped records

**21,799 recordings come from only 18,869 patients.** 2,111 patients appear more
than once, and one patient contributes 10 separate recordings.

Any random row-wise split places the same patient in both training and testing.
The model then effectively sees the exam paper, and every reported metric becomes
meaningless. This is the leakage failure mode that `CLAUDE.md` names as the
number one way this project gets destroyed in questioning.

**Group key: `patient_id`.**
**Preferred split: the official `strat_fold` column (10 patient-wise folds built
by the dataset authors so that all of one patient's recordings stay together).**

This is the same shape of problem as Arm B (756 Parkinson's rows from 252
subjects, group key `id`). Two of the three arms have it.

## Pipeline isolation and limitations

- **Separate arm.** PTB-XL is never merged with the gene-expression or
  Parkinson's data. It exercises the same pipeline on a different modality; it
  does not extend the primary feature matrix.
- **An ingestion adapter is required and does not exist.** Raw waveforms are
  time series. Converting them to a tabular feature matrix (interval durations,
  amplitudes, HRV statistics) is specified but **not built**. Nothing downstream
  can run on this data today.
- **Not an early-detection cohort.** Recorded 1989–1996, one German clinical
  population, on equipment of that era. All subjects were clinically recorded,
  so this is not a healthy screening population and does not by itself
  demonstrate real-world early diagnosis.
- **Stretch goal.** Per `docs/DATA.md`, Arm C is cut without hesitation if the
  primary pipeline is unfinished.
- **Research prototype.** Not a diagnostic device. No clinical validation.

## Problems encountered

- **AWS CLI was not installed.** `aws` was not on PATH; installed
  `awscli 2.36.38` via Homebrew before the sync could run.
- **An earlier partial download landed in the wrong place.** A previous attempt
  had written the 100 Hz record folders directly to `data/raw/ptbxl/11000/`
  through `21000/`, with no `records100/` parent. The corrected sync created the
  proper `records100/` tree alongside them, leaving ~350 MB of duplicate data at
  non-standard paths. The 11 stray directories were deleted after confirming
  their contents were identical to the correctly-placed copies.
- **Branch naming.** Two earlier branches, `you/arm-c-ptbxl` and
  `you/arm-cptbxl` (the latter missing a hyphen), were created with the
  runbook's literal `you` placeholder instead of a real name. Work was redone on
  `Mili/arm-c-ptbxl` branched from a fresh `main`. The stray branches still
  exist and should be deleted by the lead.
- **Python version mismatch.** The `venv` in this repository runs Python 3.14.7,
  while `CLAUDE.md` pins the project to 3.11/3.12. pandas 3.0.5 imports and the
  verification runs correctly, so this did not block Arm C, but it is flagged
  for the lead as an environment inconsistency.
