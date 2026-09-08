# Sigil — the whole deck in one prompt

Paste everything between the two rules into Gamma (**Paste in text → Generate**,
*Amount of text per card* = **Preserve**, cards = **6**), Claude, or any slide
generator. It is self-contained: it carries the project context, the visual
style, every number, and the sentences that are forbidden. Nothing here needs a
second file.

Every figure traces to `docs/PITCH.md` and `artifacts/`. If a generator invents
a number, delete it — do not look for a source.

---

Create a **6-card presentation** for **Sigil**, a submission to Smart India
Hackathon 2026, problem statement **SIH26139**, theme MedTech / BioTech /
HealthTech, category Software. Use my text **exactly as written** — do not
rewrite, expand, summarise, soften or invent any sentence, and do not add
cards, statistics, icons-with-claims or bullet points of your own.

## What Sigil is (context, not slide text)

Early detection means **screening**: testing people who seem fine, most of whom
are fine. Screening fails for two reasons, and neither is "the model isn't
accurate enough". First, the test costs too much to give everybody. Second, the
markers you pick tend to fail on the **same** patients — so you systematically
miss the same kind of person, and never find out, because those people don't
come back until they are late. In late disease every marker fires; in **early**
disease the signal is weak and different from patient to patient, so panel
diversity is the whole game.

Sigil uses **quantum optimisation** to choose a panel of **12 markers out of
thousands**, chosen so that they **fail differently from one another** — the way
an investment portfolio is diversified so it is never all wrong at once. It then
uses a **12-qubit quantum kernel** to compare a new patient against known ones,
turns that into a **calibrated probability**, **abstains** when the patient
resembles nothing it has seen, and benchmarks everything against ordinary
classical models under a protocol that was **cryptographically sealed before any
result existed**.

Three disease arms were built and measured: **heart** (PTB-XL ECG, 21,799
recordings from 18,869 patients — this arm carries the primary comparison),
**gene** (RNA-Seq, 801 samples, 20,531 genes), and **voice** (Parkinson's
telemonitoring, 756 recordings).

## Design

Clinical and evidence-forward, like a modern diagnostic report or a
medical-device interface — **not** a marketing deck. White background. Structure
comes from hairline rules, aligned columns and generous white space, never from
coloured fills or drop shadows. Square or barely-rounded blocks with 1px
light-grey borders.

Palette, used sparingly: **deep navy** for titles and structure, **slate grey**
for body text, **clinical teal** for evidence and verification, **indigo
reserved only for the quantum steps**, **muted coral** for problems and risks,
**muted green** for confirmed outcomes.

Thin single-weight line icons, uniform stroke and size, monochrome. Headline
figures set very large in the accent colour with a small grey qualifier beneath.
Every card carries a thin footer: `SIH26139 · MedTech/BioTech/HealthTech ·
Sigil` and the card number.

**Never**: photographs, 3D renders, gradients, glow, glassmorphism, cartoon
atoms, glowing orbs, DNA helices, stock doctors. Quantum is drawn as clean
circuit lines, connected nodes, or a grid of selected markers — nothing else.

## Hard rules (these are graded)

1. Never write or imply **"quantum advantage"**, or that the quantum model beat
   the classical ones. It did not, and card 3 says so.
2. Never write that our **results were produced on quantum hardware**. The only
   permitted sentences are "the circuit was checked on a real quantum computer"
   and "83 patients were scored from features measured on a real quantum
   computer".
3. Never state any saving in **energy, kWh, joules or carbon**. Efficiency is
   stated as circuit evaluations and runtime only.
4. The figure **3.4x always carries "on the gene arm"**. **14.4** always carries
   "on the heart arm". Never quote "4x" unqualified.
5. Never use the words **cure, diagnose, guarantee**, and make no claim about
   lives saved or money saved.
6. No sentence longer than **14 words**. No code, file names or version numbers
   on any card.

---

### Card 1 — THE PROBLEM, AND WHAT WE BUILT

**The problem, in three parts:**
- **We arrive too late.** We see a doctor once symptoms show. The disease
  already has a head start.
- **Screening costs too much.** A full 20,531-gene assay needs a sequencing lab.
  Nobody runs that on healthy people.
- **The markers fail together.** Disease presents differently in different
  patients. A badly chosen panel misses the same people.

**Our solution** — set large, given the most space on the card:
> **Twelve cheap markers, chosen by quantum optimisation so they fail
> differently — and a system that says "I don't know" when it doesn't know.**

Smaller line beneath: *Chosen the way an investment portfolio is diversified —
never all wrong on the same patient.*

Visual: a dense grid of faint grey squares with exactly **12** squares picked out
in indigo, labelled **"12 chosen from 20,531"**.

**Why it is ours** — four blocks:
- **3.4x — SMARTER MARKER SELECTION.** Fewer patients where the whole panel
  fails at once — on the gene arm.
- **480x — CHEAPER PATIENT COMPARISON.** One computation per patient, not per
  pair — up to 4,000x on the heart arm.
- **IT CAN ABSTAIN.** When the patient resembles nothing it has seen, it
  declines to answer.
