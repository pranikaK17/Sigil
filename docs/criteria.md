# Criteria Traceability

Fill in the middle column as work lands. An empty row on Day 5 is an alarm.

| # | Requirement | File that proves it | Done |
|---|---|---|---|
| D1 | Data cleaning, normalization | artifacts/results/data_quality.json | [ ] |
| D1 | Dimensionality reduction | artifacts/results/metrics.json (pca12 arm) | [ ] |
| D1 | Feature selection | artifacts/panels/fold_*.json | [ ] |
| D1 | Missing/noisy data handling | artifacts/results/robustness.json (noise) | [ ] |
| D2 | Classical front-end | backend/ + frontend/ | [ ] |
| D2 | QPU/simulator | ml/src/quantum_kernel.py | [ ] |
| D2 | Data encoding | ml/src/quantum_kernel.py | [ ] |
| D3 | Quantum SVM | artifacts/results/metrics.json | [ ] |
| D3 | VQC | artifacts/results/vqc.json | [ ] |
| D3 | Parameterized circuits | artifacts/grams/*/theta_trained.npz | [ ] |
| D4 | Probability scores | artifacts/results/calibration.json | [ ] |
| D4 | Early risk stratification | frontend /predict | [ ] |
| D4 | Threshold tuning | frontend /threshold | [ ] |
| D5 | UI | frontend/ | [ ] |
| D5 | Dataset upload | /api/dataset | [ ] |
| D5 | Training & evaluation dashboard | /api/train + Live Train mode | [ ] |
| D5 | Result visualization | all screens | [ ] |
| ES | Explainability | artifacts/shap/fold_*.json | [ ] |
| O3 | Sensitivity/specificity vs baselines | artifacts/results/metrics.json | [ ] |
| O4 | Scalable | artifacts/results/robustness.json (scaling) | [ ] |
| O6 | Computational efficiency | metrics.json (energy, runtime) | [ ] |
| O6 | Generalization | second-modality run | [ ] |
