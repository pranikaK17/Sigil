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

---

## The plain tier — what to say out loud

The table above is for us. This one is for a judge with no ML background, and
for the six of us saying the same thing in six different rooms.

**These sentences are shipped, not just documented.**
`frontend/components/Plain.tsx` renders the first six on screen, worded
identically, and `ml/tests/test_glossary_plain_tier.py` fails if the two drift
apart. Change a sentence here and the test tells you which screen still says
the old one.

| Term | The sentence | Never say |
|---|---|---|
| AUROC | "Given one sick and one healthy person, we rank the sick one higher 81 times in 100. Chance is 50." | "81% accurate" — it is a ranking, not an accuracy |
| Calibration error (ECE) | "When we say 70%, about 70 in 100 really do. This is how far off that promise runs on average." | "the model is well calibrated" without the number |
| PPV | "Of the people we flag, this many in 100 really do have something. The rest are a wasted follow-up." | "precision" |
| NPV | "Of the people we clear, this many in 100 really are clear. The rest go home wrongly reassured." | "we don't miss anyone" |
| Coverage | "We answer on this many patients in 100 and refuse on the rest, because a confident wrong answer is worse than no answer." | "the model is 90% confident" |
| Prevalence | "This many in 100 of the people in front of us actually have something. Everything else depends on it." | quoting a PPV without the prevalence it assumes |
| Abstention | "The model sits too close to the fence to call it, so it says so instead of guessing." | "the model detected an anomaly" — it measures distance from the decision boundary, not novelty |
| Shared failure | "How often the whole panel is wrong about the *same* patient. Twelve markers that fail together are worth about one marker." | "the markers are independent" — they are less correlated, not independent |
| Portfolio selection | "We pick markers the way you'd build an investment portfolio: not the twelve best, the twelve that don't fail on the same day." | — |
| Projected quantum kernel | "We run the circuit once per patient and compare the results, instead of once per pair of patients. Same comparison, thousands of times less work." | "faster quantum algorithm" |
| Sealed protocol | "We wrote down what would count as success, locked it with a hash, and published the hash before running anything." | "we pre-registered our results" — only arm A |
| Null result | "We ran the experiment, it came back showing no effect, and we are telling you." | burying it |
| Held out | "This patient was hidden from the model that scores them. Four of the five models trained on them; the fifth, the one we use, never saw them." | "test accuracy" |
