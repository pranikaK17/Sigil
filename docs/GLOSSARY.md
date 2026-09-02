# Glossary

| Term | Meaning |
|---|---|
| Feature | One measurement column |
| Label | The answer column |
| Fold | One of five splits; each patient is tested exactly once |
| Leakage | Accidental cheating — test information reaching the model |
| Overfitting | Memorising training data instead of learning a general rule |
| AUROC | Ranking quality. 0.5 chance, 1.0 perfect. Robust to imbalance. |
| AUPRC | Area under precision-recall. Better when positives are rare. |
| Sensitivity | Fraction of sick people caught |
| Specificity | Fraction of healthy people correctly cleared |
| PPV | Of those testing positive, fraction truly sick |
| Prevalence | How common the disease is in the tested population |
| Confidence interval | Range a score plausibly occupies. Overlapping intervals mean no claim. |
| Calibration | Whether a stated 70% actually happens 70% of the time |
| Brier score | Mean squared error of predicted probabilities |
| ECE | Expected calibration error |
| Baseline | The ordinary non-quantum method we compare against |
| Kernel | A similarity score between two patients |
| Gram matrix | The grid of all pairwise similarities |
| SVM | A classifier that needs only the similarity grid |
| Qubit | A bit that can be a mixture of 0 and 1 |
| Superposition | Being in that mixture |
| Entanglement | Two qubits linked so measuring one informs about the other |
| Gate | An operation that rotates a qubit |
| Circuit | A recipe of gates plus a measurement |
| Encoding | Turning patient numbers into rotation angles |
| Bandwidth (c) | Scaling factor on those angles. Dominates kernel quality. |
| Quantum kernel | Similarity computed via a quantum circuit |
| Projected quantum kernel | Our efficient version: one circuit per patient, O(n) not O(n^2) |
| Fidelity kernel | The naive version: one circuit per pair. Avoid. |
| Concentration | Failure where all similarities converge to one value |
| Barren plateau | Failure where training gradients vanish |
| QUBO | "Choose each item in or out to minimise a quadratic score" |
| Annealer | A quantum computer built for QUBO problems |
| VQC | A circuit that classifies directly, with trainable parameters |
| Parameterized circuit | A circuit with learnable parameters. Required by Deliverable 3. |
| Kernel-target alignment | Training those parameters so same-class patients look alike |
| SHAP | Per-prediction attribution to individual features |
| Conformal prediction | Abstention with a finite-sample coverage guarantee |
| OOD | Out of distribution — unlike anything in training |
| Pre-registration | Publishing the analysis plan before running it. Our sealed envelope. |
