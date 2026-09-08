# The pitch — one chain, one story

**This file is the single source of truth for every claim we make.** Other docs
and screens *reference* the registry below rather than restating numbers. A
number written in two places is a number that will drift, and this project has
already had four stale claims reach the repo.

If you are about to say something about this project that is not in here, it
either needs adding — with its evidence file — or it should not be said.

---

## The argument, in one paragraph

> Early detection means **screening**: looking at people who seem fine, most of
> whom are fine. Screening fails for two reasons, and neither is "the model
> isn't accurate enough". The test costs too much to give everybody. And the
> markers you pick tend to fail on the **same** patients, so you systematically
> miss the same kind of person — and you never find out, because those people
> don't come back until they're late.
>
> In late-stage disease that barely matters: the signal is loud and everything
> fires. **In early disease the signal is weak and heterogeneous**, so you are
> relying on whichever marker happens to catch *this* patient's presentation.
> Panel diversity is not a nicety. It is the whole game.

## The chain — five links

Every screen carries its link number. Every USP is one of these.

### Link 1 · Screening needs a **cheap** test
**12 markers, not 20,531.** Twelve assays run in a district hospital; twenty
thousand do not. Without this there is no screening programme and accuracy is
irrelevant.
*Evidence: `artifacts/panels/`*

### Link 2 · A panel must not **fail together** ← the flagship
Choosing 12 markers from 300 so their errors are **uncorrelated** is portfolio
selection applied to diagnostics — you diversify because correlated failure
ruins you. It is also a combinatorial problem: 300-choose-12 is ~10²⁰, and the
objective is over *pairs*, so greedy selection cannot solve it. That problem
class is native to quantum annealing.
*Evidence: `artifacts/panels/*_panel_summary.json`, `mean_pairwise_overlap`*

**This is the only link that is specifically an early-detection argument.**

### Link 3 · Quantum similarity must be **affordable**
One circuit evaluation **per patient**, not per pair. The textbook fidelity
kernel needs one per pair, which is the standard trap.
*Evidence: `n_circuit_evaluations` in `artifacts/grams/*/pqk.npz`*

### Link 4 · A screening tool must **know when to shut up**
Calibrated probabilities, and an explicit refusal to answer when the patient
doesn't resemble anything seen in training. In screening a confident wrong
answer is worse than no answer, because false reassurance sends someone home.
*Evidence: `artifacts/results/calibration.json`, `abstention.json`*

### Link 5 · None of it counts unless it is **trustworthy**
A protocol sealed before the results — which returned a null, reported as a
null. Leakage controls on every arm. And a demo provably identical to the
measured pipeline.
*Evidence: `artifacts/results/seal.json`, `docs/verdict.md`, `robustness.json`,
`ml/tests/test_live_inference.py`*

---

## Claims registry

Quote these numbers. Do not round them up, and do not quote one arm's number as
if it were general — the `scope` column says what each one covers.

