# Defence — the questions judges will ask, and the answers

Read this before the internal round. Every number here is quoted from a file in
`artifacts/`, and the file is named so you can open it while answering. If a
judge asks something not on this page, the honest answer is "we did not measure
that" — see the last section.

**The one rule for the whole round:** never state a number you have not seen in
a file. A confident wrong number costs more than an admitted gap.

---

## 1. Runtime — "how long does the quantum part take, and did you actually run it?"

This is the most common question and the answer is better than teams expect,
because the quantum stage is the *cheap* part.

| Stage | Measured | Recorded in |
|---|---|---|
| Quantum kernel, arm A | ~5 s per fold, **27 s for all five folds** (801 circuit evaluations per fold) | `artifacts/grams/kernel_summary.json` |
| Quantum kernel, arm B | ~1.7 s per fold, **8.5 s for all five folds** (756 circuit evaluations per fold) | `artifacts/grams/parkinsons_kernel_summary.json` |
| Quantum kernel, arm C (fixed) | 27.2 s per fold, **139.2 s for all five folds** (12,722 evaluations per fold) | `artifacts/grams/ptbxl_kernel_summary.json`, and `kernel_seconds` in `metrics_ptbxl.json` |
| Trainable kernel, arm C | ~274 s per fold, **1,356 s (~23 min) for five folds** | `artifacts/grams/ptbxl_trained_kernel_summary.json` |
| VQC | ~175 s per fold → ~15 min per arm | `artifacts/results/vqc.json` |
| Classical baselines | 0.03 s – 14 s per model | `metrics.json`, `metrics_ptbxl.json` |
| Bootstrap CIs | ~3 min, 2,000 paired resamples of 21,799 predictions | `bootstrap_ci.py` |

**The line to give:**

> "The whole pipeline runs end to end on a laptop in about two to three hours.
> The quantum kernel is the cheap part — 139 seconds for 21,799 ECG
> recordings. The expensive stage is the trainable circuit at 23 minutes,
> because SPSA has to re-evaluate the kernel at every optimisation step."

**Be precise about what 12,722 counts.** It is
`len(Xtr) + len(Xca) + len(Xte)` — the final kernel rebuild, one circuit per
patient. It does **not** include SPSA's search. The search runs 60 steps on a
160-row alignment subset with two perturbations per step, which is where the
10x gap between 27 s and 274 s per fold comes from. That extra count is not
written to the artifact, so do not quote a total; quote the two numbers that
are recorded and describe the search in words.

**No GPU, no cluster, no cloud.** A 12-qubit statevector is 4,096 complex
amplitudes — about 64 KB. It is a CPU workload and it ran on a MacBook.

---

## 2. "Isn't simulating quantum circuits exponentially slow?"

Yes, and we measured it rather than asserting it.

`artifacts/results/scaling.json` sweeps circuit width from **4 to 12 qubits**
and records wall clock and ms per patient at each width. The curve is
exponential and is labelled in the artifact as the *simulator's* cost, not the
algorithm's — the `cost_note` field says so.

This is a strength. Most teams hand-wave the simulation cost; showing the curve
and naming whose cost it is demonstrates you understand where the classical
bottleneck sits and why hardware would remove it.

---

## 3. "Why is it so fast, then?" — the one-circuit-per-patient decision

**This is the strongest engineering decision in the project. Volunteer it
before anyone asks.**

The textbook quantum kernel is a *fidelity* kernel: to fill an n x n gram
matrix you run one circuit per **pair** of patients. That is O(n²). On arm C,
with 21,799 recordings, it is on the order of 10⁸ circuit evaluations — days
of compute, and it is the trap most QML tutorials walk into.

We use a **projected quantum kernel** instead. Each patient goes through the
circuit **once**; we measure a set of local observables and get a short
classical projection vector per patient (36 dimensions on arm C, of which 24
were active on the fixed kernel). The kernel is then computed classically from
those projections. Cost is **O(n), not O(n²)** — 480x fewer circuit
evaluations.

The proof is in the artifact: `ptbxl_kernel_summary.json` records
`n_circuit_evaluations: 12722` for fold 0, and 4,000 + 4,366 + 4,356 = 12,722.
**Exactly one per patient.** You can do that arithmetic in front of a judge.

`kernel_summary.json` also carries the literal string
`"circuit_evaluations": "one per patient"`.

---

## 4. "Did you run on real quantum hardware?"

**As of this writing, no — say so plainly and immediately.**

