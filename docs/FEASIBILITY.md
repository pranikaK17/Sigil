# Feasibility and sustainability

Both are scored on the SIH rubric, and we have measured answers to both that are
currently buried in footnotes. Neither needs a new experiment — the numbers are
already on disk.

**State efficiency as runtime and circuit evaluations. Never as energy.**
`energy_kwh` is `null` for every model on every arm because the CodeCarbon
accounting never ran. A runtime number presented as an energy number is a
fabricated number.

## Sustainability: one circuit evaluation per patient, not per pair

The projected quantum kernel evaluates the circuit **once per patient** and then
builds the kernel from the resulting projections. The textbook fidelity kernel
evaluates it once per *pair*.

| Arm | Patients scored | Our evaluations | Pairwise would need | Reduction |
|---|---|---|---|---|
| A (gene expression) | 801 | **801** | 384,480 | **480x** |
| C (PTB-XL ECG) | 12,722 | **12,722** | 50,888,000 | **4000x** |

Evidence: `n_circuit_evaluations` in `artifacts/grams/*/pqk.npz`; the O(n) path
is asserted in the kernel stage and re-checked by the test suite.

This is the sustainability argument, and it is the honest form of it. On real
hardware a circuit evaluation is a queued job with a shot budget, so evaluations
are the unit of cost, of queue time, and of energy. Cutting them by
4000x for an identical kernel is a real efficiency claim we can defend
with a stored integer.

It is also the difference between a method that could run on a device and one
that could not: arm C's pairwise variant would need 51 million
circuit evaluations for a single fold.

## Feasibility: the deliverable is a 12-marker panel

The pipeline reduces 20,531 genes to **12 markers**, and 120 ECG features to
**12 markers**. Twelve assays is a panel a district hospital can run. Twenty
thousand is not.

That is what makes this deployable, and it is why the marker-selection stage —
not the classifier — is the part of this project with a claim to novelty. The
QUBO rewards markers that do not fail on the same patients, which is Markowitz
portfolio selection applied to diagnostics: measured shared-failure 0.031–0.039
against 0.089–0.144 for a naive top-12.

Evidence: `artifacts/panels/`, and the `objectives` block in each panel file.

## Simulator cost, stated as what it is

`artifacts/results/scaling.json` records wall clock and ms/patient at 4, 6, 8,
10 and 12 qubits. At 12 qubits on arm A: **0.26 s for
120 patients, 2.14 ms/patient**, with
24 of 36 projection dimensions
carrying variance.

The curve is exponential in circuit width, and that is the **simulator's** cost,
not the method's. `scaling.json` says so in its own `cost_note`:

> Wall-clock here is the SIMULATOR's exponential cost. On hardware the same
> circuit is one shot-limited evaluation per patient, which is why the pipeline
> is O(n) in patients and never O(n^2).

Do not present the simulator curve as evidence of a quantum speedup. It is
evidence of the opposite, honestly labelled.

## Live inference cost

One recording end to end through the deployed path — waveform read, 120
features, panel, one statevector simulation, kernel row against 4,000
references, SVM, calibration, and 12 occlusion re-scores — is roughly **2–3
seconds**, almost all of it Python interpreter start plus the qiskit import. The
simulation itself is milliseconds.

## What we may not claim

- Any figure in kWh, joules, or carbon. Not measured.
- A speedup. We have not demonstrated one and do not claim one.
- That the simulator timings predict hardware timings. They do not.
