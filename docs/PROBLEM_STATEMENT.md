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

## The link map — which objective each part of the chain answers

The five links in [PITCH.md](PITCH.md) are not a parallel structure we invented
next to the brief; each one exists because an objective or a deliverable asks
for it. This table is the mapping, and it is the answer to *"where in your
platform is objective 4?"*.

| # | Link | Objectives | Deliverables | Screen |
|---|---|---|---|---|
| 1 | Screening needs a **cheap** test | 1, 5 | 1 | `/dataset` |
| 2 | A panel must not **fail together** ← flagship | 2, 5 | 1, 3 | `/markers`, `/early` |
| 3 | Quantum similarity must be **affordable** | 2, 4, 6 | 2, 3 | `/quantum`, `/run` |
| 4 | A screening tool must **know when to shut up** | 3, 5 | 4, 5 | `/screening`, `/clinic`, `/predict`, `/threshold` |
| 5 | None of it counts unless it is **trustworthy** | 3, 6 | — | `/envelope`, `/scoreboard`, `/robustness`, `/limitations` |

Read the other way, so no objective is left without a home:

| Objective | Where it is answered | Honest status |
|---|---|---|
| 1 · hybrid architecture | Link 3 — classical front end, quantum kernel, classical SVM. `docs/ARCHITECTURE.md` | Built, three arms |
| 2 · quantum models on high-dimensional data | Links 2 and 3 — QUBO over 20,531 features, projected kernel on 12 qubits | Built |
| 3 · improve accuracy vs classical | Link 5 — measured, not promised. See below | **Measured, and it did not win.** Reported as such |
| 4 · scalable, interpretable, near-term compatible | Link 3 — `scaling.json` widths 4–12; the QUBO runs on annealing hardware unmodified | Built; **no hardware run completed** |
| 5 · pre-processing, feature selection, explainability | Links 1, 2 and 4 — cleaning, QUBO, SHAP and occlusion | Built |
| 6 · benchmark accuracy, efficiency, generalisation | Link 5 — sealed protocol, nine models, bootstrap CIs | Built; **efficiency is circuit evaluations and runtime, never energy** |

Every measured number behind this table lives in PITCH.md's claims registry and
nowhere else. Per-criterion traceability is in [criteria.md](criteria.md), whose
rows carry the same link numbers.

## How we interpret it

**The deliverable is a platform, not a disease detector.** Cancer, cardiovascular and neurological conditions are given as examples. A system that only works on one dataset has not satisfied the brief.

**Objective 3 cannot be promised.** The published literature does not support a claim that QML outperforms classical ML on clinical data. We treat this objective as a *measurement requirement*: the platform measures accuracy, sensitivity and specificity against classical baselines under a leakage-free protocol and reports whether any difference is statistically real.

**"Early detection" is addressed through risk stratification.** We do not claim to detect disease before a clinician could. Deliverable 4 asks for early risk stratification, and that is what we build — calibrated probabilities in risk tiers, from a panel small enough to run on people who feel well.

## The real-world problem

Early detection fails for economic reasons, not scientific ones. A 20,531-transcript assay costs hundreds of dollars and needs a sequencing facility, so it is never given to asymptomatic people. A twelve-marker panel is cheap enough for population screening.

**The bottleneck is panel size and cost, not model accuracy.**

Secondary problem: selecting the twelve individually strongest markers usually yields twelve markers reflecting the same biological process. In a patient where that process behaves atypically, all twelve fail at once. Redundancy, not weakness, breaks small panels.
