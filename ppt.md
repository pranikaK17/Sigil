# SIGIL — SIH SLIDE DECK PROMPTS

**This file holds two complete, incompatible decks.** Pick one look and stay in
it. Mixing a Section A/B slide with a Section C slide in the same deck is
obvious from the back of the room.

## Which section do I use?

| If you want | Go to | Style |
|---|---|---|
| The **bright infographic** deck — panels, colour fills, soft shadows | **A** + **B** | Poster-like, high energy |
| The **clinical** deck — white, hairline rules, no shadows *(current default)* | **C** | Diagnostic report, evidence-forward |
| To generate the whole deck in **Gamma** from one paste | **D** | Clinical |
| Artwork from an **image model** (Midjourney, Gemini, GPT Image) | **E** | Clinical, text-free |

## What is in each section

| Section | Contents |
|---|---|
| **A — Master style template** | The bright-infographic style bible. Paste above any Section B prompt. |
| **B — Slide prompts, bright** | Six slide prompts in the bright look. Slides 1–6. |
| **C — Clinical variant** | **C-1** master design · **C-2** slide 1, problem/solution/USP · **C-3** slide 2, technical approach · **C-4** slide 3, feasibility. Paste C-1 first, then one slide prompt. |
| **D — Gamma prompt** | One paste-ready brief that generates all six cards. Clinical look. |
| **E — Image prompts** | Prose prompts for image models. Text deliberately excluded — type goes on top afterwards. |

## Rules that apply to every section

1. **Do not let the generator write its own words.** Every prompt carries the
   exact on-slide wording. If the tool paraphrases, put it back.
2. **Every number here traces to `docs/PITCH.md` and `artifacts/`.** Never add
   one that does not.
3. **Qualifiers travel with their numbers.** "3.4x" always carries *on the gene
   arm*; "14.4 screened per case" always carries *on the heart arm*.
4. **Two sentences are forbidden anywhere in the deck:** that our results were
   produced on quantum hardware (only the circuit was checked), and that the
   quantum model beat the classical ones (it did not — say so on slide 3).
   `ml/tests/test_claims_consistency.py` enforces both against the repo.

<br>

===============================================================================

# SECTION A — BRIGHT DECK: MASTER STYLE TEMPLATE

## What this is

The visual style bible for the Sigil deck (SIH 2026, problem **SIH26139**,
MedTech / BioTech / HealthTech). Every slide must follow every rule here.
The reference look is the winning SIH deck format: bright, panel-based,
icon-driven infographic slides that a judge reads in ten seconds from the back
of a room.

## Project context in plain English

Sigil is a screening platform for catching disease early. Today a screening
test is either too expensive to give everybody, or it uses a set of markers
that all go wrong on the *same kind of patient* — so the same people get missed,
again and again, and nobody finds out until it is late. Sigil uses quantum
optimisation to pick a small panel of **12 measurements out of thousands**,
chosen so that they **fail differently from each other**. It then compares a new
patient against known patients, gives a calibrated probability, and **refuses to
answer** when the patient does not resemble anything it has seen. Every result
was benchmarked against ordinary computer models under a protocol that was
**sealed and time-stamped before anything was run**.

## Visual style — apply to every slide

Modern flat vector infographic. Clean rounded panels with soft drop shadows.
Thin coloured left-edge accent bars or coloured header strips on every panel.
Flat vector icons — line-plus-fill, two-tone, never photographic, never 3D.
White or very light grey slide background. Generous white space between panels.
Everything is boxed, aligned to a strict grid, and visually parallel.

## Fixed slide furniture — on every single slide

- Team name **top-left**, small, bold.
- SIH 2026 logo **top-right** (leave a clean white rectangle placeholder if the
  logo is not supplied).
- Slide title **centred or top-left**, large, bold, dark navy or dark ink.
- Thin horizontal rule under the title, full slide width.
- 16:9 landscape. Nothing bleeds off the edge except background colour.

## Colour palette — six colours only

| Role | Colour |
|---|---|
| Primary / titles / structure | Deep navy blue |
| Accent 1 — the quantum parts | Violet / indigo |
| Accent 2 — the honest / evidence parts | Teal |
| Accent 3 — problems, risks, warnings | Coral / warm orange |
| Accent 4 — positive outcomes, impact | Fresh green |
| Neutral | White, light grey panel fills |

No gradients across a whole slide. No dark-mode slides. No neon. No more than
four accent colours visible on any one slide.

## Typographic hierarchy — three tiers, absolute

- **Tier 1 — Slide title.** Largest. Bold. ALL CAPS. Dark navy.
- **Tier 2 — Panel headings.** Bold. Maximum 4 words. Coloured to match that
  panel's accent bar.
- **Tier 3 — Panel body.** One or two short lines, maximum 14 words total.
  Dark grey. Plain conversational English. Sentence case.

Numbers are the exception: a headline figure (**12**, **3.4x**, **480x**) may be
set very large in its panel's accent colour. One such big number per panel,
maximum three per slide.

## Skimmability contract — the most important rule

A non-technical judge must understand the **shape** of every slide in three
seconds without reading a full sentence: how many parts there are, which part is
the point, and whether it is good news or a risk. Panels, icons and big numbers
carry that. Sentences are for the judge who leans in.

## Language rules — always substitute

| Say | Never say |
|---|---|
| "markers" or "measurements" | features, biomarkers panel vector |
| "picking a small set that fails differently" | QUBO combinatorial optimisation |
| "quantum optimisation" | simulated annealing over a binary quadratic model |
| "compares a new patient to known patients" | projected quantum kernel Gram matrix |
| "how sure it is" | calibrated posterior probability |
| "it refuses to answer" | abstention at 0.90 coverage |
| "sealed before we ran anything" | pre-registered hash commitment |
| "checked on a real quantum computer" | transpiled onto a 156-qubit Heron r2 |
| "one measurement per patient, not per pair" | O(n) vs O(n²) kernel evaluation |

## Honesty rules — non-negotiable, these are graded

Sigil's differentiator is that it is verifiable, so the deck must never
overstate. Hard bans on every slide:

- Never write or imply **"quantum advantage"**, "quantum beat classical", or
  "more accurate than classical". Ordinary models won on accuracy and we say so.
- Never write **"our results were produced on quantum hardware"**. The permitted
  sentence is "the circuit was checked on a real quantum computer".
- Never write anything in kWh, joules or carbon. Savings are stated as
  **runtime and number of computations**, never energy.
- Never quote "4x" unqualified. It is **3.4x on the gene arm**, and smaller on
  the others.
- Never invent a number. Every figure on these slides is in `docs/PITCH.md`.

## Layout types

- **Split slide** — two halves, left problem / right solution, divided by a thin
  vertical rule. Used on Slide 1.
- **Panel grid** — 2×3 or 3×2 rounded panels, identical size, identical icon
  scale. Used on Slides 2, 4, 5.
- **Pipeline strip** — one horizontal row of stages joined by bold arrows,
  running left to right, with a tech-stack ribbon along the bottom. Used on
  Slide 3.
- **Two-column compare** — risks on the left, fixes on the right, joined by
  arrows, one row per pair. Used on Slide 4.
- **Reference block** — boxed citation lists plus a link strip. Used on Slide 6.

## Absolute never list

- No photographs, no stock imagery, no 3D renders, no glassmorphism.
- No dense paragraphs. No sentence longer than 14 words anywhere.
- No code, no file names, no library version numbers on a slide.
- No medical gore, no patient photos, no real hospital branding.
- No cartoon atoms, no glowing orbs, no sci-fi "quantum" clichés — the quantum
  parts are shown as clean circuit lines, connected dots, or a grid of markers.
- No chart without an axis label. No pie charts.
- No panel without an icon. No icon without a Tier 2 label.
- No claim on a slide that is not in `docs/PITCH.md`.


<br>

===============================================================================

# SECTION B — BRIGHT DECK: SLIDE PROMPTS

Six slides. Slide 1 is the title-and-problem opener the winning decks all use;
Slides 2–6 are the five official SIH sections.

---

## SLIDE 1 — TITLE & PROBLEM

**Prompt to paste:**