| Claim | Number | Scope | Evidence |
|---|---|---|---|
| Cheap panel | 12 markers from 20,531 | arm A | `artifacts/panels/fold_*.json` |
| | 12 from 120 | arm C | `artifacts/panels/ptbxl_fold_*.json` |
| **Panel fails differently** | **0.031–0.039 vs 0.089–0.144 naive — 3.4x** | **arm A** | `panel_summary.json` |
| | 0.374–0.382 vs 0.562–0.575 — **1.5x** | arm C | `ptbxl_panel_summary.json` |
| | 0.477–0.666 vs 0.554–0.768 — **1.2x** | arm B | `parkinsons_panel_summary.json` |
| Circuit evaluations | 801 vs 384,480 — **480x** | arm A | `grams/fold_0/pqk.npz` |
| | 12,722 vs 50,888,000 — **4,000x** | arm C | `grams/ptbxl_fold_0/pqk.npz` |
| **Circuit validated on a real QPU** | `ibm_fez`, job `dafoa4d1ierc738nkpfg`, **8 recordings**, mean difference **0.0153** vs shot noise **0.0156**, **93.8% within 3x shot noise** | **arm C encoding only — not any metric** | `hardware_ptbxl.json` |
| **Patients scored on a real QPU** | `ibm_marrakesh`, **83 patients**, hardware **0.8253** [0.7334, 0.9061] vs simulated **0.8286** on the same rows; mean probability difference **0.0175** | **arm C, one fold, simulated training kernel** | `hardware_score_ptbxl.json` |
| Abstention target | 0.90 coverage, sealed | all | `abstention.json` |
| Screening yield | PPV 0.069 at 1% prevalence; 14.4 screened per case | arm C | `robustness.json` |
| Leakage control | permuted AUROC 0.523 / 0.426 / 0.489 | A / B / C | `robustness.json` |
| Seal | `8735533aa890…` sealed 2026-09-02 | **arm A only** | `seal.json` |
| Demo is the model | replay to **6.35e-08** | arm C | `test_live_inference.py` |
| Best measured model | `pca12_rbf_svm` 0.8314 vs quantum 0.8089 | arm C | `metrics_ptbxl.json` |
| | `random_forest` 0.8094 vs quantum 0.7748 | arm B | `metrics_parkinsons.json` |
| **Sealed rule fires — on two arms** | +0.0030 [0.0022, 0.0037], quantum ranks **3 of 9** | arm C | `metrics_ptbxl.json` |
| | +0.0077 [0.0041, 0.0115], quantum ranks **4 of 8** | arm B | `metrics_parkinsons.json` |
| **And classical still wins, significantly** | quantum − best classical = −0.0224 **[−0.0262, −0.0184]** | arm C | `metrics_ptbxl.json` |
| | quantum − best classical = −0.0345 **[−0.0561, −0.0127]** | arm B | `metrics_parkinsons.json` |
| **Screening demo — the Reveal** | **platform 12 · age alone 8 · random 4**, of 20 reviewed | arm C | `cohort/ptbxl_screening.json` |
| Demo cohort | 200 held-out patients at the **sealed 0.20** prevalence | arm C | `cohort/ptbxl_screening.json` |
| Early detection — staging | `rbf_svm` **0.6459**, age control at **0.4884** (chance), medians 69 vs 68 | arm C | `early_detection.json` |
| | best on that task is `logistic_regression` **0.7445**; quantum 0.6443 | arm C | `early_detection.json` |
| Early detection — lead time | **null**: model 0.5643, age alone **0.6754**, increment CI **[−0.055, 0.298]** includes zero | arm C | `early_detection.json` |

### On the diversity number — say the arm

The gain is largest on arm A (**3.4x**) and smaller on arm C (**1.5x**) and
arm B (**1.2x**). That pattern is not a weakness, it is the expected one: the
more candidate markers there are to choose between, the more room there is to
optimise for diversity. Arm A picks 12 from 20,531; arm C picks 12 from 120.

**Never quote "4x" unqualified.** Say *"3.4x on the gene-expression arm, and
the effect shrinks as the candidate pool shrinks."*

---

## The 30-second script

> "Early detection fails for two reasons: the test costs too much to give
> everyone, and the markers you choose tend to fail on the same patients — so
> you keep missing the same kind of person.
>
> We use quantum optimisation to pick 12 markers out of thousands, chosen so
> they fail *differently*. It's a combinatorial problem — about 10²⁰
> combinations — which is what quantum annealers are for. The result is 12
> measurements instead of 20,531, and the share of patients where the whole
> panel fails at once drops by about three and a half times.
>
> Then a quantum kernel compares a new patient against known ones, we turn that
> into a calibrated probability, and the system refuses to answer when the
> patient doesn't look like anything it has seen.
>
> We benchmarked all of it against classical models under a protocol we sealed
> before running anything. Quantum did not win on accuracy, and we report that.
> What it gives you is a panel cheap enough to screen with and diverse enough
> not to miss the same people twice."

## The picture

```
   thousands of cheap measurements
              |   classical screening
            ~300 candidates
              |   QUANTUM OPTIMISATION   <- the contribution (link 2)
        12 markers that fail differently
              |   quantum kernel: compare to known patients
        calibrated probability
              |
     REFER  ·  ROUTINE  ·  DECLINE TO ANSWER
```

