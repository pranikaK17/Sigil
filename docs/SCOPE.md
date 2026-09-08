# Scope — what this is, what it is not, and what comes next

Written so the gaps read as decisions rather than oversights. Every "not done"
below carries the reason and what it would take.

## What this is

A hybrid quantum-classical **platform** for marker-panel design and risk
stratification, evaluated under a pre-committed protocol. Five deliverables of
the SIH26139 table are built; the sixth objective (computational efficiency) is
answered as runtime and circuit evaluations.

The contribution is not the classifier. It is three things:

1. **Marker selection as portfolio selection.** A QUBO that rewards markers
   whose errors are uncorrelated, not merely markers that are individually
   strong. Measured shared-failure 0.031–0.039 against 0.089–0.144 for a naive
   top-12.
2. **An O(n) projected quantum kernel.** One circuit evaluation per patient
   rather than one per pair — 480x fewer on arm A, 4,000x fewer on arm C, for
   an identical kernel. The pairwise variant is the standard trap.
3. **An evaluation protocol sealed before the results existed**, which returned
   a null result on the arm it covers, and a live inference path that is
   *provably* the measured pipeline rather than a second implementation.

## What this is not

- **Not a diagnostic device, and not clinically validated.**
- **Not early detection.** All three arms are already-diagnosed cohorts and
  every data card says so. We address early detection through *risk
  stratification* — sorting people by risk cheaply enough to screen a
  population — not by detecting disease sooner than a clinician.
- **Not a claim of quantum advantage.** The sealed rule fires on arms B and C
  against one named comparator, and against the full board the quantum arm
  ranks 4 of 8 and 3 of 9 respectively. See `docs/verdict.md`.
- **Not validated on quantum hardware — the *results* are not.** The circuit
  is: it ran on `ibm_fez` and matched the simulator to within shot noise on
  average. But that was 8 unlabelled arm C recordings producing no score, so
  every metric on every arm remains a simulation.

## Roadmap, in the order that would most improve the project

### 1. A genuinely early-detection task

The only change that would make "early detection" literally true. TCGA with
AJCC stage labels — stage I/II versus III/IV — sourced from UCSC Xena or GDC,
joined to clinical annotation. `docs/DATA.md` already names this as
"scientifically the better task (genuine early vs late)" and defers it.

*Why not done:* requires sourcing expression data with intact TCGA barcodes and
joining to clinical staging; the UCI extract we used has anonymised identifiers.
Roughly a day of data work before any modelling.

### 2. Hardware validation

**Done for arm C, 2026-09-08.** `ml/src/hardware_run_ptbxl.py` submitted the
same circuit object the simulator runs, unmodified, to `ibm_fez` (156-qubit
Heron r2), job `dafoa4d1ierc738nkpfg`: 8 recordings, 36 observables, 4096
shots, no error mitigation, depth 12 → 15 after transpilation. Mean
|hardware − simulator| **0.0153** against shot noise **0.0156**, 93.8% of the
288 values inside 3× shot noise. Recorded in
`artifacts/results/hardware_ptbxl.json`.

*What is still open:* arms A and B have no hardware run —
`ml/src/hardware_run.py` still targets the `ibm_quantum` channel IBM retired in
2025 and would not authenticate today. And no hardware run has ever produced a
*score*: doing that means running the full test fold on a device, which is
orders of magnitude more QPU time than the open plan's 10 minutes.

### 3. Energy accounting

`energy_kwh` is `null` on every model on every arm. Until it is measured we
state efficiency as runtime and circuit evaluations.

*Why not done:* CodeCarbon was never wired into the training loops. It is a
decorator and a re-run of the scoring stages.

### 4. A multi-label ECG head

Arm C is `NORM vs rest`, so the model can say a recording looks abnormal but
not *which* abnormality. PTB-XL already carries five diagnostic superclasses
(NORM, MI, STTC, CD, HYP). A multi-label head would let the Screening Clinic
route to a specific confirmatory test rather than a generic referral.

*Why not done:* it re-runs the whole arm C pipeline and would break the sealed
comparison, which is defined on the binary task.

### 5. A QNN arm

See `docs/QNN_PLAN.md`. The delivery table says "Quantum SVM, Quantum Neural
Network, **or equivalent**", and the VQC plus the trainable-kernel QSVM satisfy
"or equivalent" — but the row is better answered with a design than an argument.

### 6. Publishing the seal

`artifacts/results/seal.json` has an empty `url`. The hash proves the protocol
has not changed since 2026-09-02; it does not prove the protocol *predates* the
results, because the repository is private and its timestamps are not externally
verifiable. Posting the hash publicly with a date would close that gap.

### 7. Statistical power

Arm A is provably unable to resolve any difference — every model returns a
zero-width interval. Arm C's ~4,356 test recordings per fold is the answer, but
the minimum detectable difference is still not computed.

### 8. Prospective validation

Nothing here has been evaluated on data collected after the models were fixed.
That is the difference between a benchmark and evidence, and no amount of
retrospective care substitutes for it.