> Generate a 16:9 SIH 2026 hackathon slide. Apply the Sigil master style
> template. Layout: **split slide** — a narrow title band across the top, then
> two equal halves divided by a thin vertical grey rule.
>
> **The golden rule for this slide:** the left half must make the judge feel the
> problem before reading it — one person, one missed diagnosis — and the right
> half must answer it in exactly one sentence.
>
> **Title band (full width):** Team name top-left. SIH 2026 logo placeholder
> top-right. Centre text, two lines:
> - Line 1, large bold navy: **SIGIL — CATCHING DISEASE EARLY, HONESTLY**
> - Line 2, small grey: Problem Statement **SIH26139** · MedTech / BioTech /
>   HealthTech · Software
>
> **LEFT HALF — heading in coral: WHY EARLY DETECTION FAILS.** Three stacked
> panels, each with a coral accent bar, one flat icon, a bold 3-word heading and
> one short line:
> 1. Icon: a long price tag over a laboratory tube. **TOO EXPENSIVE TO OFFER.**
>    "Thousands of measurements per person. No health system can pay for that."
> 2. Icon: five identical warning triangles in a row, all lit at once.
>    **THE TESTS FAIL TOGETHER.** "Chosen markers go wrong on the same patient,
>    so the same people get missed."
> 3. Icon: a confident tick mark with a small red cross behind it.
>    **CONFIDENT WHEN WRONG.** "A wrong reassurance sends a sick person home."
>
> **RIGHT HALF — heading in navy: WHAT WE BUILT.** One large hero panel with a
> violet header strip containing the sentence, set large:
> **"Twelve cheap measurements, chosen by quantum optimisation so they fail
> differently — and a system that says 'I don't know' when it doesn't know."**
> Below it, three small equal chips in a row, each an icon plus two words:
> violet chip **12 MARKERS**, teal chip **KNOWS ITS LIMITS**, green chip
> **SEALED BEFORE RESULTS**.
>
> **Strict rules for this slide:** no bullet points on the right half; the hero
> sentence is the only body text there. The three left panels are identical in
> size and icon scale. Nothing on this slide mentions accuracy or beating
> anything.
>
> **3-second skim test:** three coral panels → something is broken in three ways
> · one big violet sentence → they fixed it in one idea · three chips → and it
> is cheap, careful and checkable.

---

## SLIDE 2 — PROPOSED SOLUTION

*(Official SIH heading: Idea Title / Proposed Solution — detailed explanation,
how it addresses the problem, innovation and uniqueness.)*

**Prompt to paste:**

> Generate a 16:9 SIH 2026 hackathon slide titled **PROPOSED SOLUTION**. Apply
> the Sigil master style template. Layout: a **wide top band** holding a
> five-stage horizontal flow, and below it a **3-panel row** titled "What makes
> it different".
>
> **The golden rule for this slide:** the top band is the *what*, the bottom row
> is the *why nobody else has this* — a judge must be able to point at the one
> stage that is ours.
>
> **TOP BAND — THE IDEA IN FIVE STEPS.** Five equal rounded stages joined by
> bold navy right-pointing arrows. Each stage: one flat icon, a bold 2–3 word
> label, one short line beneath.
> 1. Icon: many small dots funnelling into fewer. **START CHEAP.** "Thousands of
>    routine measurements from one patient."
> 2. Icon: a filter narrowing a stream. **SHORTLIST.** "Ordinary statistics cut
>    it down to 300 candidates."
> 3. Icon: a grid of 12 highlighted squares among many faded ones — this stage
>    is drawn in **violet and is visibly the largest of the five**, with a small
>    violet ribbon above it reading **OUR CONTRIBUTION**. **PICK 12 THAT FAIL
>    DIFFERENTLY.** "Quantum optimisation chooses the panel. About 10²⁰ possible
>    combinations."
> 4. Icon: two patient silhouettes joined by a clean circuit line.
>    **COMPARE TO KNOWN PATIENTS.** "One quantum measurement per patient, not
>    per pair."
> 5. Icon: a three-way signpost. **REFER · ROUTINE · DECLINE TO ANSWER.**
>    "A calibrated answer, or an honest refusal."
>
> **BOTTOM ROW — WHAT MAKES IT DIFFERENT.** Three equal panels, each with a
> coloured header strip, an icon, a very large number, and one line:
> - Violet panel, icon of scattered vs clustered dots. Big number **3.4x**.
>   **A PANEL THAT FAILS DIFFERENTLY.** "Three and a half times fewer patients
>   where the whole panel goes wrong at once — on the gene arm."
> - Teal panel, icon of a single circuit line versus a tangled mesh. Big number
>   **480x**. **AFFORDABLE COMPARISON.** "One computation per patient instead of
>   one per pair — up to 4,000x fewer on the ECG arm."
> - Green panel, icon of a wax seal over a document. Big number **1**.
>   **ONE SEALED PROTOCOL.** "We locked the rules before running anything, and
>   we published the result either way."
>
> **Strict rules for this slide:** stage 3 must be unmistakably the visual hero —
> larger, violet, ribboned. The word "accuracy" appears nowhere. No claim of
> beating classical models. The 3.4x figure must carry the words "on the gene
> arm" on the slide.
>
> **3-second skim test:** five arrows → it is a working pipeline · one big violet
> box → that step is theirs · three big numbers → cheaper, safer, checkable.

---

## SLIDE 3 — TECHNICAL APPROACH

*(Technologies used; methodology and process for implementation.)*

**Prompt to paste:**

> Generate a 16:9 SIH 2026 hackathon slide titled **TECHNICAL APPROACH**. Apply
> the Sigil master style template. Layout: **pipeline strip** occupying the top
> 60% of the slide, and a **tech-stack ribbon** in four labelled bands across the
> bottom 35%, separated by a thin rule.
>
> **The golden rule for this slide:** the pipeline is one unbroken left-to-right
> line — a judge must see that data goes in one end and a decision comes out the
> other, with no loops or crossings.
>
> **TOP — HOW IT RUNS, END TO END.** Seven small stations in one horizontal row
> joined by bold navy arrows. Each station: small flat icon, bold 2-word label,
> one short line. Stations 4 and 5 are tinted violet to mark the quantum parts.
> 1. **PATIENT DATA.** "ECG recordings, gene readings, voice samples."
> 2. **SPLIT FIRST.** "Patients are separated before anything is learned."
> 3. **CLEAN & SHORTLIST.** "Down to 300 candidate markers."
> 4. *(violet)* **PICK THE PANEL.** "Quantum optimisation selects 12."
> 5. *(violet)* **COMPARE PATIENTS.** "A 12-qubit circuit, one run per patient."
> 6. **SCORE & CALIBRATE.** "Turn the comparison into a real probability."
> 7. **EXPLAIN OR ABSTAIN.** "Which markers mattered — or no answer at all."
>
> Above stations 2 and 6, place two small teal callout tags with a lock icon:
> **"Nothing is learned from test patients"** and **"Rules sealed in advance"**.
>
> **BOTTOM — TECHNOLOGY USED.** Four horizontal bands, each with a bold label on
> the left and evenly spaced logo chips on the right. Each chip is a logo
> placeholder square plus a name beneath.
> - Band 1, violet — **QUANTUM:** Qiskit · D-Wave Ocean (neal) · Statevector
>   simulation · IBM Quantum hardware.
> - Band 2, navy — **MACHINE LEARNING:** Python · scikit-learn · NumPy · SciPy ·
>   SHAP.
> - Band 3, teal — **BACKEND:** FastAPI · Python · file-based artifacts ·
>   pytest.
> - Band 4, green — **FRONTEND:** Next.js · React · TypeScript · Tailwind CSS ·
>   Recharts.
>
> In the far bottom-right, a small bordered box, three short lines:
> **RUNS ON A LAPTOP** · "Whole pipeline in minutes." · "One new patient scored
> in about 0.2 seconds."
>
> **Strict rules for this slide:** exactly seven stations, no branches, no
> return arrows. No version numbers. No file names. No code. The two quantum
> stations are the only violet items in the top half.
>
> **3-second skim test:** one straight arrow line → it is built and it runs ·
> two violet boxes → only two parts are quantum · four logo bands → a real,
> ordinary stack under it.

---

## SLIDE 4 — FEASIBILITY AND VIABILITY

*(Feasibility analysis; potential challenges and risks; strategies to overcome.)*

**Prompt to paste:**