`artifacts/results/hardware.json` records `attempted: true, completed: false`,
with the reason: no `QISKIT_IBM_TOKEN`. It is stated on the Limitations screen
rather than omitted. The script never invents numbers when hardware is
unavailable.

What you *can* claim, and it is the claim that matters:

> "The circuit we simulate is the circuit that would run on hardware. It is the
> same `QuantumCircuit` object — `hardware_run.py` transpiles that object for
> the least-busy IBM backend and submits it. We simulate it **exactly** with
> `qiskit.quantum_info.Statevector`, not approximately, and `qiskit-aer` is
> deliberately not a dependency."

`ml/src/hardware_run.py` is written and complete: `QiskitRuntimeService`,
`EstimatorV2`, `least_busy(operational=True, simulator=False)`, 8 patients,
4,096 shots. It needs a free IBM Quantum token and
`pip install qiskit-ibm-runtime` — nothing else.

**If the run has happened by the time you present, update this section with
what `hardware.json` actually says.** Note that the script tests a narrow
claim — that the encoding transpiles and returns expectation values agreeing
with the simulator within shot noise. It is *not* a performance result and
refuses to write one into `metrics.json`. Disagreement larger than shot noise
is the interesting finding, not a failure.

---

## 5. "Which framework, and why?" — the PennyLane question

We use **Qiskit**. PennyLane is not a dependency and appears nowhere in
`ml/src/`; check `requirements.txt`.

The full answer is better than that, and worth giving:

> "We implemented the kernel in PennyLane first, then ported it to Qiskit on
> day 3. We verified the two implementations agree to a worst-element
> difference of **2.287e-14** — machine precision — and kept Qiskit because it
> was faster: 1.7 s per fold against PennyLane's ~4.7 s."

An implementation validated against a second independent implementation is a
correctness argument, not a change of mind.

---

## 6. Efficiency — runtime, never energy

`energy_kwh` is `null` for every model on every arm. CodeCarbon is installed
but the accounting never ran.

**Every efficiency claim you make is a wall-clock claim.** If a judge asks
about energy the answer is one sentence: *"We did not measure it, so we do not
claim it."* Do not estimate it from runtime on the spot.

---

## 7. The result — what we are and are not claiming

The sealed decision rule, fixed before any result existed:

> Claim an advantage ONLY if the 95% confidence interval of the AUROC
> difference excludes zero. Otherwise report no significant difference.

Sealed comparison: `quantum_svm_trained` minus `rbf_svm`, paired bootstrap,
2,000 resamples, seed 42.

**Arm A (TCGA gene expression):** +0.0000 [0.0000, 0.0000]. Includes zero →
no significant difference. Every model except `dummy` saturates at AUROC 1.000
with zero-width intervals; `dummy` sits at 0.4867 [0.4534, 0.5205], straddling
0.5, which proves the labels are sound and the ceiling is a property of the
task rather than leakage. **Report this as the honest null result it is.**

**Arm C (PTB-XL ECG):** +0.0030 [0.0022, 0.0037]. Excludes zero → the sealed
rule fires.

**Say the next sentence in the same breath, every time:**

> "The sealed rule names one comparator. Against the full board our quantum arm
> ranks **3 of 9**, and `pca12_rbf_svm` beats it by +0.0225 — about 7.5x the
> sealed margin. We passed the test the protocol names. That is not the same as
> having the best model, and we are not claiming it is."

**Do not say "we pre-registered" about arm C.** Only
`commitment/protocol.yaml` predates its results, and it names `task:
BRCA_vs_rest`, `dataset: uci_401` — arm A alone. Arms B and C were run under the
same decision rule, but that rule was written down for them *after* their
results existed, in `commitment_addendum/protocol_addendum_arms.yaml` (dated
2026-09-06, hashed separately). The addendum hash proves the record has not been
edited since; it does not prove the record predates the results, because it does
not. See the prepared answer in section 8.

`significance.py` prints that context itself; `docs/verdict.md` carries it
under the heading "This is not a quantum-advantage result".

**If asked whether the trainable circuit helped:** no, and that is the finding.
0.8089 against the fixed kernel's 0.8088 — a gain of 1e-4, which tracks the
kernel-target alignment gain of 8.94e-05 recorded in
`ptbxl_trained_kernel_summary.json`. `theta` is initialised to zeros, which by
construction reproduces the fixed kernel exactly, and 60 SPSA steps barely move
it. Learned rotation angles bought nothing on this data. Present it as the
stage the seal required, honestly scored.

---

