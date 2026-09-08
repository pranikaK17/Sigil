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

**Every reported number was simulated. The circuit was separately checked on a real QPU.** Two different statements, and they must not be merged.

*The results:* every metric in `metrics.json`, `metrics_ptbxl.json` and `metrics_parkinsons.json` came from exact statevector simulation (`qiskit.quantum_info.Statevector`). No AUROC, no confidence interval and no sealed comparison on any arm has ever touched quantum hardware.

*The circuit:* on 2026-09-08 the arm C encoding ran on **ibm_fez** (156-qubit Heron r2), job `dafoa4d1ierc738nkpfg` — 8 PTB-XL training recordings, 12 qubits, 36 observables, 4096 shots, no error mitigation. Transpilation took the circuit from depth 12 to 15. Hardware and simulator agreed to a **mean absolute difference of 0.0153 against shot noise of 0.0156**, with **93.8% of the 288 expectation values inside 3x shot noise** and a worst case of 0.1387 (8.9x shot noise). `artifacts/results/hardware_ptbxl.json` records the job ID.

That validates one narrow thing: the object we simulate is the object that runs, and it survives transpilation onto real coupling maps. It is 8 training recordings on a queue-shared device, so it is **not** a performance result and is not merged into any metrics file. Arms A and B have no hardware run at all — arm A's `hardware_run.py` still targets the retired `ibm_quantum` channel and would not authenticate today.

*Patients scored on hardware:* on the same day, 83 arm C test patients were scored from features **measured on `ibm_marrakesh`** (4 jobs, 742 s, `hardware_score_ptbxl.json`). Hardware AUROC **0.8253 [0.7334, 0.9061]** against **0.8286 [0.7369, 0.9124]** for the identical patients in simulation — a difference of −0.0033, and a mean per-patient probability difference of **0.0175**. This is a genuine AUROC from a quantum processor, and it is still **not the sealed comparison**: the training kernel is simulated (4,000 circuits do not fit the free plan), it is one fold, it is 83 of 4,356 test recordings, and the interval is ±0.09 — wide enough to swallow arm C's entire classical scoreboard. It is stored under its own model name and merged into no metrics file.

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
- **That the arm C encoding was executed on a real QPU and matched the simulator to within shot noise on average** — `ibm_fez`, job `dafoa4d1ierc738nkpfg`, 8 recordings, mean difference 0.0153 vs shot noise 0.0156. Say "the circuit was validated on hardware", never "the results were produced on hardware"
- **That 83 arm C patients were scored from features measured on a real QPU, and the result tracked the simulator** — `ibm_marrakesh`, 0.8253 vs 0.8286 on the same patients, mean probability difference 0.0175. Always with the qualifiers: one fold, 83 patients, simulated training kernel, ±0.09 interval

## Claims we may not make

- Quantum advantage, unless the interval excludes zero
- Exponential speedup
- Beats all classical methods
- Detects disease earlier than current clinical practice
- **That our results were produced on, or validated by, real quantum hardware.** A real QPU run exists and it is worth stating — but it validated the *encoding* on 8 recordings, not a single reported metric. Every AUROC on every arm is simulated. "We validated our results on quantum hardware" is false; "we validated the circuit on quantum hardware" is true. See above.
- **That the QPU-scored run beats, matches or loses to any classical model.** Its interval is ±0.09, which covers arm C's whole board (0.7953–0.8314). It can support "consistent with our simulator" and nothing stronger.
- **That our benchmark ran on quantum hardware.** The sealed comparison is five folds, the full test set, and a simulated training kernel. The QPU run is one fold and 83 patients, and substituting it for the registered experiment is exactly what the seal exists to prevent.
- **Anything stated in energy units (kWh, joules, carbon).** `energy_kwh` is `null` for every model on every arm because the accounting never ran. State efficiency as runtime and circuit evaluations, which are measured. A runtime number presented as an energy number is a fabricated number.
- Selected markers cause disease

## The honest position

The published consensus is that quantum machine learning does not reliably outperform classical machine learning on clinical data. Most teams will claim otherwise. Reporting a null result under a committed protocol is a stronger position, because it is the only answer that survives a follow-up question.

Rehearse this until it sounds confident rather than apologetic:

> "Not significantly on this dataset. The interval includes zero, so we make no claim. That matches the published literature, and we can prove we didn't rig the test to say otherwise."