> Generate a 16:9 SIH 2026 hackathon slide titled **FEASIBILITY AND VIABILITY**.
> Apply the Sigil master style template. Layout: a **left column** (about 38% of
> width) headed "Why it is feasible", and a **right block** (about 62%) headed
> "Risks and how we handle them", built as a **two-column compare** with arrows.
>
> **The golden rule for this slide:** every risk on the right must have a fix
> directly opposite it on the same row — no risk is left hanging.
>
> **LEFT COLUMN — WHY IT IS FEASIBLE.** Heading in navy. A small clean table with
> a teal header row, three columns: **Check · Status · Evidence**. Four rows,
> each with a green tick icon in the status cell:
> - Data is real and public — Done — "21,799 heart recordings from 18,869 people."
> - It already runs — Done — "All stages complete across three separate diseases."
> - It is cheap to deploy — Done — "12 measurements, not thousands."
> - It works on today's quantum computers — Done — "The circuit was checked on a
>   real quantum computer."
>
> Beneath the table, one green highlighted strip: **NO NEW HARDWARE NEEDED.**
> "Everything runs on an ordinary laptop today."
>
> **RIGHT BLOCK — RISKS AND HOW WE HANDLE THEM.** Five rows. Each row: a coral
> risk card on the left, a bold navy arrow, a green fix card on the right. Each
> card is one icon plus a bold 2–3 word heading plus one short line.
> 1. Coral **THE MODEL CHEATS.** "It could secretly see the test answers." →
>    Green **ONE FIXED SPLIT.** "Patients are separated once, up front, and
>    scrambled-label tests confirm it."
> 2. Coral **WE OVERCLAIM.** "Excitement makes teams exaggerate results." →
>    Green **SEALED IN ADVANCE.** "The rules were locked and time-stamped before
>    any result existed."
> 3. Coral **TOO FEW PATIENTS.** "Small studies show differences that are noise."
>    → Green **WE MOVED ARMS.** "The main comparison runs on 4,356 held-out
>    recordings per split."
> 4. Coral **REAL MACHINES ARE NOISY.** "Quantum computers make errors." →
>    Green **MEASURED THE GAP.** "Hardware matched the simulation to within its
>    own noise level."
> 5. Coral **REAL LIFE IS RARER.** "Disease is far rarer in the street than in a
>    hospital." → Green **TESTED AT LOW RATES.** "Re-checked at 1% — 14 people
>    screened per case found."
>
> Along the very bottom, a full-width navy strip in white text:
> **THE HONEST FINDING: ordinary computer models were more accurate. We report
> that, and we still recommend the panel.**
>
> **Strict rules for this slide:** the bottom navy strip is mandatory and must be
> quoted word for word. All five risk cards are the same size; all five fix cards
> are the same size. No percentages other than the two shown.
>
> **3-second skim test:** four green ticks → it works already · five coral-to-
> green rows → they thought about what could go wrong · one dark strip →
> they told the truth even when it hurt.

---

## SLIDE 5 — IMPACT AND BENEFITS

*(Potential impact on the target audience; social, economic and other benefits.)*

**Prompt to paste:**

> Generate a 16:9 SIH 2026 hackathon slide titled **IMPACT AND BENEFITS**. Apply
> the Sigil master style template. Layout: a **2×2 panel grid** on the left two
> thirds headed "Who it helps", and a **vertical stack of three benefit cards**
> on the right third headed "The benefit".
>
> **The golden rule for this slide:** each of the four audiences gets exactly one
> promise, in their own words, with no medical jargon at all.
>
> **LEFT — WHO IT HELPS (2×2 grid, equal cells, each with a coloured header
> strip, one flat icon of a friendly fully-clothed Indian person, a bold 2-word
> heading and one line):**
> - Green cell, a woman holding a small report. **FOR PATIENTS.** "A test cheap
>   enough to actually be offered — and it never fakes confidence."
> - Navy cell, a doctor at a desk. **FOR DOCTORS.** "It shows which measurements
>   drove the answer, and stays quiet when unsure."
> - Teal cell, a district hospital building. **FOR HOSPITALS.** "Twelve
>   measurements fit a district lab. Thousands never will."
> - Violet cell, a person at a whiteboard with a sealed document.
>   **FOR RESEARCHERS.** "A method anyone can re-run and check, line by line."
>
> **RIGHT — THE BENEFIT (three stacked cards, each with a very large number in
> its accent colour, a bold heading and one line):**
> - **3.4x** — **FEWER BLIND SPOTS.** "Fewer patients where every marker in the
>   panel fails at once — on the gene arm."
> - **14.4** — **PEOPLE SCREENED PER CASE FOUND.** "On the heart arm, at a realistic 1%
>   disease rate, not a hospital rate."
> - **480x** — **LESS COMPUTATION.** "Fewer quantum computations per patient —
>   up to 4,000x on the heart arm."
>
> Below the three cards, one small teal box with a lock icon:
> **IT CAN SAY "I DON'T KNOW."** "In screening, a confident wrong answer is worse
> than no answer."
>
> **Strict rules for this slide:** the words "cure", "diagnose" and "guarantee"
> appear nowhere. No claim about lives saved, money saved, energy or carbon. The
> "3.4x" must carry "on the gene arm" on the slide. All four people illustrations
> are the same scale and the same drawing weight.
>
> **3-second skim test:** four faces → four groups of real people benefit · three
> huge numbers → the benefit is measured, not asserted · one lock box → it knows
> when to stop.

---

## SLIDE 6 — RESEARCH AND REFERENCES

*(Details and links of reference and research work.)*

**Prompt to paste:**

> Generate a 16:9 SIH 2026 hackathon slide titled **RESEARCH AND REFERENCES**.
> Apply the Sigil master style template. Layout: **three vertical reference
> blocks** across the top 70%, and a full-width **link strip** of six buttons
> across the bottom 25%.
>
> **The golden rule for this slide:** this slide must look like a bibliography,
> not a poster — dense, tidy, numbered, and obviously real.
>
> **BLOCK 1 — teal header: DATASETS WE USED.** A boxed numbered list, small type,
> each entry two lines (name and licence):
> 1. PTB-XL ECG database — 21,799 recordings, 18,869 patients — PhysioNet,
>    CC BY 4.0.
> 2. Gene expression cancer RNA-Seq — 801 samples, 20,531 genes — UCI Machine
>    Learning Repository, CC BY 4.0.
> 3. Parkinson's telemonitoring voice data — 756 recordings — UCI Machine
>    Learning Repository, CC BY 4.0.
>
> Under the list, a small grey note: "Every dataset is public. Licence text and
> the required citation are recorded in full in our data cards."
>
> **BLOCK 2 — violet header: METHODS WE BUILT ON.** A boxed numbered list, one
> line each, author-year style:
> 4. Havlíček et al., "Supervised learning with quantum-enhanced feature spaces",
>    Nature, 2019.
> 5. Huang et al., "Power of data in quantum machine learning", Nature
>    Communications, 2021 — projected quantum kernels.
> 6. Lucas, "Ising formulations of many NP problems", Frontiers in Physics, 2014
>    — the optimisation form we use.
> 7. Lundberg & Lee, "A unified approach to interpreting model predictions",
>    NeurIPS, 2017 — explanations.
> 8. Niculescu-Mizil & Caruana, "Predicting good probabilities with supervised
>    learning", ICML, 2005 — calibration.
> 9. Wagner et al., "PTB-XL, a large publicly available ECG dataset", Scientific
>    Data, 2020.
>
> **BLOCK 3 — navy header: HOW WE CHECKED OURSELVES.** Four short items, each
> with a small tick icon:
> - Rules sealed and time-stamped before results — hash `8735533aa890…`
> - Scrambled-label control on all three diseases — score collapses to chance.
> - 277 automated tests, run on every change.
> - Live demo replays the measured pipeline exactly.
>
> **BOTTOM — LINK STRIP.** Six equal rounded buttons in a row, each with a small
> icon and a two-word label, in navy with white text:
> **PROJECT REPO · DEMO VIDEO · LIVE DEMO · SEALED PROTOCOL · FULL DOCS ·
> DATA CARDS**
>
> **Strict rules for this slide:** references are numbered continuously 1–9. No
> reference is described as proving our results. Keep type small and even — this
> slide is allowed to be dense. No decorative illustration anywhere.
>
> **3-second skim test:** three tidy numbered blocks → they actually read the
> literature · a hash and a test count → the work is auditable · six buttons →
> everything is one click away.

---

## Before you generate

1. Confirm the reference numbers 4–8 against `docs/REFERENCES.md` — anything not
   yet opened at its DOI must be verified before it goes on a slide.
2. Replace the six link buttons with real URLs.
3. Re-read the honesty rules in Section A once more against the finished images.
   Any slide that reads as "quantum beat classical" is a failed slide, no matter
   how good it looks.


<br>

===============================================================================

# SECTION C — CLINICAL DECK (current default)

Section A/B above is the bright infographic look. Section C is the same content
in a **clinical** register: a slide that looks like a diagnostic report, not a
poster. Use **C-1** at the top of every image prompt, then paste **C-2** for the
opening slide. Do not mix Section A and Section C in one deck.