- **CHECKED ON REAL HARDWARE.** The circuit ran on a real quantum computer, not
  only in simulation.

Footer line: *Not a genetic-testing dashboard — a screening method built, sealed
and checked before any result existed.*

---

### Card 2 — TECHNICAL APPROACH

**How it runs, end to end** — seven stations in one unbroken left-to-right line
joined by arrows, no loops or branches. Stations 4 and 5 are indigo; nothing
else on this card is indigo.

1. **Patient data.** ECG recordings, gene readings, voice samples.
2. **Split first.** Patients are separated before anything is learned.
3. **Clean and shortlist.** Down to 300 candidate markers.
4. **Pick the panel.** Quantum optimisation selects 12 that fail differently.
5. **Compare patients.** A 12-qubit circuit, one run per patient.
6. **Score and calibrate.** Turn the comparison into a real probability.
7. **Explain or abstain.** Which markers mattered — or no answer at all.

Two small teal notes with a lock icon, above stations 2 and 6: *"Nothing is
learned from test patients"* and *"Rules sealed in advance"*.

**Why quantum, on the one step that needs it:** choosing 12 markers from 300 so
their errors are uncorrelated is a combinatorial problem over **pairs** — about
10²⁰ combinations — which greedy selection cannot solve. That problem class is
native to quantum annealing.

**Technology used** — four labelled bands:
- **Quantum:** Qiskit · D-Wave Ocean · statevector simulation · IBM Quantum
  hardware.
- **Machine learning:** Python · scikit-learn · NumPy · SciPy · SHAP.
- **Backend:** FastAPI · file-based artifacts · pytest.
- **Frontend:** Next.js · React · TypeScript · Tailwind CSS · Recharts.

Small boxed note: **Runs on a laptop.** Whole pipeline in minutes. One new
patient scored in about 0.2 seconds.

---

### Card 3 — FEASIBILITY AND VIABILITY

**High adoption potential** — Uses standard 12-lead ECGs; no new hardware
anywhere. Runs with no internet; no patient data leaves the clinic. Built-in
abstention escalates hard cases instead of guessing.

**Economic feasibility** — Compresses a 20,531-gene assay into a 12-marker
panel. Voice and ECG need no reagents and no recurring supplies. Runs on an
ordinary laptop; no supercomputer and no cloud bill.

**Social impact** — Brings early screening to district Health and Wellness
Centres. Ranks the day's cases so scarce doctors see the riskiest first. The
chosen panel fails 3.4x less often on unusual patients, on the gene arm.

**Risks, each with what we do about it:**
- **Accuracy ceiling.** Ordinary models beat the quantum classifier — 3rd of 9
  on the heart arm. We report the full board, not just the sealed comparison.
- **Hardware maturity.** Real quantum computers are still small and noisy. Our
  results are exact simulation. The circuit itself ran on IBM hardware.
- **Demographic validation.** Trained on US, German and Turkish cohorts.
  Prospective Indian validation is required before any clinical use.
- **Scaling limits.** Wider panels risk barren plateaus and kernel
  concentration. We measured none at 12 markers; 12 is the declared limit.

Full-width navy strip at the bottom, white text, word for word:
> **The honest finding: ordinary computer models were more accurate. We report
> that, and we still recommend the panel.**

Do not mention smartphones and do not claim an offline mobile application.

---

### Card 4 — IMPACT AND BENEFITS

**Who it helps** — four blocks:
- **For patients.** A test cheap enough to actually be offered — and it never
  fakes confidence.
- **For doctors.** It shows which measurements drove the answer, and stays quiet
  when unsure.
- **For hospitals.** Twelve measurements fit a district lab. Thousands never
  will.
- **For researchers.** A method anyone can re-run and check, line by line.

**The benefit** — three large figures:
- **3.4x** — fewer blind spots. Fewer patients where every marker in the panel
  fails at once — on the gene arm.
- **14.4** — people screened per case found, on the heart arm. At a realistic 1%
  disease rate, not a hospital rate.
- **480x** — less computation. Fewer quantum computations per patient — up to
  4,000x on the heart arm.

Small teal box: **It can say "I don't know."** In screening, a confident wrong
answer is worse than no answer.

Small indigo box: **83 patients scored on a real quantum computer.** Their
scores tracked the simulator to 0.0175 in probability.

---

### Card 5 — RESEARCH AND REFERENCES

**Datasets we used:**
1. PTB-XL ECG database — 21,799 recordings, 18,869 patients — PhysioNet,
   CC BY 4.0.
2. Gene expression cancer RNA-Seq — 801 samples, 20,531 genes — UCI Machine
   Learning Repository, CC BY 4.0.
3. Parkinson's telemonitoring voice data — 756 recordings — UCI Machine Learning
   Repository, CC BY 4.0.

**Methods we built on:**
4. Havlíček et al., Supervised learning with quantum-enhanced feature spaces,
   Nature, 2019.
5. Huang et al., Power of data in quantum machine learning, Nature
   Communications, 2021.
6. Lucas, Ising formulations of many NP problems, Frontiers in Physics, 2014.
7. Lundberg and Lee, A unified approach to interpreting model predictions,
   NeurIPS, 2017.
