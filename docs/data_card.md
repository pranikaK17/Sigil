# Data Card

Fill this in on Day 1. Quote the licence verbatim — never paraphrase.

**Name:** Gene Expression Cancer RNA-Seq
**Source:** UCI Machine Learning Repository, dataset 401
**Origin:** Random extraction from the TCGA Pan-Cancer Atlas
**Downloaded:** TBD
**Downloaded by:** TBD

## Licence (verbatim)

> PASTE EXACT TEXT HERE

## Shape

- Patients: 801
- Features: 20,531
- Feature type: RNA-Seq expression, log-transformed, anonymised as gene_0 … gene_20530
- Classes: BRCA, KIRC, COAD, LUAD, PRAD
- Class counts: TBD
- Missing values: TBD

## Our task

BRCA vs rest (binary).

## Known limitations

- Gene names anonymised — no pathway interpretation possible
- Classical baselines already exceed 0.99 accuracy — little headroom
- All patients already diagnosed — tumour typing, not early detection
- Roughly balanced; real screening populations are not