## 8. "How do we know you didn't pick the comparison after seeing the results?"

This is what the seal is for, and it is the part of the project most worth
defending.

`commitment/protocol.yaml` fixes the primary comparison, the bootstrap
procedure, the resample count, the seed, the risk-tier cutoffs and the
abstention target. It was sealed on **2026-09-02**, before any model was
scored. SHA-256:

```
8735533aa890057016c617d32da280c444cf6952b50562978570892740e1c2b4
```

`seal.py` re-verifies it on demand and prints `hash unchanged`. The file has
never been edited — `git log --follow commitment/protocol.yaml` shows the seal
predates every result commit.

Two things this buys you, and they are different:

1. **The comparison cannot have been chosen after the fact.** Any judge can
   recompute the hash from the repository.
2. **Deviations get declared, not absorbed.** When the trainable circuit was
   temporarily missing on arm C, `significance.py` *refused* to score
   `quantum_svm_fixed` under the sealed name `quantum_svm_trained`. It recorded
   the test as not computable rather than quietly substituting a model. The
   stage was later built and scored properly, so no deviation is outstanding —
   but the machinery that would have caught it is the point.

---

## 9. Leakage — "how do you know the 1.000 isn't a bug?"

Four independent answers, in increasing order of persuasiveness:

1. **One fold manifest.** `artifacts/folds/fold_manifest.json` is the only
   source of splits. No pipeline script may call `train_test_split` —
   `ml/tests/test_no_leakage.py` fails the build if one does. It has caught a
   real violation: `quantum_kernel_ptbxl.py` was using `train_test_split` to
   draw a capped training subsample, and was rewritten to an explicit seeded
   per-class draw.
2. **Every statistic is fitted on training rows only** — imputation medians,
   clipping percentiles, standardisation, feature rankings, QUBO inputs,
   bandwidth, circuit parameters, SHAP background, calibration.
3. **`dummy` scores 0.4867 on arm A and 0.5016 on arm C.** If labels were
   leaking into the features, the dummy would not sit on chance.
4. **Label permutation collapses the model to 0.523.** `robustness.json`
   records it. Under leakage a permuted-label model stays high. This is the
   strongest single answer — lead with it.

On arm C there is a fifth: the folds are **the dataset authors' own**
`strat_fold`, used unchanged. 0 of 18,869 patients span two official folds, so
the split is patient-disjoint and we did not have to defend a split of our own.

### Arm B is the best demonstration that we take splitting seriously

Each of the 252 Parkinson's subjects contributed **three** voice recordings. A
row-level split would put the same person's voice in both train and test, and
the model would score well by recognising the *speaker* rather than the
disease — a textbook leak that a careless team would never notice, because the
resulting numbers look good.

`fold_manifest_parkinsons.json` is grouped by subject `id`: 252 groups over 756
rows, and no subject appears in two splits. `make_folds.py` writes it through a
grouped code path that was fixture-tested before it was ever run on real data.

If a judge asks one question about methodology, this is the one you want.

---

## 10. "Why 12 markers? Why not just take the top 12?"

Because the twelve individually strongest markers usually measure the same
biological process, and in a patient where that process behaves atypically all
twelve fail together. **Redundancy, not weakness, is what breaks small panels.**

We select the panel as a **portfolio**: a QUBO that rewards individual marker
strength and penalises *shared errors* between markers, solved with simulated
annealing (`neal`), then improved with a 1-swap refinement.

The measured payoff, from `panel_summary.json` and `ptbxl_panel_summary.json`:

| | Portfolio panel | Naive top-12 |
|---|---|---|
| Arm A shared-failure | 0.031 – 0.039 | 0.089 – 0.144 |
| Arm C mean pairwise overlap (fold 0) | 0.382 | 0.575 |

Roughly a **3x reduction in correlated failure on arm A** for the same panel
size.

**Report the honest part too:** on arm A, annealing alone loses to a greedy
baseline, and the 1-swap refinement does most of the optimisation — on fold 0
of arm C the refined objective (44.666) exactly equals the greedy reference.
All three objectives are reported side by side rather than showing only the
flattering one. Arm C's panel selection is far more stable than arm A's:
**20 of 20 seeds** agree, against 6–12 of 20 on arm A.

**The economic argument is the point of the whole project.** A
20,531-transcript assay costs hundreds of dollars and needs a sequencing
facility, so it is never offered to people who feel well. A twelve-marker panel
is cheap enough for population screening. The bottleneck in early detection is
panel size and cost, not model accuracy.