8. Niculescu-Mizil and Caruana, Predicting good probabilities with supervised
   learning, ICML, 2005.
9. Wagner et al., PTB-XL, a large publicly available ECG dataset, Scientific
   Data, 2020.

**How we checked ourselves:**
- Rules sealed and time-stamped before results existed.
- Scrambled-label control on all three diseases — the score collapses to chance.
- 277 automated tests, run on every change.
- The live demo replays the measured pipeline exactly.

A row of six link buttons: Project repo · Demo video · Live demo · Sealed
protocol · Full docs · Data cards.

Keep this card dense and tidy like a bibliography. No illustration.

---

### Card 6 — CLOSING

One line, centred, large:
> **Research-backed quantum optimisation, smarter marker selection, and a
> circuit checked on real hardware — a smaller, smarter, more practical way to
> screen.**

Beneath it, small grey type: *Problem Statement SIH26139 · MedTech / BioTech /
HealthTech · Software.*

---

## Reference numbers (for the presenter, not for the cards)

Quote these exactly if a judge asks. Do not round them up, and always say which
arm.

| Claim | Number | Arm |
|---|---|---|
| Cheap panel | 12 markers from 20,531 | gene |
| | 12 from 120 | heart |
| **Panel fails differently** | 0.031–0.039 vs 0.089–0.144 naive — **3.4x** | gene |
| | 0.374–0.382 vs 0.562–0.575 — **1.5x** | heart |
| | 0.477–0.666 vs 0.554–0.768 — **1.2x** | voice |
| Circuit evaluations | 801 vs 384,480 — **480x** | gene |
| | 12,722 vs 50,888,000 — **4,000x** | heart |
| Circuit validated on a QPU | `ibm_fez`, 8 recordings, mean difference 0.0153 vs shot noise 0.0156, 93.8% within 3x shot noise | heart, encoding only |
| Patients scored on a QPU | `ibm_marrakesh`, 83 patients, hardware 0.8253 [0.7334, 0.9061] vs simulated 0.8286; mean probability difference 0.0175 | heart, one fold, simulated training kernel |
| Best measured model | `pca12_rbf_svm` 0.8314 vs quantum 0.8089 | heart |
| | `random_forest` 0.8094 vs quantum 0.7748 | voice |
| Sealed rule fires | +0.0030 [0.0022, 0.0037], quantum ranks **3 of 9** | heart |
| | +0.0077 [0.0041, 0.0115], quantum ranks **4 of 8** | voice |
| **Classical still wins, significantly** | quantum − best classical = **−0.0224 [−0.0262, −0.0184]** | heart |
| | **−0.0345 [−0.0561, −0.0127]** | voice |
| Screening yield | PPV 0.069 at 1% prevalence; **14.4 screened per case** | heart |
| Leakage control | permuted AUROC 0.523 / 0.426 / 0.489 | gene / voice / heart |
| Abstention target | 0.90 coverage, sealed | all |
| Seal | `8735533aa890…`, sealed 2026-09-02 | **gene arm only** |
| Demo is the model | replay to 6.35e-08 | heart |
| Screening demo — the Reveal | platform **12** · age alone **8** · random **4**, of 20 reviewed | heart |
| Early detection — staging | `rbf_svm` 0.6459, age control 0.4884 (chance), medians 69 vs 68 | heart |
| Early detection — lead time | **null**: model 0.5643, age alone 0.6754, increment CI [−0.055, 0.298] includes zero | heart |

## The four questions that will come back

**"Did you beat classical?"** — No, and we can put an interval on it. On the
heart arm the quantum model ranks 3 of 9, and PCA-12 with an RBF SVM beats it by
7.5x the sealed margin. Same on the voice arm: 4 of 8. On both arms the gap has
a 95% interval that excludes zero — so this is not "quantum didn't quite win",
it is "classical won, and we can prove it". What quantum buys is the **panel**,
not the accuracy.

**"Your sealed test passed, though."** — It did, on two arms, which is why we
report the ranking beside it every time. The sealed rule names **one**
comparator. Beating one named model is what the protocol asked for; it is not
the same as being best. The gene arm, the only genuinely pre-registered arm,
returned a flat null.

**"Were your results pre-registered?"** — The gene arm was, sealed 2026-09-02,
and it returned a null. The heart and voice arms ran under the same rule but
were recorded afterwards, hashed separately and dated honestly. The hash proves
the record hasn't changed; it does not prove it predates the results.

**"So do you actually detect disease early?"** — Among patients with a recorded
infarction we separate recent from chronic at 0.646, and that isn't age: the
age-only control comes back at 0.4884, chance. What we **cannot** claim is
spotting disease before a clinician: on 193 patients with a median 24-day lead
time the model scored 0.5643 and age alone scored 0.6754. We report that as a
negative.

## After the generator runs — check these six things

1. No card says or implies **quantum advantage**.
2. No card says results came from quantum hardware.
3. **3.4x** never appears without "on the gene arm".
4. No kWh, joules or carbon anywhere.
5. The navy honesty strip on card 3 survived, word for word.
6. Nothing was invented — every number appears in the table above.
