# Limitations

Every claim the project makes must survive questioning. This file is the reference for what we may and may not say.

## What this is not

- **Not a diagnostic device.** Research and screening-design prototype.
- **Not clinically validated.** That requires a prospective trial, out of scope.
- **Not a claim of quantum advantage.** We measure; we do not assume.
- **Not a causal claim.** Selected markers are model-influential, not established causes.

## Known weaknesses

**Dataset is tumour-type classification, not early detection.** All patients are already diagnosed. We address early detection through risk stratification, not by claiming earlier diagnosis.

**Gene identifiers are anonymised.** No pathway or biological interpretation possible.

**Classical baselines already exceed 0.99.** Little headroom for demonstrating advantage. We compete on panel size, diversity, calibration, robustness and cost.

**Dataset is roughly balanced; real screening is not.** See the prevalence analysis for what that does to PPV.

**Quantum ran in simulation, and only in simulation.** Every quantum component ran in exact statevector simulation (`qiskit.quantum_info.Statevector`). A hardware run was **attempted and not completed** — there was no `QISKIT_IBM_TOKEN` in the environment. `artifacts/results/hardware.json` records `attempted: true, completed: false` and the reason. The circuit object is hardware-ready and unmodified: it is the same object that would be submitted. There is no job ID, because there was no job.

**The seal proves the protocol did not change after results were seen. It does not prove no experiment was run before sealing.** Say this before a judge has to ask.

**Patient-level disjointness cannot be verified on arm A.** Its samples are
labelled `sample_0..sample_800`; the TCGA barcodes are anonymised in the UCI
extract, so there is no group key and no test can check it. `ml/src/audit_arm_a.py`
measures a maximum patient-to-patient correlation of 0.811 with zero pairs above
0.95, which is strong indirect evidence that nothing is duplicated across a
split — but indirect evidence is not a group key. Arms B and C have real group
keys and are checked directly.

**Arms B and C were not pre-registered.** Only `commitment/protocol.yaml`
(sealed 2026-09-02) predates its results, and it covers arm A alone. The arms
B/C protocol is a post-hoc *record*, sealed separately in
`commitment_addendum/`. Never describe all three arms as pre-registered.

**Arm A is a saturation control, not a headline.** Its AUROC of 1.000 is real
and is not leakage — the permutation control sits at 0.523 and only 3 of 20,531
genes reach 0.99 alone. The limitation is the task: `BRCA_vs_rest` over TCGA
PANCAN is tissue-of-origin classification across four organs, which is a solved
problem. See `docs/arm_a_audit.md`.

**The live inference path is narrow.** It accepts 100 Hz, 1000-sample, 12-lead
WFDB format-16 records in the standard lead order and refuses everything else
rather than coercing it — every frequency feature is defined on that FFT grid,
and the 120-vector is positional. It reports P(abnormal); it cannot name *which*
abnormality, because the model is `NORM vs rest`.

**The live per-marker numbers are occlusion deltas, not SHAP.** They are
leave-one-marker-out changes on the quantum model for one recording, are not
additive, and do not sum to the prediction. `artifacts/shap/` is a different
thing entirely: TreeExplainer over `random_forest`, precomputed, cohort-level.

## Claims we may make

- We built a working hybrid platform covering all five official deliverables
- We benchmarked under a leakage-free protocol with confidence intervals and significance testing
- Our evaluation protocol is cryptographically verifiable
- Quantum-optimised marker selection produces measurably more diverse panels than naive selection
- We measured **runtime** and **circuit-evaluation count** (`scaling.json`, `n_circuit_evaluations`)
- Our projected kernel costs one circuit evaluation per patient rather than one per pair — **480x** fewer evaluations on arm A (801 vs 384,480) and **4,000x** on arm C (12,722 vs 50,888,000), for the identical kernel

## Claims we may not make

- Quantum advantage, unless the interval excludes zero
- Exponential speedup
- Beats all classical methods
- Detects disease earlier than current clinical practice
- **That we validated on real quantum hardware.** We did not. The run was attempted and did not complete. See above.
- **Anything stated in energy units (kWh, joules, carbon).** `energy_kwh` is `null` for every model on every arm because the accounting never ran. State efficiency as runtime and circuit evaluations, which are measured. A runtime number presented as an energy number is a fabricated number.
- Selected markers cause disease

## The honest position

The published consensus is that quantum machine learning does not reliably outperform classical machine learning on clinical data. Most teams will claim otherwise. Reporting a null result under a committed protocol is a stronger position, because it is the only answer that survives a follow-up question.

Rehearse this until it sounds confident rather than apologetic:

> "Not significantly on this dataset. The interval includes zero, so we make no claim. That matches the published literature, and we can prove we didn't rig the test to say otherwise."
