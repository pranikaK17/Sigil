# Data Card — Arm B, Parkinson's Disease Classification

**Name:** Parkinson's Disease Classification
**Source:** UCI Machine Learning Repository, dataset 470
**URL:** https://archive.ics.uci.edu/dataset/470/parkinson+s+disease+classification
**Origin:** Sustained phonation recordings collected at the Department of Neurology, Cerrahpasa Faculty of Medicine, Istanbul University
**Downloaded:** 2026-09-02
**Downloaded by:** Aadya Singh
**File Path:** data/raw/parkinsons/pd_speech_features.csv
**DOI:** https://doi.org/10.24432/C5MS4X

**Required citation.** This dataset is CC BY 4.0, which *requires* attribution,
and this card previously carried neither a DOI nor a citation. The UCI page
names this paper:

> Sakar, C. O., Serbes, G., Gunduz, A., Tunc, H. C., Nizam, H., Sakar, B. E.,
> Tutuncu, M., Aydin, T., Isenkul, M. E., Apaydin, H. (2019). A comparative
> analysis of speech signal processing algorithms for Parkinson's disease
> classification and the use of the tunable Q-factor wavelet transform.
> *Applied Soft Computing* 74, 255–263.
> https://doi.org/10.1016/j.asoc.2018.10.022

**Verify the DOI and the citation against the live UCI page before either
ships** — neither has been checked yet. See `docs/REFERENCES.md`.

## Licence (verbatim)

> This dataset is licensed under a Creative Commons Attribution 4.0 International (CC BY 4.0) license. This allows for the sharing and adaptation of the datasets for any purpose, provided that the appropriate credit is given.

## Shape

- Recordings (rows): 756
- Subjects: 252
- Recordings per subject: 3
- Predictors: 753, all numeric (gender + 752 voice measurements)
  (the UCI page advertises "754 features"; that count includes the `id` column, which is an identifier and must not be used as a model predictor)
- Feature families: baseline, intensity, formant, bandwidth, vocal fold, MFCC, wavelet, TQWT
- Header: The CSV has a decorative feature-group header row above the real column names; read with `header=1`
- Group key: `id` (subject identifier)
- Class counts (rows): 564 Parkinson's (class 1), 192 healthy (class 0)
- Class counts (subjects): 188 Parkinson's subjects, 64 healthy subjects
- Missing values: 0 (no missing values, 0 non-numeric feature columns)

## Our task

Binary: Parkinson's vs healthy. Positive class is 1.

## Known limitations

- **Rows are grouped by person.** Each subject contributes three recordings. Splits must be made on subject `id`, never randomly by row. A row-level split lets the same person's voice appear in both training and test data, which would invalidate reported model performance.
- **Heavily imbalanced.** About 75% of rows are Parkinson's (564 PD rows vs 192 healthy rows; 188 PD subjects vs 64 healthy subjects), so overall accuracy is misleading. This arm must be evaluated on AUROC, sensitivity, specificity, and prevalence sweeps (see `docs/EVALUATION.md`).
- **Diagnosed patients, not early detection.** All participants in this dataset already have clinical diagnoses. This dataset alone does not prove real-world early disease detection before clinical diagnosis. Our contribution is marker-panel selection and risk stratification.
- **Voice features are not a clinical diagnostic test.** Nothing here is validated for medical diagnosis. The research-prototype disclaimer applies to every screen and report showing this arm.
