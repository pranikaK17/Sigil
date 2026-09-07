# Evaluation

This protocol is what makes the project survive expert questioning. It is committed in `commitment/protocol.yaml` before any experiment runs.

## Splitting

Stratified 5-fold using the committed fold manifest. **All fitting occurs strictly within training folds** — imputation statistics, standardisation, screening, panel selection, bandwidth tuning, circuit parameters, SHAP background, calibration.

`ml/tests/test_no_leakage.py` asserts no ID appears in two groups and every patient is tested exactly once.

## Metrics

**Primary:** AUROC.

**Secondary:** AUPRC; sensitivity at fixed specificity; specificity at fixed sensitivity; F1; expected calibration error; Brier score.

**Never headline raw accuracy.** It is misleading under class imbalance.

## Uncertainty and significance

- 2,000-resample bootstrap for 95% confidence intervals on every metric
- **Paired comparison:** identical bootstrap indices across competing models
- **Decision rule, committed in advance:** an advantage is claimed only if the 95% interval of the AUROC difference excludes zero. Otherwise report no significant difference.

## Robustness suite

**Noise injection** — 5%, 10%, 20% of test values hidden at random plus Gaussian noise; AUROC retention curve for both arms.

**Label permutation** — shuffle labels, re-run the full pipeline. AUROC must collapse to ~0.5. This is the direct empirical test for leakage.

**Marker dropout** — each of the 12 removed in turn and replaced by its training mean; loss recorded per marker. Answers "what if a clinic can only run nine?"

**Qubit scaling** — circuit construction time and kernel variance at 4, 6, 8, 10, 12, 16 qubits. Declining variance indicates exponential concentration, a known quantum-kernel failure mode. Measuring it is itself a contribution.

## Prevalence adjustment

PPV recomputed at 0.1%, 1%, 5%, 20% prevalence using measured sensitivity and specificity.

The dataset is roughly balanced; a screening population is not. At 1% prevalence, a test with 90% sensitivity and 90% specificity yields PPV around 8% — most positives are false alarms. This is arithmetic, not a model defect, and it is the substantive justification for risk tiers and abstention rather than a binary diagnosis.

**Highest value-per-hour analysis in the project.**

## Metrics by deliverable

| Deliverable | Metrics reported |
|---|---|
| 1 Preprocessing | % imputed, % clipped, columns dropped, variance explained (PCA), panel stability across folds, AUROC retention under damage |
| 2 Architecture | Circuit depth, qubit count, encoding time per patient, simulator-vs-hardware gap, end-to-end runtime |
| 3 QML models | AUROC, AUPRC, sensitivity, specificity, F1, kernel alignment before/after training, convergence |
| 4 Decision support | Calibration error, Brier score, tier distribution, PPV/NPV at operating point and across prevalence, abstention rate, accuracy on answered cases |
| 5 Platform | Screens functional offline, live-train wall-clock, every displayed number traceable to a file |

## Reporting a null result

A null result under a committed protocol is a valid finding.

Expected phrasing: *the effect was X, with a 95% interval of [lo, hi], which includes zero; no claim of superiority is made.*

The honest position, which belongs in the presentation, is one we can state from
**our own measurements** rather than from a citation:

> On the arm carrying our comparison, the quantum model ranks 3rd of 9 and is
> beaten by PCA-12 with an RBF SVM by 7.5x the sealed margin.

That sentence needs no reference and cannot be disputed from the audience.

**Removed 2026-09-06:** this paragraph previously cited "a 2025 systematic review
in npj Digital Medicine [that] screened 4,915 papers and found no consistent
evidence of quantum utility in digital health", carrying its own instruction to
verify it before quoting. That verification was never done, so the citation is
gone rather than repeated. An unverifiable statistic is the one thing an
audience can disprove from a phone. See `docs/REFERENCES.md`.
