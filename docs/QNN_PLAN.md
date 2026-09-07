# The Quantum Neural Network row — a design, not a shrug

## What the delivery table asks

> **Deliverable 3 — Quantum Machine Learning Models.** Variational Quantum
> Classifier (VQC), Quantum SVM, Quantum Neural Network, **or equivalent**,
> Parameterized quantum circuits.

The wording is disjunctive: "or equivalent". We ship three of the named
families, and the row is satisfied on the text. But "we satisfy the wording" is
a weaker answer than "here is the one we did not build and what it would take",
so both are below.

## What we already have

| Family | Where | Measured |
|---|---|---|
| **Quantum SVM** (fixed projected kernel) | `ml/src/quantum_kernel*.py`, `quantum_svm*.py` | arm A 1.0000 · arm B 0.7745 · arm C 0.8088 |
| **Quantum SVM** (trained kernel, 48 parameters, SPSA) | `ml/src/trainable_kernel*.py` | arm A 1.0000 · arm B 0.7748 · arm C 0.8089 |
| **Variational Quantum Classifier** | `ml/src/vqc.py` → `artifacts/results/vqc.json` | 12 qubits, 48 parameters, SPSA. arm A 0.9469 · arm C 0.5555 |
| **Parameterised quantum circuits** | `trainable_kernel.py:build_trainable_circuit` | RY encoding, CZ chains, 2 layers of trainable RZ/RY |

The VQC *is* a quantum neural network by most definitions — a parameterised
circuit trained by gradient-free optimisation against a classification loss.
The distinction below is architectural, not categorical.

## What we would add, and why it is different

A **hybrid QNN**: the existing 12-qubit parameterised circuit used as a trained
*feature map* into a classical linear head, optimised end to end.

```
12 markers ──▶ RY encoding ──▶ [RZ/RY(θ) ──▶ CZ chain] x L ──▶ 36 Pauli
                                                                expectations
                                     │                              │
                                     └──── ∂L/∂θ by parameter shift ─┘
                                                                    ▼
                                                    classical Linear(36 → 1)
                                                            + sigmoid
                                                                    ▼
                                                            binary cross-entropy
```

**How it differs from what we have.** The trainable kernel optimises θ for
kernel-target *alignment* — a proxy objective, decoupled from the classifier.
The VQC reads a single observable. This reads all 36 projection dimensions into
a trained classical layer and optimises θ against the *actual* classification
loss. It is the architecture that most deserves the name "neural network"
because the quantum circuit is a layer inside a differentiable stack rather than
a fixed similarity measure.

## Implementation sketch

- **New file** `ml/src/qnn.py`, following the existing stage conventions: zero
  arguments, reads the fold manifest and panels, writes
  `artifacts/results/qnn.json` plus `preds_qnn.npz` per arm.
- **Reuses** `build_trainable_circuit()` and `project()` unchanged. One circuit
  evaluation per patient per forward pass — the O(n) rule holds.
- **Gradients** by parameter shift: 2 evaluations per parameter per batch, so
  96 extra circuit evaluations per step at L=2. This is the cost driver and the
  reason for the caps below.
- **Fitting on training rows only**, like every other stage. The classical head
  and θ are both fitted inside the fold's training block; the calibration split
  feeds `calibrate.py` as usual.
- **Scored** on all three arms with the same nine-model board, so it lands in
  `metrics*.json` beside everything else and inherits the bootstrap CIs.

## Estimated cost

| | |
|---|---|
| Circuit evaluations per epoch | `n_train x (1 + 2 x 48)` ≈ 97 per patient |
| Arm A (480 train rows, 30 epochs) | ~1.4M evaluations, hours in simulation |
| Arm C (4,000 capped rows) | ~11.6M per epoch — **not feasible in simulation** without a much smaller cap or a shot-frugal gradient |
| Realistic scope | arm A and arm B only, ~half a day, with arm C deferred |

## The risk, stated up front

**Barren plateaus.** Gradients of parameterised circuits vanish exponentially in
qubit count and depth (McClean et al. 2018, `docs/REFERENCES.md`). At 12 qubits
and 2 layers we are in the regime where this is a live concern, and our existing
evidence points the same way: SPSA moved kernel-target alignment by only ~1e-4
over 60 steps from a zero-initialised θ, and the trained kernel gained 0.0001
AUROC over the fixed one.

**The honest prediction is that a QNN would not beat the classical baselines
either.** That is not a reason to skip it — a measured null is a result — but it
is a reason not to promise a gain, and any slide describing this must say so.

## Decision

**Not built.** The row is satisfied by the VQC and the trainable-kernel QSVM
under "or equivalent", the marginal scientific value is low given the alignment
evidence above, and the time was spent instead on the live inference path and on
closing three defects that were shipping. This document is the answer to the
question, and `docs/SCOPE.md` carries it as roadmap item 5.
