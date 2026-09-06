# Verdict

Written by `ml/src/significance.py`. Every number here comes from a metrics file in `artifacts/results/`; nothing is typed by hand.

## The sealed decision rule

> We claim an advantage ONLY if the 95% confidence interval of the AUROC difference excludes zero. Otherwise we report no significant difference.

Sealed comparison: `quantum_svm_trained` minus `rbf_svm`, paired bootstrap, 2000 resamples, seed 42.

## Arm A — gene expression (TCGA)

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
| `quantum_svm_trained` | 1.0000 | [1.0000, 1.0000] |
| `vqc` | 0.9469 | [0.9310, 0.9619] |

## Arm B — Parkinson's voice

The quantum arm is ahead by 0.0077 AUROC and the 95% interval [0.0041, 0.0115] excludes zero.

### This is not a quantum-advantage result

The sealed rule compares the quantum arm against one named classical model. On this arm `quantum_svm_trained` ranks **4 of 8**, and `random_forest` scores 0.8094 against the quantum arm's 0.7748 — a lead of +0.0345, about 4x the sealed margin.

Passing the sealed test against that one comparator is what the protocol asked. It is not the same as being the best model, and reporting it as though it were would not survive questioning.

| Model | AUROC | 95% CI |
|---|---|---|
| `dummy` | 0.4659 | [0.4312, 0.5010] |
| `logistic_regression` | 0.8028 | [0.7661, 0.8373] |
| `linear_svm` | 0.7996 | [0.7621, 0.8342] |
| `rbf_svm` | 0.7671 | [0.7249, 0.8092] |
| `random_forest` | 0.8094 | [0.7717, 0.8452] |
| `pca12_rbf_svm` | 0.7642 | [0.7217, 0.8059] |
| `quantum_svm_fixed` | 0.7745 | [0.7334, 0.8157] |
| `quantum_svm_trained` | 0.7748 | [0.7341, 0.8164] |

## Arm C — PTB-XL ECG

The quantum arm is ahead by 0.0030 AUROC and the 95% interval [0.0022, 0.0037] excludes zero.

### This is not a quantum-advantage result

The sealed rule compares the quantum arm against one named classical model. On this arm `quantum_svm_trained` ranks **3 of 9**, and `pca12_rbf_svm` scores 0.8314 against the quantum arm's 0.8089 — a lead of +0.0225, about 8x the sealed margin.

Passing the sealed test against that one comparator is what the protocol asked. It is not the same as being the best model, and reporting it as though it were would not survive questioning.

| Model | AUROC | 95% CI |
|---|---|---|
| `dummy` | 0.5016 | [0.4950, 0.5083] |
| `logistic_regression` | 0.7955 | [0.7900, 0.8016] |
| `linear_svm` | 0.7953 | [0.7897, 0.8014] |
| `rbf_svm` | 0.8059 | [0.8001, 0.8118] |
| `random_forest` | 0.8119 | [0.8064, 0.8174] |
| `pca12_rbf_svm` | 0.8314 | [0.8261, 0.8367] |
| `vqc` | 0.5555 | [0.5478, 0.5633] |
| `quantum_svm_fixed` | 0.8088 | [0.8033, 0.8146] |
| `quantum_svm_trained` | 0.8089 | [0.8033, 0.8146] |

## What this does and does not prove

The seal fixes the protocol before the results, so the comparison cannot have been chosen after seeing the numbers. It does not prove the models are good, that the datasets are representative, or that any of this is ready for clinical use. See `docs/LIMITATIONS.md`.

`commitment/protocol.yaml` has not been edited. Where the build departed from it, the departure is stated above rather than absorbed.
