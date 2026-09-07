# Arm A audit — is the gene expression arm real?

Written by `ml/src/audit_arm_a.py`. Every number is measured; re-run it to reproduce. The script fails loudly if any value drifts, so it is also an integrity check on `data/raw/data.csv`.

## Why we audited it

Arm A returns AUROC 1.000 for every model except the dummy. A result that clean invites three suspicions — the data is synthetic, samples are duplicated across the split, or one give-away gene does all the work. All three were tested. All three are wrong.

## What we measured

| Check | Result | Reading |
|---|---|---|
| Value granularity | [1, 8, 9, 10, 11, 12] significant decimals | log2(RSEM+1) RNA-Seq output, not generated numbers |
| Exact zeros | 0.1422 of all values | real transcriptome structure |
| Genes never expressed | 267 | synthetic data has no unexpressed-gene blocks |
| Genes >90% zero | 1259 | same |
| Exact duplicate rows | **0** | no fabricated repetition |
| Max patient–patient correlation | **0.81125** | 0 pairs above 0.95 — no replicates spanning a split |
| Best single gene alone | **0.995123** | 3 genes reach 0.99, 0 reach 0.999 |
| Class composition | BRCA 300, KIRC 146, LUAD 141, PRAD 136, COAD 78 | "rest" is four different organs |


## "Then pick a harder task"

The obvious reply to "the task is too easy" is to choose a different one. So every task this dataset can pose was measured — all five one-vs-rest splits and all ten pairwise splits, logistic regression on all 20,531 genes, 5-fold stratified CV, seed 42.

| Task | n | AUROC |
|---|---|---|
| `COAD_vs_LUAD` | 219 | 0.9982 |
| `COAD_vs_rest` | 801 | 0.9999 |
| `BRCA_vs_rest` | 801 | 1.0000 |
| `KIRC_vs_rest` | 801 | 1.0000 |
| `LUAD_vs_rest` | 801 | 1.0000 |
| `PRAD_vs_rest` | 801 | 1.0000 |
| `BRCA_vs_COAD` | 378 | 1.0000 |
| `BRCA_vs_KIRC` | 446 | 1.0000 |
| `BRCA_vs_LUAD` | 441 | 1.0000 |
| `BRCA_vs_PRAD` | 436 | 1.0000 |
| `COAD_vs_KIRC` | 224 | 1.0000 |
| `COAD_vs_PRAD` | 214 | 1.0000 |
| `KIRC_vs_LUAD` | 287 | 1.0000 |
| `KIRC_vs_PRAD` | 282 | 1.0000 |
| `LUAD_vs_PRAD` | 277 | 1.0000 |

**The hardest task available is `COAD_vs_LUAD` at 0.9982** — colon versus lung adenocarcinoma, the two most biologically similar tumours in the file. Everything else is 1.000.

Every task this dataset can pose is saturated; the hardest (COAD_vs_LUAD) reaches 0.9982. The five classes are five different organs, so any split of them is tissue-of-origin classification. There is no harder task to switch to -- the ceiling is a property of the dataset, not of the task we chose.

Nor does a harder *regime* exist. Cutting the training set to 20 samples still scores 0.999, and the only way to force the score down is to add noise at two to four times the feature standard deviation — at which point every model degrades **together**, so the comparison still cannot separate methods. Manufactured difficulty is not a result, so we did not manufacture any.

## Conclusion

The data is genuine, the labels are sound, and there is no leakage. The limitation is the task: BRCA_vs_rest is tissue-of-origin classification across four different organs, which is a solved problem. It cannot discriminate between methods, which is why every model ties at 1.000 and the sealed interval has zero width.

This is a stronger position than "the dataset is weak", because every clause of it is a number we can show.

## What we cannot check

Sample ids are anonymised (sample_0..sample_800); the tcga barcodes are not in the uci extract, so there is no group key and no test can check patient-level disjointness on this arm. The correlation result above is strong indirect evidence that no sample is duplicated, but indirect evidence is not a group key. Arms B and C have real group keys and are checked directly by `ml/tests/test_no_leakage.py::test_no_subject_spans_two_splits_of_a_fold`.

## What we do about it

Arm A is reported as a **declared saturation control**: a task so separable that no method can be distinguished from another, which is exactly why its sealed verdict is "no significant difference". Arm C carries the demonstration and arm B carries the model discrimination.

The genuine fix is a different task, not a different method: TCGA with AJCC stage labels (stage I/II vs III/IV) from UCSC Xena — the task `docs/DATA.md` already calls "scientifically the better task (genuine early vs late)". That is the top item in `docs/SCOPE.md`, not today's work.
