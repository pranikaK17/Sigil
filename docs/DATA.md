# Data

## Primary dataset

**Gene Expression Cancer RNA-Seq** — UCI Machine Learning Repository, dataset 401.
A random extraction from the TCGA Pan-Cancer Atlas (PANCAN).

**Licence:** CC BY 4.0. The exact wording must be quoted verbatim in `docs/data_card.md`. Never paraphrase a licence.

| Property | Value |
|---|---|
| Rows (patients) | 801 |
| Columns (features) | 20,531 |
| Feature type | RNA-Seq expression, continuous, log-transformed (RSEM normalised) |
| Feature names | Anonymised as `gene_0` … `gene_20530` |
| Classes | BRCA, KIRC, COAD, LUAD, PRAD |
| Class balance | Imbalanced; BRCA largest, COAD smallest |
| Missing values | Few to none; cleaning handles them regardless |
| Files | `data/raw/data.csv`, `data/raw/labels.csv` |

## Our task

**Binary: BRCA vs rest.** Binary keeps AUROC, sensitivity and specificity unambiguous and keeps circuits small. Five-class is an optional extension only after the binary pipeline is stable.

## Why this dataset

- Sits in the many-features/few-samples regime where quantum kernels have their strongest theoretical case
- One-click download, no credentialing
- Published classical baseline (~0.999 accuracy) so we know the bar
- 20,531 to 12 is a visually dramatic and genuinely meaningful reduction

## Limitations — state these openly

**Gene names are anonymised.** No mapping to pathways or gene symbols is possible. Biological interpretation is out of scope for this version.

**Near-ceiling classical performance.** Classical models exceed 0.99. There is almost no headroom, so raw accuracy is a poor comparison axis. We compete on panel size, panel diversity, calibration, robustness under noise, and cost.

**This is tumour-type classification, not early detection.** All patients already have a diagnosis. We address this by framing our contribution as marker-panel design supporting screening, and by outputting risk tiers rather than diagnoses.

**Balanced relative to reality.** A real screening population has far lower prevalence. This is exactly why the prevalence sweep exists — see `EVALUATION.md`.

## Second dataset (generalisation, stretch goal)

**PTB-XL** (PhysioNet) — 21,799 twelve-lead ECGs, 18,869 patients, 500 Hz, 5 diagnostic superclasses. CC BY 4.0, no credentialing, ships with official patient-wise folds.

Requires an adapter converting signals to a tabular feature matrix (interval durations, amplitudes, HRV statistics). Everything downstream is unchanged. Cut if the primary pipeline isn't finished.

## Datasets explicitly rejected

| Dataset | Why not |
|---|---|
| UCI Cleveland Heart Disease | 303 rows; too small for meaningful intervals, and used in a very large fraction of student QML projects |
| Wisconsin Breast Cancer | Same problem; the canonical overused QML demo dataset |
| MIMIC-IV | PhysioNet credentialing + CITI training + per-dataset DUA; days to a week. Unacceptable schedule risk. |
| UK Biobank, ADNI, PPMI | Application processes measured in weeks to months |
| TCGA with stage labels | Scientifically the better task (genuine early vs late), but requires sourcing expression with intact barcodes from UCSC Xena or GDC and joining to clinical annotation. Deferred — highest-value future extension. |

## Data card

`docs/data_card.md` must record: source, verbatim licence, download date, shape, class counts, and known limitations. Written on Day 1.
