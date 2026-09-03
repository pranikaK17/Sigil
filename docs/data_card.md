# Data Card — Arm A, Gene Expression Cancer RNA-Seq

**Name:** gene expression cancer RNA-Seq
**Source:** UCI Machine Learning Repository, dataset 401
**URL:** https://archive.ics.uci.edu/dataset/401/gene+expression+cancer+rna+seq
**DOI:** 10.24432/C5R88H
**Donated by:** Samuele Fiorini
**Date donated:** 2016-06-08
**Origin:** Random extraction from the TCGA Pan-Cancer Atlas
**Downloaded:** 2026-09-02
**Downloaded by:** the lead, via `ml/src/fetch_data.py` (the download half of D1/M3
was automated because D2/M1 could not start without data)
**File path:** `data/raw/data.csv`, `data/raw/labels.csv` (NOT committed —
excluded via the `.gitignore` line `data/raw/`)

## Licence (verbatim)

Quoted exactly as it appears on the UCI dataset page:

> This dataset is licensed under a Creative Commons Attribution 4.0
> International (CC BY 4.0) license. This allows for the sharing and
> adaptation of the datasets for any purpose, provided that the appropriate
> credit is given.

Attribution is therefore required in anything we publish or present. The
underlying data originates from the TCGA Pan-Cancer Atlas and credit is owed
to that project as well as to the UCI donor.

## Required citation (verbatim)

The attribution string given on the UCI dataset page. Use it exactly as
written, in the deck, the report and any published artefact:

> Fiorini, S. (2016). gene expression cancer RNA-Seq [Dataset]. UCI Machine
> Learning Repository. https://doi.org/10.24432/C5R88H.

**Verified against the live UCI page on 2026-09-03.** The licence block and
this citation were re-read from
`https://archive.ics.uci.edu/dataset/401/gene+expression+cancer+rna+seq` and
match character for character. Nothing in either block is paraphrased.

## Shape

Every number below is read from `artifacts/clean/ingest_summary.json`, produced
by `ml/src/ingest.py`. None was typed by hand.

- Patients: 801
- Features: 20,531
- Feature type: RNA-Seq expression, log-transformed, anonymised as
  `gene_0` … `gene_20530`
- Classes: BRCA, KIRC, LUAD, PRAD, COAD
- Class counts: BRCA 300 · KIRC 146 · LUAD 141 · PRAD 136 · COAD 78
- Missing values: **0** (no missing cells anywhere in the matrix)
- Constant columns: 267 of 20,531
- Sample IDs: `sample_0` … `sample_800`

Because there are no missing cells, the imputation stage reports 0 imputed on
every fold. That zero is the imputer working on clean data, not a broken
imputer — a distinction worth knowing before someone reports it as a bug.

## Our task

BRCA vs rest (binary). Positive class is BRCA: 300 positive, 501 negative,
37.5% prevalence, and that ratio holds in every split of every fold.

## Known limitations

- **Gene names are anonymised.** No pathway or biological interpretation is
  possible from this data. SHAP output here is model influence, never
  biological cause.
- **The task is saturated.** This is measured, not estimated: on the selected
  12-marker panel, logistic regression, linear SVM, RBF SVM and the PCA arm all
  score **exactly AUROC 1.000** on all five folds, and random forest 0.999953.
  The stratified dummy scores 0.487, so this is genuine separability rather
  than leakage. There is no headroom, so the sealed primary comparison — a
  quantum-versus-classical AUROC difference whose 95% interval must exclude
  zero — cannot return a positive result on this arm. See blocker 1 in
  [PROGRESS.md](../PROGRESS.md).
- **All patients are already diagnosed.** This is tumour typing, not early
  detection. The dataset cannot demonstrate detection before clinical
  diagnosis, whatever the metrics say.
- **Roughly balanced; real screening populations are not.** At 37.5%
  prevalence the arithmetic of positive predictive value is far kinder than in
  a screening setting. This is why the prevalence sweep at 0.1%, 1%, 5% and 20%
  is in the sealed protocol.
- **Not a clinical diagnostic.** Nothing built on this data is validated for
  medical use. The research-prototype disclaimer applies to every screen and
  every report showing this arm.
