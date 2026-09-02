# Datasets — multi-modality plan

Supersedes the single-dataset framing in `DATA.md` for anything involving
modality B or C. `DATA.md` remains authoritative for dataset A's specifics.

## Why this document exists

The problem statement names three example areas — cancer, cardiovascular,
neurological — and `PROBLEM_STATEMENT.md` reads the brief as
**"the deliverable is a platform, not a disease detector."** A system
demonstrated on one RNA-Seq matrix has not satisfied that brief, however
good its numbers are. This document defines the datasets that prove
generality and the contract that lets them share one pipeline.

## The three arms

| Arm | Modality | Dataset | Shape | Status |
|---|---|---|---|---|
| **A** | Cancer / genomics | UCI 401 gene expression cancer RNA-Seq | 801 x 20,531 | **Sealed. Primary. Day 1 complete.** |
| **B** | Neurological | UCI 470 Parkinson's Disease Classification | 756 x 753 | Target: Day 5 |
| **C** | Cardiovascular | PTB-XL v1.0.3 (ECG -> tabular features) | 21,799 records | Stretch. Cut freely. |

**Arm A is not demoted and is not replaced.** `commitment/protocol.yaml` and
`artifacts/folds/fold_manifest.json` were sealed against it on Day 1. The seal
predating the results is the project's credibility mechanism. Re-pointing the
headline dataset now would either invalidate that seal or leave it dangling
against an abandoned arm. Any external advice to make a TCGA stage-labelled
cohort the primary dataset arrived too late to be actionable and should be
declined on those grounds, not on scientific ones.

Arm A's known weakness — anonymised gene names, near-ceiling classical
accuracy, tumour typing rather than early detection — is already stated openly
in `DATA.md` and `LIMITATIONS.md`. Arms B and C answer a different question
(does the platform generalise), not the same question again.

## Arm B — UCI 470, Parkinson's Disease Classification

The highest value-per-hour addition in the project. Recommended over every
cardiovascular tabular alternative.

| Property | Value |
|---|---|
| Source | UCI ML Repository, dataset 470 |
| URL | https://archive.ics.uci.edu/dataset/470/parkinson+s+disease+classification |
| Download | `from ucimlrepo import fetch_ucirepo; d = fetch_ucirepo(id=470)` |
| Samples x predictors | 756 x 753 (UCI advertises 754; that count includes the `id` column) |
| Subjects | 252 (188 PD, 64 healthy), **3 sustained /a/ phonations each** |
| Target | Binary, 1 = PD, 0 = healthy. ~75% positive |
| Feature families | baseline, intensity, formant, bandwidth, vocal fold, MFCC, wavelet, TQWT |
| Missing values | None |
| Licence | CC BY 4.0 |
| Credentialing | None |

**Why it fits.** 753 predictors on 756 samples is the same many-features/few-samples
regime that motivates the quantum kernel, at a size the 12-qubit circuit handles
unchanged. It is already tabular, so the ingestion adapter is close to trivial.
It covers the neurological modality the problem statement names, and it is rare
in student QML work — unlike Cleveland or WDBC, which `DATA.md` rejects for
exactly that reason.

**The one real hazard — grouped rows.** Three rows share a subject. A
stratified row-level split puts the same person's phonations in train and test,
which is textbook leakage and would be fatal under questioning. Arm B's fold
generation **must** split on `subject_id`, not row index. This is a genuine code
change, not a parameter: `ml/src/folds.py` needs a group-aware path, and
`ml/tests/test_no_leakage.py` needs an assertion that no subject id appears in
two splits of the same fold. Budget for it; do not discover it on Day 5.

Report class balance honestly: at ~75% positive, accuracy is close to
meaningless and the prevalence sweep in `EVALUATION.md` is doing the real work.

## Arm C — PTB-XL v1.0.3 (stretch)

| Property | Value |
|---|---|
| Source | PhysioNet, https://physionet.org/content/ptb-xl/1.0.3/ |
| Records / patients | 21,799 ECGs / 18,869 patients (v1.0.3 figures — pin the version) |
| Signals | 12-lead, 10 s, 500 Hz and 100 Hz, WFDB |
| Labels | 71 SCP-ECG statements -> 5 superclasses (NORM, MI, STTC, CD, HYP) |
| Folds | Official 10-fold patient-stratified `strat_fold` |
| Size | ~3 GB |
| Licence | CC BY 4.0 |
| Credentialing | **None.** PTB-XL is open; this is not MIMIC. |

**Cost.** Unlike arms A and B, PTB-XL is not tabular. It needs an adapter
turning waveforms into per-lead intervals, amplitudes and HRV statistics
(`wfdb` + `NeuroKit2`), producing a few hundred numeric features. That is a
day of work by someone who can debug, which on this team means the lead.