---

## 11a. "So do you actually detect disease early?"

The question the whole problem statement turns on. Answer it with both
experiments, in this order, and never with only the first.

**The positive.** "Among patients with a recorded infarction, we separate
recent from chronic at **0.6459** across five patient-disjoint folds. And that
is not age: the age-only control comes back at **0.4884** — chance — and the
two groups have the same median age, 69 against 68."

If pressed on the cohort: "2,182 records from 1,967 patients. We exclude the
16,187 with no staging recorded and the 3,430 recorded `unknown`, which is 90%
of the dataset. So the sentence is *among patients with a recorded
infarction*, never *in the population*."

If pressed on the model: "Plain logistic regression on the same twelve markers
does better, at 0.7445. The quantum arm is at 0.6443. Same pattern as our main
comparison — the panel is what carries the result, not the kernel."

**The null, volunteered, not extracted.** "We also ran the question a clinician
would actually ask: do we flag someone before they convert? 193 patients whose
first ECG was called normal and who later converted, against 436 who stayed
normal, median lead 24 days. The model scores 0.5643, which excludes chance —
and **age alone scores 0.6754**, which is better. Fitted together, the model's
coefficient over age is [−0.055, 0.298], which includes zero. So on our data we
do not detect earlier than a clinician. We detect that the patient is older. We
report it as a negative."

**Why we say the null out loud:** "A model at 0.56 with an interval excluding
chance looks like a finding. That one is worthless. It is the reason you should
believe the first result, where the age control comes back at chance."

**Do not say** either analysis was pre-registered. Neither is in
`commitment/protocol.yaml` and neither is in `commitment_addendum/`. Both were
designed after the main comparison ran, on a column the pipeline had never
read. `sealed: false` is in the artifact, on `/api/early` and on the screen.
Detail in `docs/EARLY_DETECTION.md`.

---

## 11b. "Is the demo just a video?"

No, and there are two different answers because there are two different screens.

**`/screening` reads one stored file.** Every probability in it was produced by
the fold that held that patient out, during the measured run. Nothing is
recomputed at view time — which is exactly why it cannot fail on stage. The
worklist ranks by the ordering stored in that file rather than re-sorting in
the browser, so the screen and the counts can never disagree.

**`/clinic` scores a raw waveform live**, through the same feature extractor
and the same circuit object, and `ml/tests/test_live_inference.py` replays 25
held-out recordings from their raw bytes to within **6.35e-08** of the stored
pipeline. `export_inference.py` refuses to write the bundle unless the cleaning
recompute and every model refit reproduce the stored artifacts at exactly 0.0.

**If asked about the demo cohort's prevalence — and you should raise it first:**
"The 200 people on that list are drawn at 20% prevalence, not PTB-XL's own
58%. PTB-XL is a referral population; a worklist at 58% is not a screening
worklist and would flatter random picking. 20% is the top of the sealed
`prevalence_sweep`, read out of `commitment/protocol.yaml` rather than chosen
today. Re-weighting changes which patients are on the list. It does not change
anyone's probability."

**And the obvious attack, answered before it lands:** "Does the platform look
good because it refused the hard cases? No. Rank the 31 declined patients
anyway and it finds the same 12 — they sit near 50% and were never in the top
20. There is a test asserting that gap stays within one."

---

## 11. Known gaps — say these before you are asked

Volunteering a limitation costs nothing. Being caught hiding one costs the
round.

- **No hardware run** (unless it has since happened) — `hardware.json`,
  section 4 above.
- **No energy measurement** — `energy_kwh` is `null` everywhere, section 6.
- **Arm A cannot resolve any difference.** 160 test patients per fold and
  zero-width intervals. This is why arm C carries the comparison.
- **Arm B is small.** 756 recordings from 252 subjects, ~150 test rows per
  fold. It is fully scored and it discriminates, but its intervals are wide and
  it is not the arm the seal nominated.
- **Minimum detectable difference is not computed** for arm C.
- **Dataset upload profiles but does not train.**
  `POST /api/ingest/profile` reports rows, columns, missingness and candidate
  label columns. It does not guess a target and does not fit a model.
- **Nothing here is clinically validated.** Public research datasets, no
  prospective cohort, no regulatory pathway. See `docs/LIMITATIONS.md`.

---

## 12. If you do not know

Say: **"I don't know — that isn't measured. What is measured is X."** Then name
the file.

The project's entire credibility argument is that we report what we measured
and seal what we promised. Guessing once in the room undoes it.