---

## C-1 — MASTER DESIGN PROMPT (paste at the top of every slide prompt)

**Prompt to paste:**

> You are designing slides for **Sigil**, a screening platform submitted to
> Smart India Hackathon 2026, problem **SIH26139**, MedTech / BioTech /
> HealthTech. Apply every rule below to every slide you generate. These rules
> override any default styling you would otherwise use.
>
> **WHAT THE PROJECT IS, in plain English.** Screening tests today are either
> too expensive to offer everybody, or they use a set of markers that all go
> wrong on the *same kind of patient* — so the same people get missed, over and
> over, and nobody finds out until it is late. Sigil uses quantum optimisation
> to pick **12 measurements out of thousands**, chosen so that they **fail
> differently from each other**. It then compares a new patient against known
> patients, gives a calibrated probability, and **refuses to answer** when the
> patient does not resemble anything it has seen. Every result was benchmarked
> against ordinary computer models under a protocol that was **sealed and
> time-stamped before anything was run**.
>
> **THE LOOK — clinical, not promotional.** The slide should read like a
> well-set diagnostic report or a modern medical-device interface: calm,
> precise, evidence-forward. Pure white background. Content organised in
> hairline-ruled fields and rectangular blocks with **1px light-grey borders and
> square or barely-rounded corners — no drop shadows, no card elevation, no
> gradients, no glow**. Structure comes from rules, alignment and generous white
> space, never from colour fills. A block may carry a single thin coloured rule
> along its top edge; interiors stay white or very pale grey.
>
> **GRID.** 16:9 landscape. A strict 12-column grid with wide, equal outer
> margins. Everything snaps to it. Blocks in a row are identical in height,
> width and internal padding. Optical alignment is graded — a misaligned edge
> ruins the slide.
>
> **FIXED FURNITURE — every slide.**
> - Team name top-left, small, uppercase, letter-spaced, grey.
> - SIH 2026 logo top-right; leave a clean empty rectangle placeholder if no
>   logo is supplied.
> - Slide title top-left under the header, large, bold, deep navy, ALL CAPS.
> - A single hairline rule the full content width beneath the title.
> - A thin footer rule with a small grey slide number bottom-right.
>
> **COLOUR — restrained, six only, used sparingly.**
> - Deep navy ink — titles, structure, most type.
> - Slate grey — secondary type, hairlines, borders.
> - Clinical teal — evidence, verification, anything checked or sealed.
> - Indigo / violet — **reserved exclusively for the two quantum steps.** If it
>   is violet, it is quantum. Nothing else may be violet.
> - Muted coral — problems, risks, warnings. Desaturated, never alarm-red.
> - Muted green — confirmed outcomes and benefits.
> Colour covers a small fraction of the slide. White dominates. No slide-wide
> tints, no neon, no dark mode, no more than three accent colours visible at
> once.
>
> **TYPE — three tiers, absolute.**
> - Tier 1, slide title: largest, bold, ALL CAPS, navy.
> - Tier 2, block headings: bold, uppercase, letter-spaced, **maximum 4 words**,
>   coloured to match that block's accent rule.
> - Tier 3, body: one or two short lines, **maximum 14 words total**, sentence
>   case, plain conversational English, slate grey.
> Figures are the exception: one headline number per block may be set very
> large, in that block's accent colour, in a tabular-figure style — at most
> three such numbers on a slide. Every headline number carries a small grey unit
> or qualifier line directly beneath it.
>
> **ICONS.** Thin single-weight line icons only, uniform stroke width, uniform
> size, monochrome in the block's accent colour. Clinical and literal — a
> waveform, a vial, a lock, a seal, a signpost, a grid of squares. Never
> photographic, never 3D, never filled illustration, never emoji.
>
> **SKIMMABILITY CONTRACT — the most important rule.** A non-technical judge
> must grasp the *shape* of the slide in three seconds without reading a full
> sentence: how many parts there are, which part is the point, and whether it is
> good news or a risk. Blocks, rules and headline numbers carry that. Sentences
> are for the judge who leans in.
>
> **LANGUAGE — always substitute the left column, never write the right.**
> markers / measurements (not features or biomarker panel) · picking a small set
> that fails differently (not QUBO or combinatorial optimisation) · quantum
> optimisation (not simulated annealing over a binary quadratic model) ·
> compares a new patient to known patients (not projected quantum kernel Gram
> matrix) · how sure it is (not calibrated posterior probability) · it refuses
> to answer (not abstention at 0.90 coverage) · sealed before we ran anything
> (not pre-registered hash commitment) · checked on a real quantum computer (not
> transpiled onto a 156-qubit Heron r2) · one measurement per patient, not per
> pair (not O(n) versus O(n²)).
>
> **HONESTY RULES — non-negotiable, these are graded.** Sigil's differentiator
> is that it is verifiable, so the deck must never overstate.
> - Never write or imply "quantum advantage", "quantum beat classical", or "more
>   accurate than classical". Ordinary models won on accuracy and we say so.
> - Never write "our results were produced on quantum hardware". The only
>   permitted sentence is "the circuit was checked on a real quantum computer".
> - Never state any saving in kWh, joules or carbon. Savings are stated as
>   runtime and number of computations only.
> - Never quote "3.4x" unqualified — it is **3.4x on the gene arm**, and the
>   words "on the gene arm" must appear on the slide beside it.
> - Never invent a figure. Only numbers supplied in the slide prompt may appear.
>
> **NEVER.** No photographs, stock imagery, 3D renders or glassmorphism. No
> paragraph, and no sentence longer than 14 words. No code, file names, library
> versions or hashes except where a prompt asks for one. No medical gore, no
> patient photographs, no real hospital or vendor branding. No cartoon atoms,
> glowing orbs, Bloch spheres or sci-fi quantum clichés — quantum is drawn as
> clean circuit lines, connected nodes, or a grid of selected markers. No chart
> without an axis label, and no pie charts. No block without an icon, and no
> icon without a Tier 2 label. Do not invent extra text: render the wording
> given in the slide prompt verbatim and nothing else.


- - -

## C-2 — SLIDE 1: PROBLEM · SOLUTION · USP

**Speaker's framing this slide has to carry.** We only go to the doctor once
symptoms show, and by then the disease has a head start. Screening healthy
people instead raises two problems: it is far too expensive to run a full assay
on someone who feels fine, and disease does not present the same way in every
patient — so a panel chosen badly misses the same people every time. Sigil
compresses thousands of measurements to 12 complementary markers, chosen the way
an investment portfolio is diversified, so they do not all fail on the same
patient.

**Prompt to paste (after C-1):**

