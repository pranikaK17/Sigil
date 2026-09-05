# Verdict

Written by `ml/src/significance.py`. Every number here comes from a metrics file in `artifacts/results/`; nothing is typed by hand.

## The sealed decision rule

> We claim an advantage ONLY if the 95% confidence interval of the AUROC difference excludes zero. Otherwise we report no significant difference.

Sealed comparison: `quantum_svm_trained` minus `rbf_svm`, paired bootstrap, 2000 resamples, seed 42.

## Arm A — gene expression (TCGA)

**The sealed comparison has no result.**

The sealed comparison names quantum_svm_trained, which was never scored because the trainable circuit was cut from the build. The sealed test therefore has no result. This is a declared deviation from commitment/protocol.yaml, which is unchanged.

The nearest computable comparison, `quantum_svm_fixed` minus `rbf_svm`, is reported instead and is **not** the sealed test:

The AUROC difference is 0.0000 with a 95% interval of [0.0000, 0.0000], which includes zero. Under the sealed decision rule we report no significant difference.

| Model | AUROC | 95% CI |
|---|---|---|
| `dummy` | 0.4867 | [0.4534, 0.5205] |
| `logistic_regression` | 1.0000 | [1.0000, 1.0000] |
| `linear_svm` | 1.0000 | [1.0000, 1.0000] |
| `rbf_svm` | 1.0000 | [1.0000, 1.0000] |
| `random_forest` | 1.0000 | [0.9998, 1.0000] |
| `pca12_rbf_svm` | 1.0000 | [1.0000, 1.0000] |
| `quantum_svm_fixed` | 1.0000 | [1.0000, 1.0000] |

## What this does and does not prove

The seal fixes the protocol before the results, so the comparison cannot have been chosen after seeing the numbers. It does not prove the models are good, that the datasets are representative, or that any of this is ready for clinical use. See `docs/LIMITATIONS.md`.

`commitment/protocol.yaml` has not been edited. Where the build departed from it, the departure is stated above rather than absorbed.