**Decision rule.** Arm C starts only if arm B is finished and the arm A
scoreboard is complete. It is on the `BUILD_PLAN.md` parking lot as
"second-modality adapter" and should be cut without argument if Day 6 is tight.
Two modalities across two disease areas already supports the platform claim;
three is polish.

**If a cardiovascular arm is wanted at lower cost**, the pooled heart-disease
set (918 unique rows after de-duplication, 11 common features) is open and
instantly tabular — but 11 features cannot feed a 300-candidate screen, so the
pipeline would run in a degenerate mode that showcases nothing. Prefer cutting
arm C over shipping it in that form.

## What we are not using

`DATA.md`'s rejection table stands unchanged: Cleveland and WDBC (too small,
overused), MIMIC-IV (credentialing plus CITI plus per-dataset DUA; PhysioNet
currently warns of review delays up to 45 days), UK Biobank / ADNI / PPMI
(applications measured in weeks). Add:

| Dataset | Why not |
|---|---|
| CODE-15% | ~46 GB across 18 HDF5 parts. Storage and preprocessing burden is fatal on free tiers. |
| TCGA-KIRC with AJCC stage | Scientifically the strongest task available — real gene symbols, genuine early-vs-late labels, pathway interpretation. Not reachable inside seven days without breaking the Day 1 seal. **Roadmap slide, not the build.** |

## Adapter contract

Every arm reaches stage 3 of `PIPELINE.md` through the same door. An adapter
lives at `ml/src/ingest_<arm>.py`, takes zero arguments, and writes:

- `artifacts/clean/<arm>/X.npy` — float matrix, samples as rows
- `artifacts/clean/<arm>/feature_names.json` — list of length `p`
- `artifacts/clean/<arm>/y.npy` — binary int labels
- `artifacts/clean/<arm>/groups.json` — group id per row, or `null` when rows
  are independent. Arm B populates this; arm A writes `null`.
- `artifacts/clean/<arm>/ingest_summary.json` — shape, class counts, missing
  fraction, source, download date

Requirements on an arm:

1. **At least 50 features.** The screen keeps `min(300, p)` candidates; below
   ~50 the QUBO has nothing to choose between and the demo is hollow.
2. **A binary target**, stated as which class is positive.
3. **A declared group key** or an explicit statement that rows are independent.
4. **Its own fold manifest** at `artifacts/folds/<arm>/fold_manifest.json`,
   generated once, read by everything. Rule 1 of `CLAUDE.md` becomes
   *one manifest per arm* — never one manifest per script.

Stages 3 through 14 are unchanged across arms. If an arm requires editing a
stage, that is a bug in the adapter, not a licence to fork the pipeline.

## Sealing arms B and C

`commitment/protocol.yaml` is sealed and must not be touched. Arms B and C get
a **separate, additionally sealed** file:

`commitment/protocol_addendum_arms.yaml` — written and hashed **before** arm B's
first result is computed, recording for each new arm: the dataset and version,
the positive class, the group key, the fold seed and split sizes, the primary
metric, and the abstention rule. Publish its hash the same way the original was
published, and never modify it afterwards.

Two sealed files with two timestamps is a stronger story than one, not a weaker
one — provided the second is sealed before the results it governs, and its git
history shows that. Seal it the moment the arm B adapter is written, before the
first run.

## Revised schedule impact

| Day | Change |
|---|---|
| 3 | Lead: add group-aware split path to `ml/src/folds.py`; extend `test_no_leakage.py` with the subject-overlap assertion. Small; do it while the QUBO runs. |
| 4 | Member (T2): `fetch_ucirepo(id=470)`, verify 753 predictors, verify 252 unique subjects and 3 rows each, write the arm B data card. No modelling. |
| 4 | Lead: write `ingest_parkinsons.py` to the adapter contract; write and seal `protocol_addendum_arms.yaml` before running anything. |
| 5 | Run the full pipeline on arm B. Two rows on the scoreboard, one per arm. |
| 6 | Arm C only if Day 5 closed clean. Otherwise parking lot. |
| 6 | Frontend: dataset selector on the scoreboard screen. Both arms real, no placeholders (rule 5). |

## What this buys in the room

The claim moves from *"we classified tumour types"* to *"the same twelve-marker
selection, the same twelve-qubit kernel and the same abstention rule run
unmodified on genomics and on voice-derived neurological features, and here are
both scoreboards against classical baselines on pre-sealed protocols."*

That is deliverable 5 of the official table — a platform — rather than one model
with a dashboard. It also makes the honest arm A verdict ("no significant
difference", per rule 7) land as a finding about QML rather than as a
disappointing result about our project.