> Generate a 16:9 slide titled **THE PROBLEM, AND WHAT WE BUILT**. Apply the
> Sigil clinical master design in full.
>
> **Layout — three horizontal registers, stacked, separated by full-width
> hairline rules.** Register 1 occupies the top ~32%, register 2 the middle
> ~38%, register 3 the bottom ~30%. Each register carries a small uppercase
> letter-spaced grey label on its far left: **THE PROBLEM**, **OUR SOLUTION**,
> **WHY IT IS OURS**.
>
> **The golden rule for this slide:** the reader must travel top to bottom and
> feel one movement — screening is impossible today, here is the one idea that
> makes it possible, and here is why nobody else has it. The middle register is
> the visual centre of gravity.
>
> **REGISTER 1 — THE PROBLEM.** Three equal blocks in a row, each with a thin
> coral rule along its top edge, one thin line icon, a bold uppercase heading of
> at most four words, and one short line beneath.
> 1. Icon: a clock beside a descending waveform. **WE ARRIVE TOO LATE.**
>    "We see a doctor once symptoms show. The disease already has a head start."
> 2. Icon: a sequencing rack beside a long price tag. **SCREENING COSTS TOO
>    MUCH.** "A full 20,531-gene assay needs a sequencing lab. Nobody runs that
>    on healthy people."
> 3. Icon: five identical warning triangles in a row, all lit at once.
>    **THE MARKERS FAIL TOGETHER.** "Disease presents differently in different
>    patients. A badly chosen panel misses the same people."
>
> **REGISTER 2 — OUR SOLUTION.** One wide full-width block, white interior, thin
> indigo rule along its top edge, noticeably taller than any block above or
> below it. Inside, on the left two thirds, the hero sentence set large in navy,
> the only body text in this register:
> **"Twelve cheap markers, chosen by quantum optimisation so they fail
> differently — and a system that says 'I don't know' when it doesn't know."**
> Directly beneath it, one smaller italic grey line: *"Chosen the way an
> investment portfolio is diversified: never all wrong on the same patient."*
> On the right third, a clinical diagram: a dense grid of faint grey squares
> with exactly **12 squares picked out in indigo, deliberately scattered rather
> than clustered**, a hairline bracket beneath, and small grey type reading
> **"12 chosen from 20,531 · cheap enough for a district hospital"**.
>
> **REGISTER 3 — WHY IT IS OURS.** Four equal blocks in a row. Each has a thin
> accent rule on top, a thin line icon, a bold uppercase heading of at most four
> words, and one short line. The first two also carry one very large tabular
> figure in their accent colour; the last two carry no figure.
> 1. Indigo, icon of scattered versus clustered dots. Figure **3.4x**.
>    **SMART MARKER SELECTION.** "Fewer patients where the whole panel fails at
>    once — on the gene arm."
> 2. Indigo, icon of two patient outlines joined by a clean circuit line. Figure
>    **480x**. **QUANTUM PATIENT COMPARISON.** "One computation per patient, not
>    per pair — up to 4,000x on the heart arm."
> 3. Teal, icon of a hand raised beside a question mark. **IT CAN ABSTAIN.**
>    "When the patient resembles nothing it has seen, it declines to answer."
> 4. Teal, icon of a small chip beside a tick. **CHECKED ON REAL HARDWARE.**
>    "The circuit was checked on a real quantum computer, not only simulated."
>
> Directly beneath register 3, one full-width strip with a thin navy rule above
> it, centred, in navy, set slightly larger than body type:
> **"Not a genetic-testing dashboard — a screening method built, sealed and
> checked before any result existed."**
>
> **Footer.** A single hairline rule, and beneath it in small grey type, left
> aligned: Problem Statement **SIH26139** · MedTech / BioTech / HealthTech ·
> Software. Slide number on the right.
>
> **Strict rules for this slide:** the middle register contains exactly one
> sentence, one italic line and one diagram — no bullets. All three problem
> blocks are identical in size and icon scale; so are all four bottom blocks.
> Indigo appears only in the middle register and the first two bottom blocks.
> Block 4 must read "the circuit was checked" and must never say that results
> were produced on quantum hardware. The word "accuracy" appears nowhere, and
> nothing on this slide claims to beat anything.
>
> **3-second skim test:** three coral blocks → screening is broken in three ways
> · one tall indigo block with twelve scattered squares → they fixed it with one
> idea · four bottom blocks, two with big figures → cheaper, smarter, safer,
> and actually checked.

---

### Wording to say out loud, matched to this slide

- **Register 1.** "We only go to the doctor once symptoms show — and by then the
  disease has a head start. So we screen healthy people instead. That raises two
  problems. Cost: a full 20,531-gene assay needs a sequencing lab, and you never
  run that on someone who feels fine. And choice: disease doesn't present the
  same way in every patient, so a panel that catches one presentation misses the
  others — the same people, every time."
- **Register 2.** "So we compress it to twelve markers, cheap enough for a
  district hospital to run routinely. And we choose those twelve with quantum
  optimisation, so they don't fail on the same patients — the same idea as
  diversifying an investment portfolio."
- **Register 3.** "Marker selection is our key innovation. A quantum kernel then
  compares a new patient to known cases and produces a risk score. If it isn't
  confident, it abstains rather than guessing. And the circuit itself has been
  checked on a real quantum computer, not only simulated."
- **The USP line.** "Research-backed quantum optimisation, smarter marker
  selection, and a circuit checked on real hardware — a smaller, smarter, more
  practical way to screen."

**Two sentences to avoid saying**, because the honesty rules and
`ml/tests/test_claims_consistency.py` both forbid them: "our results were
produced on quantum hardware" (they were simulated — only the circuit and one
83-patient feature run touched a QPU), and anything implying the quantum model
was more accurate than the classical ones (it was not, and we say so on the
feasibility slide).


- - -

## C-3 — SLIDE 2: TECHNICAL APPROACH (rebuild, with specs)

**This is a repair-and-extend prompt**, written against a render that was close
but had four defects: a garbled overlapping label between CALIBRATE and
ABSTENTION, a "One measurement per patient" arrow pointing right-to-left against
the flow, a legend eating a quarter of the lower-left, and a laptop mockup
competing with the diagram for the eye.

**Four changes:** overlaps and backwards arrows explicitly forbidden · legend
deleted · the interface panel replaced by a **technology stack** · every box
given a grey monospace **spec line** carrying the real parameters.

**Why the spec lines matter.** "Quantum optimisation" invites *"what optimiser?"*
"QUBO, 300 binary variables, neal simulated annealing, 500 reads, 1-swap
refinement" ends that line of questioning before it starts.

**Every spec traces to source** — `screen.py:24` (300 candidates),
`qubo_select.py:70-73` (`PANEL_SIZE = 12` sealed, `NUM_READS = 500`, 1-swap
polish), `quantum_kernel.py:7-9` (Y-rotations scaled by bandwidth, linear CZ
chain, 36 Pauli X/Y/Z observables), `bandwidth.json` (c = 0.2),
`calibration.json` (isotonic, `isotonic_min_rows` 200, calibration split only,
tiers 0.20/0.60 sealed), `abstention.json` (confidence `|2p - 1|`, sealed
coverage target 0.90), `hardware_ptbxl.json` (`ibm_fez`, 4,096 shots, depth
12 -> 15).

**Keep in your pocket, not on the slide.** `qubo_select.py:38-45` records that
**the annealer alone loses to greedy**, and the 1-swap refinement does most of
the optimisation — which is why the script writes `raw_anneal`, `refined` and
`greedy_reference` side by side. If a judge asks whether the quantum part is
doing the lifting, give that answer directly. Being found out by it is far worse
than volunteering it.

**Prompt to paste (after C-1):**

