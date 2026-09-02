# Pipeline

Fourteen stages. Stages 5, 6 and 7 are quantum; everything else is ordinary Python.

```
[1]  Ingestion         raw files          -> feature matrix X, labels y, manifest
[2]  Fold generation   X, y               -> fold_manifest.json (train/calib/test IDs)
[3]  Cleaning          X, fold            -> cleaned X per fold (fitted on train only)
[4]  Screening         cleaned X, fold    -> 300 candidates per fold
[5]  Panel selection   300 candidates     -> 12 markers per fold          [QUANTUM]
[6]  Encoding          12 markers         -> quantum state per patient    [QUANTUM]
[7]  Kernel            quantum states     -> n x n similarity matrix      [QUANTUM]
[8]  Classification    similarity matrix  -> decision scores
[9]  Calibration       scores, calib set  -> probabilities
[10] Risk tiers        probabilities      -> Low / Moderate / High + action
[11] Explanation       model, patient     -> per-marker attributions
[12] Abstention        probabilities      -> Confident / Uncertain / OOD
[13] Evaluation        all predictions    -> metrics, intervals, verdict
[14] Cost accounting   all runs           -> runtime and energy per model
```

## Stage detail

### 1 — Ingestion
Reads `data/raw/`. Validates row counts match between files, no duplicate IDs, prints class counts. **Halt on mismatch; never silently align.**

### 2 — Fold generation
Stratified 5-fold, seed 42. Within each training portion a further 75/25 split creates the calibration set used by stages 9 and 12.

Output: `artifacts/folds/fold_manifest.json` with three explicit ID lists per fold.

**This file is generated once and read by everything. No module generates its own split.** Enforced by `ml/tests/test_no_leakage.py`.

### 3 — Cleaning
In order: median imputation with an added missingness-fraction column; clipping at 1st/99th percentile; removal of near-zero-variance columns; z-score standardisation.

**All statistics computed on the training fold only**, then applied to calibration and test.

Records counts of imputed, clipped, dropped for the Data Quality panel.

### 4 — Screening
ANOVA F-statistic ranking within each training fold, keeping the top 300. The selection optimiser cannot handle 20,531 binary variables in our compute budget.

**Performed independently per fold.** Candidate sets will differ between folds — this is correct. Identical sets would indicate leakage.

### 5 — Panel selection (quantum)
Select 12 from 300 that are individually informative and do not fail on the same patients.

Construction:
- **Strength `s`** (length 300): single-feature logistic regression, 3-fold CV, `s[i] = 2 * |AUROC - 0.5|`
- **Error matrix `L`** (n x 300): per-sample log-loss under each single-feature model
- **Overlap `O`** (300 x 300): absolute Pearson correlation between columns of `L`, diagonal zeroed

This is the shared-failure quantity, and it is the point. Two markers can be weakly correlated and still fail on the same subpopulation. Simultaneous failure is what breaks a deployed panel.

Objective, over binary `x`:

```
minimise  -alpha * s'x  +  beta * x'Ox  +  gamma * (sum(x) - 12)^2
```

alpha = beta = 1.0; gamma = `2 * (alpha*max(s) + beta*max(O)*12)` so the cardinality constraint dominates.

Solver: `neal.SimulatedAnnealingSampler`, 500 reads. The identical QUBO runs on real annealing hardware or QAOA without reformulation.

**Stability requirement:** 20 different seeds must yield a substantially overlapping panel. Selection frequency per marker is recorded.

Borrowed from Markowitz portfolio optimisation (1952) — expected return maps to strength, covariance to shared error.

### 6 — Encoding (quantum)
12 qubits. Each standardised marker value, scaled by bandwidth `c`, becomes a Y-rotation. A linear CZ chain follows so the state captures interactions between adjacent markers.

**Bandwidth `c` is swept over {0.05, 0.1, 0.2, 0.4, 0.7, 1.0}** and selected on training-fold performance. This hyperparameter frequently dominates the choice of feature map; omitting the sweep is a common cause of spuriously poor quantum results.

Trainable variant: additional RZ/RY rotations with learnable theta, shape (2, 12, 2), trained by kernel-target alignment. Satisfies the parameterized-circuits requirement. **Trained on training fold only.**

### 7 — Kernel (quantum)
Each patient passes through the circuit **once**; Pauli X/Y/Z expectation values per qubit give a 36-dimensional classical projection. Pairwise similarity = `exp(-gamma * d^2)` over those projections.

**O(n) circuit evaluations, not O(n^2).** The naive fidelity kernel needs ~45,000 runs for 300 patients instead of 300. The projected formulation is faster and more resistant to exponential concentration.

Cached to `artifacts/grams/fold_k/pqk.npz` with `c`, `gamma`, seed. **Computed once, read thereafter.**

### 8 — Classification
- Primary: `SVC(kernel='precomputed')` on the cached Gram matrix
- Second quantum arm: VQC, 8 qubits, 3 strongly-entangling layers, 40 Adam steps
- Classical baselines: logistic, linear SVM, RBF SVM, random forest, stratified dummy — **all on the same 12 markers and the same folds**, so the comparison isolates the kernel's contribution
- PCA arm: 12 components, same classical models. Satisfies the dimensionality-reduction requirement and supports the argument that selection is preferable for deployment (a principal component cannot be ordered as a lab test)

### 9 — Calibration
Sigmoid (Platt) fitted on the held-out calibration split. Outputs probabilities, reliability diagram, expected calibration error, Brier score.

Required because Deliverable 4 asks for probability scores. A model can rank well while producing badly miscalibrated percentages; ranking metrics do not detect this.

### 10 — Risk stratification

| Probability | Tier | Action |
|---|---|---|
| < 0.20 | Low | Routine screening interval |
| 0.20-0.60 | Moderate | Repeat testing in six months |
| > 0.60 | High | Refer for confirmatory testing |
| (abstained) | Insufficient evidence | Clinician review |

Thresholds are configurable and recorded in the committed protocol.

### 11 — Explanation
SHAP over the 12 markers, background from training data only.

**Every output carries: "model influence, not biological cause."**

Secondary artefact: paired correlation heatmaps — naive top-12 beside the selected panel, identical colour scale.

### 12 — Abstention
Hold out the calibration split; non-conformity score = 1 minus predicted probability of the true class; threshold at the ceil((m+1)*target)/m quantile. Exceeding it means refuse.

OOD detection computed separately from mean kernel similarity to training, reported as a distinct state.

**Validation:** sweep target 70%-95%, plot requested against achieved coverage. Points near the diagonal is the evidence the guarantee is real.

**Always report abstention rate alongside accuracy on answered cases.** Accuracy on a filtered subset is not comparable to accuracy on the full set.

### 13 — Evaluation
See `EVALUATION.md`.

### 14 — Cost accounting
CodeCarbon wrapping each training and inference run. Reports wall-clock seconds and estimated energy per model.

**Quantum kernel construction time is the dominant cost and must be included**, not excluded as pre-processing.
