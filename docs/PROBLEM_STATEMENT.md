# Problem Statement — SIH26139

**Organisation:** Egreen Quanta · **Theme:** MedTech/BioTech/HealthTech · **Category:** Software

## Background (verbatim)

Early and accurate detection of diseases significantly improves treatment outcomes and reduces healthcare costs. Classical machine learning models have achieved notable success in medical diagnosis; however, they often face limitations when dealing with high-dimensional, noisy, and complex biomedical data (e.g. genomics, medical imaging, and electronic health records).

Quantum machine learning offers the potential to capture intricate patterns through quantum superposition and entanglement. Due to current hardware constraints, a hybrid quantum-classical approach provides a practical pathway to leverage quantum advantages while remaining executable on existing quantum simulators and near-term quantum devices.

## Description (verbatim)

Design and develop a hybrid quantum machine learning platform for early disease detection. The platform will integrate classical pre-processing and feature engineering with quantum-enhanced learning models (such as quantum support vector machines, quantum neural networks, or variational quantum classifiers). It will be applied to biomedical datasets for the early identification of diseases (e.g. cancer, cardiovascular disorders, or neurological conditions). The system should support data ingestion, hybrid model training, prediction, explainability, and performance evaluation against purely classical baselines.

## Objectives

1. Design a hybrid quantum-classical machine learning architecture suitable for early disease detection.
2. Develop quantum-enhanced classification/regression models that can process high-dimensional biomedical data.
3. Improve detection accuracy, sensitivity, and specificity compared with classical machine learning baselines.
4. Ensure the platform is scalable, interpretable, and compatible with near-term quantum hardware and simulators.
5. Incorporate data pre-processing, feature selection, and model explainability modules.
6. Benchmark the hybrid approach against classical models in terms of accuracy, computational efficiency, and generalization performance.

## Delivery Table (official)

| # | Deliverable | Key Components |
|---|---|---|
| 1 | Data Pre-processing & Feature Engineering Module | Data cleaning, normalization, dimensionality reduction, feature selection, handling of missing/noisy data |
| 2 | Hybrid Quantum-Classical Architecture | Classical front-end, quantum processing unit (QPU/simulator), data encoding |
| 3 | Quantum Machine Learning Models | VQC, Quantum SVM, Quantum Neural Network or equivalent, parameterized quantum circuits |
| 4 | Prediction & Decision Support Module | Disease probability scores, early risk stratification, threshold tuning for sensitivity/specificity |
| 5 | Software Platform / Prototype | UI or API, dataset upload, model training & evaluation dashboard, result visualization |

Metrics per deliverable are in `EVALUATION.md`.

## How we interpret it

**The deliverable is a platform, not a disease detector.** Cancer, cardiovascular and neurological conditions are given as examples. A system that only works on one dataset has not satisfied the brief.

**Objective 3 cannot be promised.** The published literature does not support a claim that QML outperforms classical ML on clinical data. We treat this objective as a *measurement requirement*: the platform measures accuracy, sensitivity and specificity against classical baselines under a leakage-free protocol and reports whether any difference is statistically real.

**"Early detection" is addressed through risk stratification.** We do not claim to detect disease before a clinician could. Deliverable 4 asks for early risk stratification, and that is what we build — calibrated probabilities in risk tiers, from a panel small enough to run on people who feel well.

## The real-world problem

Early detection fails for economic reasons, not scientific ones. A 20,531-transcript assay costs hundreds of dollars and needs a sequencing facility, so it is never given to asymptomatic people. A twelve-marker panel is cheap enough for population screening.

**The bottleneck is panel size and cost, not model accuracy.**

Secondary problem: selecting the twelve individually strongest markers usually yields twelve markers reflecting the same biological process. In a patient where that process behaves atypically, all twelve fail at once. Redundancy, not weakness, breaks small panels.