> Generate a 16:9 slide titled **TECHNICAL APPROACH**. Apply the Sigil clinical
> master design, with the rules below overriding it where they conflict.
>
> Rebuild the existing diagram exactly as described. Keep its four-block
> structure and its named arrows. Change only what is listed here.
>
> **Subtitle**, under the title in medium grey: "From 20,531 measurements to a
> 12-marker panel — one study, end to end."
>
> **DEFECTS TO FIX.** No two text elements may overlap or collide anywhere on the
> slide; every arrow label sits in its own clear space on a small white chip that
> interrupts the line. The flow runs strictly left to right — **no arrow may
> point backwards or right-to-left**. Every arrow is straight with right-angle
> bends only, and no arrow crosses another. **Delete the legend entirely.**
>
> **BOX ANATOMY — every box has four parts, in this order:**
> - A **solid filled header bar** in the box's accent colour, with a small white
>   circular number chip at its left and the component name in white uppercase
>   letter-spaced type.
> - A white body with one plain-English line in dark slate.
> - A thin hairline rule.
> - A **spec line** in small grey monospace type giving the technical detail.
> No pale-tinted box interiors and no coloured text on pale fill.
>
> **COLUMN 1 — COHORT.** Three boxes stacked vertically, navy headers.
> 1. **PATIENT DATA** — "Public ECG, gene expression and voice datasets."
>    *Spec:* 21,799 recordings · 18,869 patients · 12-lead · 120 extracted
>    features
> 2. **PATIENT SPLIT** — "Split once at patient level, before anything is
>    learned." *Spec:* dataset authors' strat_fold · 5 folds · 0 patients span
>    two folds
> 3. **CLEAN AND SCREEN** — "Ordinary statistics, fitted on training rows only."
>    *Spec:* median impute · percentile clip · standardise · univariate AUROC rank
> Arrow 1→2 "Raw recordings". Arrow 2→3 "Training patients only". Arrow 3→4
> **"20,531 → 300 candidates"**.
>
> **COLUMN 2 — OUR CONTRIBUTION.** Two boxes with indigo headers, drawn 25%
> larger than every other box, enclosed in a bracket with a solid indigo tab
> reading **OUR CONTRIBUTION**.
> 4. **PANEL SELECTOR** — "Quantum optimisation picks 12 markers that fail
>    differently." *Spec:* QUBO, 300 binary variables · neal simulated annealing,
>    500 reads · 1-swap refinement · objective = strength − shared-error overlap
> 5. **QUANTUM KERNEL** — "Compares a new patient to known patients."
>    *Spec:* 12 qubits · angle encoding, bandwidth c=0.2 · linear CZ entangler ·
>    Pauli X/Y/Z readout, 36 dims · exact statevector
> Arrow 4→5 **"300 → 12 markers"**.
>
> Below column 2, one **dashed teal box** connected upward to box 5 by a dashed
> teal arrow labelled "The same circuit, submitted":
> 9. **REAL QUANTUM COMPUTER** — "The circuit was checked on IBM hardware.
>    Results here are exact simulation." *Spec:* ibm_fez, 156-qubit Heron r2 ·
>    4,096 shots · depth 12 → 15 transpiled
>
> **COLUMN 3 — EVALUATION.** Three boxes stacked vertically. The arrow from box 5
> to box 6 runs **left to right** and is labelled "One measurement per patient,
> not per pair".
> 6. Navy. **MODEL BOARD** — "Quantum and ordinary models, all on the same 12
>    markers." *Spec:* 9 models × 5 folds · AUROC · 2,000-resample paired
>    bootstrap
> 7. Teal. **CALIBRATE AND TIER** — "Turns a score into a probability a clinician
>    can act on." *Spec:* isotonic regression · fitted on the calibration split
>    only · tiers 0.20 / 0.60, sealed
> 8. Teal. **ABSTENTION GATE** — "Declines to answer when the patient looks
>    unfamiliar." *Spec:* confidence |2p − 1| · sealed coverage target 0.90
> Arrow 6→7 labelled "Scores". Arrow 7→8 labelled "Calibrated probability" — this
> label must sit clear of both boxes and must not overlap any other text. A short
> arrow leaves box 8 downward labelled **"If unsure → no answer"**, ending in a
> small open circle.
>
> **COLUMN 4 — TECHNOLOGY STACK.** This replaces the interface panel entirely:
> **no laptop, no phone, no browser window, no screenshot, no mockup anywhere on
> this slide.** A tall panel separated from the diagram by a full-height hairline
> rule, headed **TECHNOLOGY STACK**. Inside, four stacked layer bars, full panel
> width, each with a solid coloured left edge, a bold uppercase layer label, and
> its tools listed beneath in small type:
> - Indigo edge, **QUANTUM:** Qiskit · D-Wave Ocean (neal) · statevector
>   simulation · IBM Quantum Runtime
> - Navy edge, **MACHINE LEARNING:** scikit-learn · NumPy · SciPy · SHAP · SPSA
> - Teal edge, **SERVICE:** FastAPI · Python 3.11 · file-based artifacts · pytest
> - Green edge, **INTERFACE:** Next.js · React · TypeScript · Tailwind · Recharts
> Beneath the four bars, a small bordered box headed **RUNS ON A LAPTOP** with
> three short lines: "Whole pipeline in minutes." · "One patient scored in ~0.2
> seconds." · "277 automated tests on every change."
>
> **BOTTOM ROW — serving**, two wide flat boxes with teal and green headers,
> spanning the width beneath columns 1 to 3.
> **ARTIFACT STORE + API** — "FastAPI reads saved results. It never trains."
> **WEB INTERFACE** — "Next.js worklist, patient card and explanation."
> Arrow from box 8 down into the first, labelled "Saved results". Arrow between
> them labelled "Reads cached files, never trains".
>
> **Footer.** Hairline rule, then small grey type left aligned: Problem Statement
> **SIH26139** · MedTech / BioTech / HealthTech · Software. Slide number right.
>
> **Strict rules for this slide:** exactly nine numbered boxes plus the two
> serving boxes. No legend. No device, screenshot or interface mockup of any
> kind. No text overlaps another element anywhere. No backwards arrows. Only
> boxes 4 and 5 are indigo. Box 9 must say the circuit was checked and must never
> say results were produced on quantum hardware. No accuracy figure, score or
> ranking appears anywhere on this slide. Spec lines are the only monospace type
> on the slide.
>
> **3-second skim test:** one clean left-to-right flow → it is a real study that
> runs · two oversized indigo boxes → that is the part they invented · a
> four-layer stack on the right → an ordinary engineering stack underneath · grey
> spec lines throughout → they can defend every stage.

### Wording to say out loud, matched to this slide

- **Column 1.** "A real cohort — 21,799 ECGs from nearly nineteen thousand
  patients, using the dataset authors' own folds, so no patient appears on both
  sides. The split happens first, before anything is learned. That is what stops
  the model quietly seeing its own test."
- **Column 2.** "Only these two stages are quantum, and they are ours. The first
  is a QUBO over three hundred binary variables — pick twelve markers, reward
  strength, penalise markers that fail on the same patients. The second encodes
  those twelve as rotations on twelve qubits and reads out thirty-six Pauli
  expectations. One circuit run per patient, not one per pair."
- **The dashed box.** "That circuit has been submitted to a real quantum computer
  — `ibm_fez`, a 156-qubit Heron. To be precise: the circuit was checked on
  hardware. The results are exact simulation, and we say so."
- **Column 3.** "Nine models, five folds, all on the same twelve markers, scored
  with a two-thousand-resample paired bootstrap. Isotonic calibration fitted only
  on the calibration split, tiers sealed in advance, and an abstention gate that
  declines when confidence is low."
- **The stack.** "Underneath it is an ordinary stack — Qiskit and Ocean, then
  scikit-learn, then FastAPI, then Next.js. The whole pipeline runs on a laptop
  in minutes, one patient in about two tenths of a second, with 277 tests on every
  change."

- - -

## C-4 — SLIDE 3: FEASIBILITY AND VIABILITY