---

## Say this. Never say that.

| Say | Never say | Why |
|---|---|---|
| "Cheap enough to screen with, diverse enough not to miss the same people twice" | "Quantum is more accurate" | Measured: 3rd of 9 on arm C |
| "The QUBO formulation runs on annealing hardware unmodified" | "We ran the QUBO on quantum hardware" | The annealer was never used; `neal` simulated annealing throughout |
| "The kernel circuit was validated on a real QPU — ibm_fez, 8 recordings, agreeing with the simulator to within shot noise on average" | "Our results were produced on quantum hardware" | `hardware_ptbxl.json`: 8 training recordings, no labels, not in any metrics file |
| "We scored 83 real patients from features measured on a QPU, and it tracked the simulator to 0.0175 in probability" | "Our benchmark ran on quantum hardware" | The training kernel is simulated, it is one fold of 83 patients, and the interval is ±0.09 |
| "3.4x fewer patients where the whole panel fails — on the gene arm" | "4x fewer" unqualified | 1.5x on arm C, 1.2x on arm B |
| "Runtime and circuit evaluations" | Anything in kWh, joules or carbon | `energy_kwh` is `null` everywhere |
| "Arm A was pre-registered, and it returned a null" | "We pre-registered our results" | Arms B and C are a post-hoc record |
| "The demo list is drawn at the sealed 20% prevalence, because PTB-XL is a referral population at 58%" | "Out of 200 patients we found 12 of the sick ones" as if the 200 were a population | The cohort is re-weighted; the file and the screen both say so |
| "Among patients with a recorded infarction…" | "We detect heart attacks early in the population" | The staging cohort excludes 19,617 records |
| "We tested whether we detect earlier than a clinician. On our data that signal was age. We report it as a null." | "We detect disease earlier than a clinician" | The lead-time increment CI includes zero |

## The three questions that will come back

**"Did you beat classical?"** — No, and we can put an interval on it. On the arm
carrying our comparison the quantum model ranks **3 of 9**, and PCA-12 with an
RBF SVM beats it by 7.5x the sealed margin. The same holds on the voice arm:
**4 of 8**, with `random_forest` ahead by 4.5x the margin. On **both** arms the
gap between the quantum model and the best classical one has a 95% interval
that **excludes zero** — so this is not "quantum didn't quite win", it is
"classical won, and we can prove it". We say that before we're asked. What the
quantum part buys is the panel, not the accuracy.

**"Your sealed test passed, though — twice."** — It did, on arms B and C, and
that is exactly why we report the ranking beside it every time. The sealed rule
names **one** comparator, `rbf_svm`. Beating one named model is what the
protocol asked for; it is not the same as being the best model, and on both
arms we are not. Arm A, the only arm that was genuinely pre-registered,
returned a flat null.

**"Were your results pre-registered?"** — Arm A was, sealed 2026-09-02, and it
returned a null. Arms B and C were run under the same rule but recorded
afterwards, in `commitment_addendum/`, hashed separately and dated honestly.
The hash proves the record hasn't changed; it does not prove it predates the
results, because it doesn't.

**"Is the demo just a video?"** — No. It reads one stored file, and every
probability in it was produced by the fold that held that patient out. Nothing
is recomputed at view time, which is why it cannot fail on stage — and the
ordering the screen ranks by is the ordering stored in the file, so the screen
and the counts cannot disagree. The separate `/clinic` screen scores a raw
waveform live, and replays the stored pipeline to 6.35e-08.

**"So do you actually detect disease early?"** — Among patients with a recorded
infarction we separate recent from chronic at 0.646, and that isn't age: the
age-only control comes back at 0.4884, chance, and the groups are 69 and 68.
What we cannot claim is spotting disease before a clinician would: we ran that
experiment on 193 patients with a median 24-day lead time, the model scored
0.5643, **age alone scored 0.6754**, and the model's coefficient over age
includes zero. We report it as a negative. Both are secondary and neither is
sealed — `sealed: false` is in the artifact and on the screen. See
[EARLY_DETECTION.md](EARLY_DETECTION.md).