**Built on the team's own earlier slide 3**, simplified to the clinical rules and
with every risk given a response. Two claims from that draft were removed:
**"smartphones"** (there is no mobile app in this repo — the frontend is a
desktop-layout Next.js web app) and **"100% offline-first app"**
(`docs/FRONTEND.md:97` supports "runs offline; no network dependency at demo
time", which is a demo property, not an installable offline app). The true and
still-strong version is: nothing leaves the laptop.

**What this slide has to do.** Prove it can be deployed, name what could go
wrong, answer each one, and **volunteer the result that works against us**
before a judge asks. The closing navy strip is the whole slide.

Figures verified against `artifacts/`: quantum ranks **3 of 9** on arm C
(`pca12_rbf_svm` 0.8314 vs `quantum_svm_trained` 0.8089); permutation controls
1.0000 -> 0.5229 (A), 0.7671 -> 0.4260 (B), 0.8059 -> 0.4894 (C); 277 tests
collected. Cohort origins: TCGA is US, PTB-XL is German, the Parkinson's voice
data is Turkish (Istanbul University) — so "US, German and Turkish" is exact.

**Prompt to paste (after C-1):**

> Generate a 16:9 slide titled **FEASIBILITY AND VIABILITY**. Apply the Sigil
> clinical master design in full.
>
> **Layout — two columns above a full-width closing strip.** The left column is
> ~38% of the width and holds three stacked sections. The right column is ~62%
> and holds one risk block. A full-height hairline rule separates the columns.
> Beneath both, a full-width navy strip closes the slide.
>
> **The golden rule for this slide:** the left column answers "can it actually be
> deployed", the right answers "what could go wrong", and the strip at the bottom
> volunteers the one result that works against us — before a judge can ask for
> it.
>
> **LEFT COLUMN** — three sections stacked vertically, each with a small
> uppercase letter-spaced heading in its accent colour, a thin rule beneath the
> heading, and three short lines each led by a thin line icon. Sections are
> separated by hairline rules.
>
> Section 1, heading in navy: **HIGH ADOPTION POTENTIAL**
> - Icon of an ECG lead. "Uses standard 12-lead ECGs. No new hardware anywhere."
> - Icon of a crossed-out cloud. "Runs with no internet. No patient data leaves
>   the clinic."
> - Icon of a raised hand. "Built-in abstention escalates hard cases instead of
>   guessing."
>
> Section 2, heading in teal: **ECONOMIC FEASIBILITY**
> - Icon of a funnel over a price tag. "Compresses a 20,531-gene assay into a
>   12-marker panel."
> - Icon of an empty vial with a slash. "Voice and ECG need no reagents, no
>   recurring supplies."
> - Icon of a laptop. "Runs on an ordinary laptop. No supercomputer, no cloud
>   bill."
>
> Section 3, heading in green: **SOCIAL IMPACT**
> - Icon of a small rural clinic building. "Brings early screening to district
>   Health and Wellness Centres."
> - Icon of a ranked list. "Ranks the day's cases so scarce doctors see the
>   riskiest first."
> - Icon of scattered versus clustered dots. "The chosen panel fails 3.4x less
>   often on unusual patients — on the gene arm."
>
> **RIGHT COLUMN** — one wide bordered block with a coral header strip reading
> **RISKS AND CHALLENGES**. Inside, four rows separated by hairline rules. Each
> row holds a bold uppercase heading of at most three words in coral, one short
> line stating the risk in slate grey, and directly beneath it one short line in
> green led by a small tick, stating what we do about it.
> 1. **ACCURACY CEILING.** "Ordinary models still beat the quantum classifier —
>    it ranks 3rd of 9." ✓ "We report the full board, not only the sealed
>    comparison."
> 2. **HARDWARE MATURITY.** "Real quantum computers are still small and noisy."
>    ✓ "Results are exact simulation; the circuit itself was checked on IBM
>    hardware."
> 3. **DEMOGRAPHIC VALIDATION.** "Trained on US, German and Turkish cohorts."
>    ✓ "Prospective validation on Indian cohorts is required before any clinical
>    use."
> 4. **SCALING LIMITS.** "Wider panels risk barren plateaus and kernel
>    concentration." ✓ "We measured concentration at 12 markers and found none.
>    12 is the declared limit."
>
> **CLOSING STRIP** — full width, solid deep navy, white text, centred, set
> larger than body type, reproduced word for word:
> **"The honest finding: ordinary computer models were more accurate. We report
> that, and we still recommend the panel."**
>
> **Footer.** A single hairline rule, and beneath it in small grey type, left
> aligned: Problem Statement **SIH26139** · MedTech / BioTech / HealthTech ·
> Software. Slide number on the right.
>
> **Strict rules for this slide:** the closing navy strip is mandatory and must
> be reproduced word for word. Exactly three left sections of exactly three lines
> each, and exactly four risk rows. Every risk row must carry its green response
> line — a risk with no response is a failed slide. The words "on the gene arm"
> must stay attached to the 3.4x figure. Row 2 must say the circuit was checked
> on hardware and must never say results were produced on hardware. No indigo
> anywhere on this slide. No mention of smartphones, and no claim of an offline
> mobile application.
>
> **3-second skim test:** three tidy left sections → it is deployable, affordable
> and it helps someone · four coral rows each answered in green → they know
> exactly what is wrong with it · one dark strip → they told the truth even when
> it cost them.

### Wording to say out loud, matched to this slide

- **Left column.** "It is deployable today. Standard 12-lead ECGs, no new
  hardware, no internet — nothing leaves the clinic. It turns a twenty-thousand-
  gene assay into a twelve-marker panel with no reagents, and it runs on a
  laptop. Which means it can sit in a district Health and Wellness Centre and
  rank the day's cases so the one doctor sees the riskiest patients first."
- **Right column.** "Four things are wrong with it, and we will name them
  ourselves. Ordinary models are still more accurate — ours ranks third of nine.
  Quantum computers are still small and noisy, so our results are exact
  simulation and only the circuit was checked on hardware. Our cohorts are
  American, German and Turkish, so it needs prospective validation on Indian
  patients before it goes anywhere near a clinic. And wider panels would risk
  known quantum scaling problems, so twelve is a declared limit, not an
  accident."
- **The strip.** "So here is the finding we are not hiding. Ordinary computer
  models were more accurate. We report that, and we still recommend the panel —
  because the panel is what makes screening affordable, and that holds whichever
  model you score it with."

**If a judge pushes**, give the number directly: `pca12_rbf_svm` 0.8314 against
the quantum arm's 0.8089 on arm C. The sealed rule did fire — +0.0030
[0.0022, 0.0037] against `rbf_svm` — but it names one comparator, and against
the full board of nine the quantum arm ranks third. Report both or neither.


<br>

===============================================================================

# SECTION D — GAMMA PROMPT (paste-ready)

Gamma generates a whole deck from one brief, so this is a single block rather
than one prompt per slide. In Gamma choose **Paste in text → Generate**, set
*Amount of text per card* to **Preserve** (this stops it rewriting our wording),
*Image source* to **AI images** or **None**, and card count to **6**. Everything
between the rules below goes in the box.

---

**Prompt to paste into Gamma:**

> Create a 6-card presentation for **Sigil**, a hackathon submission to Smart
> India Hackathon 2026, problem SIH26139, MedTech / BioTech / HealthTech.
> Use my text exactly as written — do not rewrite, expand, summarise or invent
> any sentence, and do not add cards, statistics or claims of your own.
>
> **Design:** clinical and evidence-forward, like a modern diagnostic report or
> medical-device interface — not a marketing deck. White background. Structure
> from hairline rules, aligned columns and generous white space, never from
> coloured fills or shadows. Square or barely-rounded blocks with 1px light-grey
> borders. Palette, used sparingly: deep navy for titles and structure, slate
> grey for body text, clinical teal for evidence and verification, indigo
> reserved only for the quantum steps, muted coral for problems and risks, muted
> green for confirmed outcomes. Thin single-weight line icons, uniform stroke and
> size, monochrome. Headline figures set very large in the accent colour, with a
> small grey qualifier beneath. No photographs, no 3D, no gradients, no glow, no
> glassmorphism, no cartoon atoms or glowing orbs — quantum is drawn as clean
> circuit lines, connected nodes or a grid of selected markers.
>
> **Hard rules:** never write or imply "quantum advantage" or that quantum beat
> classical models — ordinary models were more accurate and we say so. Never
> write that our results were produced on quantum hardware; the only permitted
> sentence is "the circuit was checked on a real quantum computer". Never state
> any saving in energy, kWh or carbon. Always keep "on the gene arm" beside the
> figure 3.4x. No sentence longer than 14 words. No code, file names or version
> numbers.
>
> ---
>
> **Card 1 — THE PROBLEM, AND WHAT WE BUILT**
>
> The problem, in three parts:
> - **We arrive too late.** We see a doctor once symptoms show. The disease
>   already has a head start.
> - **Screening costs too much.** A full 20,531-gene assay needs a sequencing
>   lab. Nobody runs that on healthy people.
> - **The markers fail together.** Disease presents differently in different
>   patients. A badly chosen panel misses the same people.
>
> Our solution, set large and given the most space on the card:
> **"Twelve cheap markers, chosen by quantum optimisation so they fail
> differently — and a system that says 'I don't know' when it doesn't know."**
> Smaller line beneath: chosen the way an investment portfolio is diversified —
> never all wrong on the same patient. Show a dense grid of faint grey squares
> with exactly 12 scattered squares picked out in indigo, labelled "12 chosen
> from 20,531".
>
> Why it is ours, four blocks:
> - **3.4x — SMART MARKER SELECTION.** Fewer patients where the whole panel
>   fails at once — on the gene arm.
> - **480x — QUANTUM PATIENT COMPARISON.** One computation per patient, not per
>   pair — up to 4,000x on the heart arm.
> - **IT CAN ABSTAIN.** When the patient resembles nothing it has seen, it
>   declines to answer.
> - **CHECKED ON REAL HARDWARE.** The circuit was checked on a real quantum
>   computer, not only simulated.
>
> Footer line: Not a genetic-testing dashboard — a screening method built,
> sealed and checked before any result existed.
>
> ---
>
> **Card 2 — TECHNICAL APPROACH**
>
> How it runs, end to end — seven stations in one unbroken left-to-right line
> joined by arrows, no loops or branches. Stations 4 and 5 are indigo; nothing
> else on this card is indigo.
> 1. **Patient data.** ECG recordings, gene readings, voice samples.
> 2. **Split first.** Patients are separated before anything is learned.
> 3. **Clean and shortlist.** Down to 300 candidate markers.
> 4. **Pick the panel.** Quantum optimisation selects 12 that fail differently.
> 5. **Compare patients.** A 12-qubit circuit, one run per patient.
> 6. **Score and calibrate.** Turn the comparison into a real probability.
> 7. **Explain or abstain.** Which markers mattered — or no answer at all.
>
> Two small teal notes with a lock icon, above stations 2 and 6: "Nothing is
> learned from test patients" and "Rules sealed in advance".
>
> Technology used, four labelled bands:
> - **Quantum:** Qiskit · D-Wave Ocean · statevector simulation · IBM Quantum
>   hardware.
> - **Machine learning:** Python · scikit-learn · NumPy · SciPy · SHAP.
> - **Backend:** FastAPI · file-based artifacts · pytest.
> - **Frontend:** Next.js · React · TypeScript · Tailwind CSS · Recharts.
>
> Small boxed note: **Runs on a laptop.** Whole pipeline in minutes. One new
> patient scored in about 0.2 seconds.
>
> ---
>
> **Card 3 — FEASIBILITY AND VIABILITY**
>
> Why it can be deployed, in three groups:
> **High adoption potential** — Uses standard 12-lead ECGs; no new hardware
> anywhere. Runs with no internet; no patient data leaves the clinic. Built-in
> abstention escalates hard cases instead of guessing.
> **Economic feasibility** — Compresses a 20,531-gene assay into a 12-marker
> panel. Voice and ECG need no reagents and no recurring supplies. Runs on an
> ordinary laptop; no supercomputer and no cloud bill.
> **Social impact** — Brings early screening to district Health and Wellness
> Centres. Ranks the day's cases so scarce doctors see the riskiest first. The
> chosen panel fails 3.4x less often on unusual patients, on the gene arm.
>
> Risks and challenges, each with what we do about it:
> - **Accuracy ceiling.** Ordinary models still beat the quantum classifier — it
>   ranks 3rd of 9. We report the full board, not only the sealed comparison.
> - **Hardware maturity.** Real quantum computers are still small and noisy.
>   Results are exact simulation. The circuit itself was checked on IBM hardware.
> - **Demographic validation.** Trained on US, German and Turkish cohorts.
>   Prospective validation on Indian cohorts is required before any clinical use.
> - **Scaling limits.** Wider panels risk barren plateaus and kernel
>   concentration. We measured concentration at 12 markers and found none; 12 is
>   the declared limit.
>
> Full-width navy strip at the bottom, white text, word for word: **The honest
> finding: ordinary computer models were more accurate. We report that, and we
> still recommend the panel.**
>
> Do not mention smartphones and do not claim an offline mobile application.
>
> ---
>
> **Card 4 — IMPACT AND BENEFITS**
>
> Who it helps, four blocks:
> - **For patients.** A test cheap enough to actually be offered — and it never
>   fakes confidence.
> - **For doctors.** It shows which measurements drove the answer, and stays
>   quiet when unsure.
> - **For hospitals.** Twelve measurements fit a district lab. Thousands never
>   will.
> - **For researchers.** A method anyone can re-run and check, line by line.
>
> The benefit, three large figures:
> - **3.4x** — fewer blind spots. Fewer patients where every marker in the panel
>   fails at once — on the gene arm.
> - **14.4** — people screened per case found, on the heart arm. At a realistic 1% disease
>   rate, not a hospital rate.
> - **480x** — less computation. Fewer quantum computations per patient — up to
>   4,000x on the heart arm.
>
> Small teal box: **It can say "I don't know."** In screening, a confident wrong
> answer is worse than no answer.
>
> Do not use the words cure, diagnose or guarantee. Make no claim about lives
> saved or money saved.
>
> ---
>
> **Card 5 — RESEARCH AND REFERENCES**
>
> Datasets we used:
> 1. PTB-XL ECG database — 21,799 recordings, 18,869 patients — PhysioNet,
>    CC BY 4.0.
> 2. Gene expression cancer RNA-Seq — 801 samples, 20,531 genes — UCI Machine
>    Learning Repository, CC BY 4.0.
> 3. Parkinson's telemonitoring voice data — 756 recordings — UCI Machine
>    Learning Repository, CC BY 4.0.
>
> Methods we built on:
> 4. Havlíček et al., Supervised learning with quantum-enhanced feature spaces,
>    Nature, 2019.
> 5. Huang et al., Power of data in quantum machine learning, Nature
>    Communications, 2021.
> 6. Lucas, Ising formulations of many NP problems, Frontiers in Physics, 2014.
> 7. Lundberg and Lee, A unified approach to interpreting model predictions,
>    NeurIPS, 2017.
> 8. Niculescu-Mizil and Caruana, Predicting good probabilities with supervised
>    learning, ICML, 2005.
> 9. Wagner et al., PTB-XL, a large publicly available ECG dataset, Scientific
>    Data, 2020.
>
> How we checked ourselves:
> - Rules sealed and time-stamped before results existed.
> - Scrambled-label control on all three diseases — the score collapses to
>   chance.
> - 277 automated tests, run on every change.
> - The live demo replays the measured pipeline exactly.
>
> A row of six link buttons: Project repo · Demo video · Live demo · Sealed
> protocol · Full docs · Data cards.
>
> Keep this card dense and tidy like a bibliography. No illustration.
>
> ---
>
> **Card 6 — CLOSING**
>
> One line, centred, large: **Research-backed quantum optimisation, smarter
> marker selection, and a circuit checked on real hardware — a smaller, smarter,
> more practical way to screen.**
> Beneath it, small grey type: Problem Statement SIH26139 · MedTech / BioTech /
> HealthTech · Software.

**After Gamma generates:** it will usually soften "the circuit was checked on a
real quantum computer" into something stronger. Re-read every card against the
hard rules above and fix any sentence that implies results came from hardware or
that quantum beat classical — those are the two failures that cost marks.


<br>

===============================================================================

# SECTION E — IMAGE-GENERATION PROMPTS

Sections A–D are for tools that *set type*. This section is for image models
(Midjourney, Nano Banana / Gemini, GPT Image, Firefly), which garble long text.
So these prompts are written as one flowing paragraph — image models ignore
markdown structure — and carry as little text as possible. **Rule: put a
sentence in an image prompt only if you will accept it coming out misspelled.**
Anything that must be exact — the hero sentence, the figures, the honesty
wording — is typed over the image in PowerPoint or Gamma afterwards.

## E-1 — Slide 1 background artwork (no text, type goes on top)

> A clean clinical medical-infographic illustration on a pure white background,
> 16:9 landscape, flat vector line art in a single thin uniform stroke weight,
> arranged as three horizontal bands separated by thin light grey hairline
> rules, with wide empty margins and large areas of empty white space left
> deliberately clear for text. Top band: three small evenly spaced line icons in
> muted coral — a clock beside a falling waveform, a laboratory sequencing rack
> beside a long price tag, and five identical warning triangles in a row. Middle
> band, the visual centre: on the right, a dense grid of many faint pale grey
> squares with exactly twelve squares picked out in solid indigo, scattered
> widely and evenly across the grid rather than clustered together, with a thin
> bracket beneath the grid; the left two thirds of this band left completely
> empty and white. Bottom band: four small evenly spaced line icons — scattered
> versus clustered dots in indigo, two simple patient outlines joined by a clean
> horizontal circuit line in indigo, a raised hand beside a question mark in
> teal, and a small microchip beside a tick in teal. Restrained palette of deep
> navy, slate grey, clinical teal, indigo and muted coral on white. Precise,
> calm, evidence-forward, like a modern diagnostic report or medical-device
> interface. No text, no words, no letters, no numbers, no photographs, no 3D,
> no gradients, no shadows, no glow, no cartoon atoms, no glowing orbs, no Bloch
> spheres, no sci-fi imagery.

## E-2 — The single hero graphic (the one image worth reusing)

Use this on the title slide, the repo README and the thumbnail. It is the whole
idea in one picture: twelve markers chosen *apart* from each other.

> A minimal clinical vector diagram on a pure white background, square framing:
> a large evenly spaced grid of small pale grey rounded squares, roughly forty
> by twenty, representing thousands of measurements, with exactly twelve squares
> filled solid indigo and deliberately spread far apart across the grid so that
> no two chosen squares touch or cluster, each chosen square connected to the
> next by a very faint thin grey line suggesting a chosen set. Thin uniform
> stroke weight, flat vector, no shading, no shadows, no gradients, no
> perspective. Deep navy and indigo on white, generous white margin. Calm,
> precise, scientific. No text, no words, no letters, no numbers.

## E-3 — Pipeline artwork for the technical slide

> A clean flat vector diagram on a pure white background, 16:9 landscape: seven
> small square outlined stations in one perfectly straight unbroken horizontal
> row, evenly spaced, joined left to right by simple bold navy arrows, with no
> loops, no branches and no crossing lines. Each station contains one thin line
> icon in a single uniform stroke weight — a heartbeat waveform, a divided
> rectangle, a funnel, a small grid with a few highlighted cells, two dots
> joined by a circuit line, a rising probability curve, and a signpost with
> three arms. The fourth and fifth stations are drawn in indigo and every other
> station is navy. Two small teal padlock icons float above the second and sixth
> stations. Thin light grey hairline rule beneath the row. Wide empty margins,
> lots of white space. Precise, clinical, calm. No text, no words, no letters,
> no numbers, no photographs, no 3D, no gradients, no shadows, no glow.

**If your tool does render text reliably** (GPT Image and Gemini mostly do),
append this to any of the above — never more than this, and check every
character afterwards:

> Include only these words, spelled exactly, in a clean sans-serif: the heading
> TOO LATE, TOO EXPENSIVE, THEY FAIL TOGETHER above the three top icons, and the
> figures 3.4x and 480x beneath the first two bottom icons. No other text.
