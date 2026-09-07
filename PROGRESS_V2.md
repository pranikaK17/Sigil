# Progress — the presentation rebuild

Companion to `PROGRESS.md`, which tracks the seven-day build. This file tracks
the work that turns the build into an argument.

**Tick discipline is the same:** `[x]` only against a file you have actually
opened, `[~]` for partial with the gap named in words, `[ ]` for not started.
A box ticked optimistically is worse than an empty one — it hides the gap.

Every task carries the chain link it serves, so the argument stays visible while
building. The chain lives in [docs/PITCH.md](docs/PITCH.md).

## The chain

| # | Link | Our answer |
|---|---|---|
| 1 | Screening needs a **cheap** test | 12 markers, not 20,531 |
| 2 | A panel must not **fail together** | Portfolio QUBO — shared failure 0.031 vs 0.144 |
| 3 | Quantum similarity must be **affordable** | One circuit per patient — 480x / 4,000x fewer |
| 4 | A screening tool must **know when to shut up** | Calibration + abstention |
| 5 | None of it counts unless it is **trustworthy** | Sealed protocol, reported nulls, provable demo |

---

## P0 — Correctness

Three live falsehoods and one wrong number. Nothing here is optional: a false
claim on the front page and a backwards number under the pitch are the two
things that can still cost the round.

- [x] **P0.1** `README.md:28` — "one validation run uses IBM Quantum's free
      tier" is false; `hardware.json` says `completed: false`. Fix, then re-grep
      on behaviour (`IBM`, `free tier`, `hardware`) rather than on a remembered
      sentence — that is how this survived the Day 6 sweep.
- [x] **P0.2** `docs/DEFENCE.md:171` — "we passed the test we pre-registered"
      said of arm C. Only arm A was pre-registered.
- [x] **P0.3** `ml/src/robustness.py:186` — the prevalence sweep scores the
      healthy class on arm C, so the PPV table answers the wrong question.
      Add the orientation table to `ml/src/common.py`. *(links 1, 4)*
- [x] **P0.4** `ml/tests/test_tier_orientation.py` — pin the ml and backend
      orientation tables together so the duplicate cannot drift.

## P1 — The spine

- [x] **P1.1** `docs/PITCH.md` — chain, 30-second script, say/don't-say, and the
      claims registry that every other doc references instead of restating.
- [x] **P1.2** `README.md` — lead with the chain, not a seven-item feature list.
- [x] **P1.3** `frontend/app/page.tsx` — five links; scoreboard and verdict move
      below, unchanged. It currently opens on a card where a classical model
      wins, which is honest and the worst possible opening sentence.
- [x] **P1.4** `components/LinkBadge.tsx` — "Link N of 5" on every screen.

## P2 — The demo a non-ML judge understands *(links 1, 4)*

Runs entirely from stored artifacts: no live compute, no network, deterministic.
It cannot fail on stage.

- [x] **P2.1** `ml/src/export_cohort.py` → `artifacts/cohort/ptbxl_screening.json`
- [x] **P2.2** `GET /api/screening/cohort`
- [x] **P2.3** `/screening` view 1 — worklist, capacity slider, PPV/NPV in English
- [x] **P2.4** `/screening` view 3 — **the Reveal.** The judge picks 20, then sees
      what those patients actually had, against the platform, age, and random.
- [x] **P2.5** `/screening` view 2 — patient card with the real ECG trace
- [x] **P2.6** `components/Plain.tsx` — every number with its human sentence

## P3 — Early detection, with data *(link 2)*

- [x] **P3.1** `ml/src/early_detection.py` — MI staging (positive, 0.646,
      age-balanced) **and** the longitudinal lead-time null. Shipping the first
      without the second would be dishonest.
- [x] **P3.2** `GET /api/early` + `/early` screen
- [x] **P3.3** `docs/EARLY_DETECTION.md`

## P4 — Restructure and harden

- [x] **P4.1** Three-mode nav; the eleven screens demoted behind Evidence
- [x] **P4.2** Warm worker — 2–3 s is almost all interpreter start, not compute
- [x] **P4.3** Offline verified, one-command start, pre-warm, cached fallback, reset

## P5 — The doc, and the other 35

- [x] **P5.1** `ml/tests/test_claims_consistency.py`, seeded with today's four
- [x] **P5.2** the `~400x` sweep — 4 files. **Two more were live**: the claim
      also sat in `ml/src/quantum_kernel.py:15` and
      `frontend/app/quantum/page.tsx:79`, in prose, and the sweep grepped the
      docs. Both fixed under P5.1 and now covered by the scan
- [x] **P5.3** `PROGRESS.md:280` stale arm B; `EVALUATION.md:59` unverified citation
- [x] **P5.4** GLOSSARY plain tier, PROBLEM_STATEMENT link map, criteria tags
- [x] **P5.5** `docs/DEFENCE.md` three new prepared answers — §11a early
      detection (both analyses, including the null and the pre-registration
      warning) and §11b "is the demo just a video?" (the stored cohort, the
      6.35e-08 live replay, the re-weighted prevalence, and the
      abstention-is-not-doing-the-work answer)
- [x] **P5.6** CLAUDE.md, CONTRACTS, PIPELINE, FRONTEND, ARCHITECTURE, documentation.md
      — CLAUDE.md doc index, CONTRACTS (both new artifacts), PIPELINE
      (stages 17 and 18) and documentation.md done. FRONTEND.md and
      ARCHITECTURE.md now carry the three-mode map, the warm worker and the
      offline guarantee
- [x] **P5.7** `docs/DEMO_SCRIPT.md`

---

## Numbers seen, as they land

### P0 — correctness (2026-09-06)

**P0.1** `README.md:28` claimed "one validation run uses IBM Quantum's free
tier". `hardware.json` says `completed: false`. The Day 6 sweep missed it
because that sweep grepped the *sentence* used in `LIMITATIONS.md`; this one is
worded differently. Re-grepped on behaviour instead — `free tier`,
`validation run`, `on real hardware`, `one small job` — which also surfaced
`Core-build-plain.md:303` ("Done: job ID written down"), now annotated as the
original plan rather than a record. Remaining hits are conditional
("what *would* be submitted") or the explicit prohibition, both correct.

**P0.2** `docs/DEFENCE.md:171` had the team saying *"we passed the test we
pre-registered"* about arm C. Only arm A was pre-registered. Replaced with
"the test the protocol names", plus an explicit **do not say** note pointing at
`commitment_addendum/`.

**P0.3** The prevalence sweep now orients to the disease class before computing
its operating point. Arm C moved as predicted:

| | before | after |
|---|---|---|
| `observed_test_prevalence` | 0.4160 *(the NORM fraction)* | **0.5840** |
| sensitivity @ 95% specificity | 0.2851 | **0.3687** |
| PPV @ 1% prevalence | 0.0545 | **0.0693** |
| screened per true case @ 1% | 18.4 | **14.4** |

Arms A and B unchanged, as expected — their positive class was already the
disease. The artifact now carries `scored_class: "disease"` so no downstream
surface has to infer the direction.

**P0.4** `common.py` and `backend/app/artifacts.py` hold the orientation table
twice, deliberately (rule 3 forbids the backend importing `ml/src`, and arm A's
sealed manifest cannot gain a field). Four new tests pin them together and
assert every arm's sweep scores disease. Suite: **41 → 46 passing**.


---

### P5.1 — the claims-consistency mechanism (2026-09-06)

`ml/tests/test_claims_consistency.py`, 48 tests. Suite **46 → 94 passing**.

It binds `docs/PITCH.md` to `artifacts/` in **both** directions — the artifact
must still produce the number, and the doc must still state it — then scans the
repo for retired claims.

Twenty registry rows checked; all twenty reproduced:

| Claim | Doc says | Artifact |
|---|---|---|
| diversity gain, arm A / C / B | 3.4x / 1.5x / 1.2x | 3.429 / 1.503 / 1.207 |
| circuit evaluations, arm A | 801 vs 384,480 | 801, x480 training rows |
| circuit evaluations, arm C | 12,722 vs 50,888,000 | 12,722, x4,000 |
| screening yield, arm C @1% | PPV 0.069, 14.4 screened | 0.0693, 14.427 |
| permuted AUROC, A / B / C | 0.523 / 0.426 / 0.489 | 0.5229 / 0.4260 / 0.4894 |
| arm C board | 0.8314 vs 0.8089 | `pca12_rbf_svm` / `quantum_svm_trained` |

The pairwise counts are **derived** from `pqk.npz` — `n_circuit_evaluations`
times the training width in the same file — not asserted, so 384,480 and
50,888,000 cannot drift from the arrays they describe.

Four guards go past arithmetic: the seal prefix in `PITCH.md` must still be
`seal.json`'s hash; `seal.json` must still cover exactly two files (the "never
add anything to `commitment/`" rule, made mechanical); `PROB_TOL` must stay at
or below 1e-6, since the 6.35e-08 replay claim rests on it; and no quantum model
may lead arm C — if that fails it is good news that requires `PITCH.md`,
`verdict.md` and the defence script to change deliberately.

The scan works on **paragraphs, not lines**: `CLAUDE.md`'s "The false hardware
claim is gone" paragraph quotes the dead claim verbatim, and a line-level scan
cannot see the sentence that retires it. `documentation.md`, `PROGRESS_V2.md`
and `Core-build-plain.md` are excluded by name — they exist to record what was
wrong. Negative control: re-inserting "roughly 400x slower" into `PITCH.md` was
caught at `docs/PITCH.md:170`.

**It immediately found two live copies of the `400x` claim** that P5.2 missed,
both in prose rather than docs — `ml/src/quantum_kernel.py:15` and
`frontend/app/quantum/page.tsx:79`. Both now carry the measured pair with its
arm.

**Left for later, deliberately.** The registry's two early-detection rows have
no artifact yet, so they have no test row. They arrive with P3.1.
**Done — six rows added, and the age control got one of its own.** And
`frontend/app/page.tsx:67` and `scoreboard/page.tsx:156` both say
"Pre-registered" on screens that carry a global **arm switcher** — true on arm
A, not on arms B and C. The scan does not catch it (the wording is not "we
pre-registered") and P1.3 rewrites the first of those two anyway; fix both
there. **Done — see P1.3 / P1.4 below.**

---

### P1.3 / P1.4 — the spine reaches the screens (2026-09-06)

`frontend/components/LinkBadge.tsx` holds the chain **once**, as data: five
links, each with the question a judge would ask, our one-line answer, the
measured backing **with its arm named**, and the screen that proves it. The file
says in its own header that it may not carry a number `docs/PITCH.md` does not,
and that a new number needs a row in `test_claims_consistency.py`.

**P1.3** — `app/page.tsx` now opens on "The argument, in five links", with the
two-reasons-screening-fails paragraph above it and link 2 flagged as the
flagship and the only early-detection argument. Everything that was there is
still there, directly below and unchanged: dataset, the model board, the
verdict, the seal. Nothing is hidden — the lede simply stops being "a classical
model won", which is honest and the worst possible opening sentence.

**P1.4** — `<LinkBadge n={…} />` sits under `<PageHead>` on all eleven screens,
12 insertions (the clinic has a second `PageHead` on its not-ready path).
Mapping: `/dataset` 1 · `/markers` 2 · `/quantum` and `/run` 3 · `/clinic`,
`/predict`, `/threshold` 4 · `/envelope`, `/scoreboard`, `/robustness`,
`/limitations` 5. The home page carries none, because it **is** the chain.

**A third pre-registration falsehood, found while doing it.** P0.2 fixed the
sentence in `docs/DEFENCE.md`. The same claim was live on two screens:
`app/page.tsx` titled a card "Pre-registered verdict" and
`app/scoreboard/page.tsx` "Pre-registered primary comparison" — both above a
**global arm switcher**, so both were served over arms B and C, whose protocol
was recorded after their results. Neither matched the P5.1 scan, because the
wording is not "we pre-registered". Both now branch on the arm and name
`commitment_addendum/` when it is not arm A.

Two guards added, so neither can rot: a screen may say "pre-registered" only if
it also branches on `arm === "A"`, and every screen but the home page must
render a `LinkBadge`. Suite **94 → 96 passing**; `npx next build` clean, 15
routes.

---

### P2 — the demo (2026-09-06)

**The Reveal works, on held-out data, and the platform wins:**

```
The platform's 20         12 had something
Picking by age alone      8
Picking at random         4
                          (40 abnormal among the 200 on the list)
```

Driven in a headless browser: a judge ticking 20 rows from the middle of the
worklist found **8**. Zero console errors on all thirteen routes.

**P2.1** `ml/src/export_cohort.py` → `artifacts/cohort/ptbxl_screening.json`,
843 KB, committed. 200 held-out recordings, **patient-disjoint** (2,111 PTB-XL
patients contribute more than one recording, and two rows for the same person
would double-count them in the Reveal). Each row carries age, sex, the
calibrated probability from **the fold that held that patient out**, the sealed
and clinical tiers, the answer-or-decline decision, the cardiologist's
superclasses, and **250 points of lead II in mV** so the UI draws a real ECG
with the network unplugged.

**The one thing in this artifact that is constructed, and how it is handled.**
PTB-XL is a referral population: **58.4%** of its recordings are abnormal.
A worklist at 58% prevalence is not a screening worklist, and "picking at
random" would look far better than random picking ever looks in a clinic. So
the cohort is drawn at **0.20** — which is not a number chosen today: it is the
top of `prevalence_sweep` in `commitment/protocol.yaml`, sealed 2026-09-02, and
the script reads it out of the sealed file rather than restating it. The
re-weighting changes *which* patients are present and **no patient's
probability**. Both prevalences, the source, and a plain-English statement are
written into the file and rendered on screen in amber.

**P2.2** `GET /api/screening/cohort`, with `traces=false` to drop the waveforms
— 382 KB full, **54 KB** slim. It reads one file and does no work, because the
route the demo runs on must not be able to fail on stage.

**P2.3–P2.5** `/screening`, three views over a **single fetch**. The worklist
ranks by the *stored* ordering rather than re-sorting in the browser, so the
screen and the Reveal counts cannot disagree. Its two sentences are expected
counts from the calibrated probabilities — what the system believed that
morning — never ground truth, which stays sealed until view 3. The 31 declined
patients get their own panel: *"the model sits too close to the fence to call
it"*, with an explicit note that the rule measures distance from the decision
boundary and **not** whether the patient is unlike anything seen — those are
different things and only the first is computed. The patient card draws the ECG
as an inline SVG (no library, no CDN), reports `sealed_tier` and
`clinical_tier` separately, and gates the answer behind a button.

**P2.6** `components/Plain.tsx` — AUROC, ECE, PPV, NPV, coverage and prevalence,
each with the sentence a non-specialist can act on, written once.

**Abstention is not doing the work, and the demo says so.** Ranking the
declined patients anyway gives **12** — identical. They sit near p = 0.5 and
were never in the top 20. `test_cohort.py` asserts that gap stays ≤ 1, because
"the platform looks good because it refused the hard ones" is the first thing a
sharp judge will reach for.

**A screen fixed to one arm must not show an arm switcher.** `/screening` is
arm C only, and `PageHead` rendered the global switcher on it — inviting a
judge to switch to arm A and see identical numbers. `PageHead` now takes
`arms={false}` with a `strapline`, and the screen names its own arm.

**Found on the way: `abstention.json` was stale on arm C**, missing
`quantum_svm_trained` — the third instance of this exact failure, after
`calibration.json` on arm C and arm B in `robustness.json`. Every one looked
like a code bug and every one was a timestamp. Re-run: at the sealed 90% target
it achieves **86.0%**, accuracy 0.7671, abstaining 14.0%. A guard now asserts
every model in `metrics_*.json` reached `calibration.json` and
`abstention.json` on every arm.

`ml/tests/test_cohort.py` (11 tests) re-derives every summary in the file from
the patient rows underneath it. Suite **96 → 123 passing**.

---

### P3 — early detection, with data (2026-09-06)

Both analyses reproduced the pre-validated numbers **exactly**, which is the
point: they were checked read-only before a line was written, and the script
had to land on them without being steered.

**A · recent infarction vs chronic — positive.** 2,182 records / 1,967
patients, 259 early against 1,923 late, on `infarction_stadium1` — a staging
column the pipeline has never read.

| Model | Mean AUROC | Pooled 95% CI |
|---|---|---|
| `logistic_regression` | **0.7445** | [0.707, 0.771] |
| `rbf_svm` | **0.6459** | [0.611, 0.689] |
| `quantum_svm_trained` | 0.6443 | [0.606, 0.690] |
| `quantum_svm_fixed` | 0.6443 | [0.608, 0.688] |
| `age_only` | **0.4884** | [0.428, 0.503] |

`rbf_svm`'s per-fold values are 0.686 / 0.572 / 0.609 / 0.708 / 0.654 — the
pre-validated set, in fold order. **The age control comes back at chance with a
CI straddling 0.5, and the groups have the same median age, 69 vs 68.**

**Two findings the pre-validation did not carry.** Plain logistic regression on
the same twelve markers beats both SVMs at 0.7445 — the same shape as the main
comparison, where `pca12_rbf_svm` beats the quantum arm, and it is reported the
same way. And **PTB-XL's age column has a sentinel**: 293 records carry
`age = 300` for ">89". A raw mean puts the staging groups at 75.9 and 74.0,
which looks like a real age gap and is not one. The handoff's "69 vs 68" is the
**median**. The artifact now carries the median, a sentinel-excluded mean, the
sentinel count, and a statement saying which to quote.

**B · lead time — a null, and it ships.** 193 converters vs 436 stable, median
lead 24 days, 54 beyond six months. Model **0.5643** [0.5151, 0.6128] — excludes
chance. Age alone **0.6754** — better. Together, the model's coefficient over
age is **[−0.055, 0.298], which includes zero**. `verdict: "explained_by_age"`
is in the artifact so no surface can quote 0.5643 on its own. Scored from
stored predictions, so nothing was retrained and it is leakage-correct by
construction.

**The quantum arm appears on a real early-detection task, fairly.** The cached
projections cover only each fold's capped 4,000-row training subsample, so
reusing them would have trained the quantum arm on 836 staging rows against the
panel arm's 1,355 — a data-volume artefact, not a kernel result. Instead the
staging rows are projected fresh through `trainable_kernel.project` at each
fold's **stored** `c`, `gamma` and `theta`; nothing is refitted for the new
task, which is conservative rather than tuned. 2,182 records x 5 folds x
2 thetas at ~2.1 ms each, about two minutes.

**P3.2** `GET /api/early` and `/early`, which renders both results on one
screen at equal weight, with the provenance and the reporting rule above them.
**P3.3** `docs/EARLY_DETECTION.md`.

`ml/tests/test_early_detection.py` (12 tests) pins the cohorts, the exclusion
arithmetic (16,187 + 3,430 + 2,182 = 21,799), the verdict, and — most
importantly — asserts **the age control keeps failing**: if `age_only` ever
rises above 0.55 the staging result is age in a costume and every sentence
about it has to change. Suite **123 → 147 passing**. Both seals re-verified.

---

### P4 — restructure and harden (2026-09-06)

**P4.1 · three modes.** The sidebar listed the screens in the order we built
them — "1 · Data" through "12 · Limitations" — which is the order the *pipeline*
runs in, not the order a judge thinks in. It is now three modes named for the
three questions a judge arrives with: **Screening** (do the job) ·
`/screening`, `/clinic`, `/predict`, `/threshold`; **Build** (make a panel) ·
`/dataset`, `/markers`, `/quantum`, `/run`; **Evidence** (prove it) · `/early`,
`/envelope`, `/scoreboard`, `/robustness`, `/limitations`. The home page sits
above all three.

`/predict` is not in the plan's table — the plan listed twelve of the thirteen
screens. It is link 4, so it went under Screening. `/envelope` moved out of
Pipeline into Evidence, where the seal actually belongs.

Each row also carries a small `L`*n* chip, so the chain is visible in the
sidebar and not only on the screen. A new guard,
`test_every_screen_is_reachable_from_the_nav`, fails if a route has no entry or
the nav points at a route that does not exist — `/screening` and `/early`
existed for a day before the sidebar mentioned them.

**P4.2 · the warm worker. ~1,785 ms cold → ~195 ms warm, 9.2x.**

The plan predicted ~50 ms and 2–3 s. Both were out, and the real breakdown is
worth recording because it changed what was worth optimising:

| | ms |
|---|---|
| cold call, end to end | ~1,785 |
| ├ interpreter start + qiskit import + unpickling five folds | ~1,500 |
| ├ `pd.read_csv(ptbxl_database.csv)`, 21,799 rows, **per request** | 120 |
| ├ occlusion over 12 markers | 140 |
| └ the statevector simulation itself | ~10 |

So the warm worker removes the ~1.5 s, and memoising the PTB-XL index removed
another 120 ms — that one was invisible in a one-shot script and a third of the
warm request. What is left, ~195 ms, is genuine work: a WFDB read and twelve
re-projections for the explanation. **~50 ms was never available** without
dropping the occlusion deltas, and those are the explanation.

`ml/src/infer_ptbxl.py --worker` reads job **directory paths** from stdin and
still writes `response.json`. stdout carries only `EGREEN_WORKER_READY` and
`OK <dir>`, and everything that prints is pointed at stderr — a payload on a
stream shared with a qiskit deprecation warning is a wrong number rather than
an error. `_serve()` is reused verbatim, so warm and cold cannot compute
different answers, and `test_warm_worker.py` asserts they do not: **identical
field for field**, including after interleaved calls, which is the test for
state mutated in place across requests.

Rule 3 is untouched: still a subprocess, still no second simulator in
`backend/`.

**P4.3 · hardening.**

- **Pre-warm** — a FastAPI startup hook starts the worker in a thread. Inline
  would make `uvicorn` look hung for two minutes on the demo machine.
- **Cached fallback, labelled** — if the worker is missing, wedged or killed,
  the call falls back to a fresh interpreter and the response carries
  `path: "cold"` with a sentence. The clinic renders it in amber rather than
  hiding it. Degrade to slow, never to broken.
- **Reset** — `POST /api/live/reset` and a *Restart worker* button.
- **Offline** — the frontend already referenced **zero** external URLs. Now
  pinned: `test_the_frontend_loads_nothing_from_the_network` scans every `.ts`,
  `.tsx`, `.css` and `.js` under `frontend/`, comments excluded.
- **One command** — `bash scripts/demo.sh`.

**`scripts/demo.sh` reported success while its own processes were dead, and it
was caught doing it.** The first run printed *"API ready after 0s · web ready
after 0s"* and the full banner. Both were false: servers from an earlier
session held 8000 and 3000, so uvicorn failed to bind and exited, and the
readiness poll happily succeeded against the **old** server — which did not
have the routes being demoed. Ctrl-C would then have stopped nothing. The
script now refuses to start if either port is in use and prints the `lsof` row.
This is the same failure family as the stale artifacts: the check passed
against something that was not the thing under test.

**Verified in a browser.** All fourteen routes driven headless: zero console
errors, three modes present on every page, a `LinkBadge` on all thirteen
non-home screens. The clinic's restart → predict → warm cycle traced at the
network level: `POST /live/reset` → badge "cold" → `POST /live/predict`
(`path: "warm"`) → `GET /live/status` (`warm: true`) → badge "warm".

Suite **147 → 156 passing** (7 warm-worker, 2 frontend guards).

---

### P5.4 / P5.6 / P5.7 — the docs (2026-09-06)

**P5.4 · the plain tier, and it is enforced.** `docs/GLOSSARY.md` gains a
second table — thirteen terms, each with the sentence to say out loud and the
paraphrase to avoid. Six of them are the metrics `frontend/components/Plain.tsx`
renders, and that file's header already claimed the glossary was its source.
`ml/tests/test_glossary_plain_tier.py` (8 tests) now makes that true: it
normalises both files and fails if a phrase drifts. Negative control — changing
"a wasted follow-up" to "a needless recall" in `Plain.tsx` was caught on the
`ppv` case. It also fails if `Plain.tsx` gains a metric with no rehearsed
sentence.

The presenter contradicting the screen behind them, live, is a failure mode no
amount of diligence prevents.

**P5.4 · the link map.** `docs/PROBLEM_STATEMENT.md` maps the five links onto
the six objectives and the five deliverables, then reads it back the other way
so no objective is left without a home — including objective 3, whose honest
status is "measured, and it did not win". `docs/criteria.md`'s 22 rows gain an
`L` column, plus two rows for work that had none: refusal-to-answer, and
detecting-earlier at `[~]` **because neither early-detection analysis is
sealed**.

**P5.6 · the two remaining docs.** `docs/FRONTEND.md` carried the eleven-screen
map and did not mention `/screening` or `/early`; it now has the fourteen-route
three-mode table with link numbers, the new routes, the warm worker, and the
offline guarantee with the test that enforces it. `docs/ARCHITECTURE.md` gains
the warm-worker protocol diagram, the demo path (`export_cohort.py` → one file
→ one route, and why the backend still reads only `artifacts/`), and the
`demo.sh` note including the stale-server failure.

**P5.7 · `docs/DEMO_SCRIPT.md`.** Six speakers, 8 minutes, per-screen wording,
and the bad news volunteered in the first two minutes rather than extracted in
questions. Every number references PITCH.md's registry; the "Never say" table
is copied from it and gains the AUROC-as-accuracy line from the plain tier.

**The claims scan flagged an honest sentence, and the rule was wrong, not the
sentence.** `DEMO_SCRIPT.md`'s closing line is *"we have **not** run on real
quantum hardware"* — exactly what we want said — and the
`hardware_run_happened` pattern matched it. Fixed with a negation lookbehind
rather than an `unless` exemption, because flagging the correct sentence is how
a rule gets weakened by whoever hits it next. Negative control: the positive
claim is still caught.

Suite **156 → 164 passing**.

---

### All-arms verification pass (2026-09-06)

Ran the checks against the artifacts rather than against the docs. **Everything
in the registry reproduced**, and one gap was found that no test covered.

| Check | A (gene) | B (voice) | C (ECG) |
|---|---|---|---|
| Models scored | 9 | 8 | 9 |
| Every model reaches `calibration.json` | ✅ | ✅ | ✅ |
| Every model reaches `abstention.json` | ✅ | ✅ | ✅ |
| Permuted AUROC collapses | 0.5229 | 0.4260 | 0.4894 |
| Diversity gain, derived | 3.43x | 1.21x | 1.50x |
| Circuit evaluations, derived from `pqk.npz` | 801 vs 384,480 | — | 12,722 vs 50,888,000 |
| Subject-disjoint splits | unverifiable, pinned as a limitation | ✅ | ✅ |

No stale artifacts. 13/13 leakage tests pass. Arm A is unchanged and still
saturated — every fold 1.0 individually, `random_forest` the only model not
exactly 1.000 at 0.999953, `dummy` at 0.4867 straddling chance.

**The gap: the sealed rule fires on arm B too, and nothing said so.**

```
arm C   quantum_svm_trained - rbf_svm = +0.0030  [0.0022, 0.0037]
arm B   quantum_svm_trained - rbf_svm = +0.0077  [0.0041, 0.0115]
```

`docs/verdict.md` handled arm B correctly — 4 of 8, `random_forest` ahead by
+0.0345. But **PITCH.md's registry, the demo script and the guard test all
covered only arm C**, and the scoreboard has a global arm switcher. A judge
clicking to arm B would have seen a second sealed pass that nobody had a
prepared sentence for. Same shape as the "Pre-registered verdict" bug caught in
P1.3: a claim scoped to one arm, served over three.

**A stronger fact was going unused.** On *both* arms where the rule fires, the
best classical model beats the quantum arm by a margin whose interval
**excludes zero** — B `[-0.0561, -0.0127]`, C `[-0.0262, -0.0184]`. That is not
"quantum did not quite win", it is "classical won and we can prove it", and it
is a better sentence than the one we had.

Fixed: four registry rows, a second prepared answer in PITCH.md and
DEMO_SCRIPT.md, an arm-switcher warning on the scoreboard beat, and three
guards —

- `test_quantum_is_not_the_best_model_on_any_arm` parameterised over all three
  arms (was arm C only)
- `test_where_the_sealed_rule_fires_the_ranking_is_reported_with_it` — if an
  arm's sealed verdict is `quantum_advantage`, a classical model must still
  lead it, with an interval excluding zero
- `test_pitch_carries_the_sealed_result_for_every_arm_it_fires_on` — a sealed
  pass with no registry row fails the build

All three negative-controlled: flipping arm B's numbers fires the first two,
deleting the registry row fires the third. Suite **164 → 169 passing**.

---

## Arm D — TCGA breast cancer subtype (2026-09-07, BUILT AND PARKED)

**Why.** Arm A returns 1.000 for every model. Not a bug — the audit proves the
data is genuine, unduplicated and not single-gene separable — but a task
everything solves perfectly cannot rank methods. The audit now measures **all
fifteen tasks uci_401 can pose; the hardest is 0.9982**, because its five
classes are five different organs. The ceiling is the dataset.

**No manufactured difficulty.** Measured and rejected: n=20 training rows still
scores 0.999, and noise at 2–4x the feature SD drags every model down
*together*. Recorded in `docs/arm_a_audit.md` so nobody retries it.

**Arm A is untouched and still sealed.** `commitment/protocol.yaml` names
`uci_401` / `BRCA_vs_rest`. Arm D is additive and will be recorded post-hoc in
`commitment_addendum/`, exactly as arms B and C are.

### Built and run

613 samples / 613 patients / 20,530 genes, PAM50 Luminal B vs Luminal A.

| Stage | Result |
|---|---|
| folds | 5, patient-grouped, **0 leakage**; A/B/C manifests reproduced unchanged |
| clean | 19,874–19,974 genes kept, 0 imputed, 0 blanks |
| screen | 300/fold, overlap 254–271 |
| QUBO | shared failure 0.243–0.280 vs 0.568–0.659 naive — **~2.4x**, second only to arm A |
| kernel | 613 evals/fold in 1.3s, no concentration, 24/36 active dims |
| trainable | alignment **+0.0063**, ~60x arm C's ~1e-4 |
| baselines | rf 0.9662 · pca12 0.9624 · linear 0.9619 · logreg 0.9612 · rbf 0.9606 · dummy 0.4582 |
| quantum | fixed **0.8248** → trained **0.9626** (+0.138 — the first arm where training does real work) |
| sealed rule | **+0.0020 [−0.0003, 0.0045] → no significant difference.** Quantum ranks **2 of 8** |
| leakage | real 0.8216 → permuted 0.4958, PASS |

Two refactors, both verified: `clean.py` and `screen.py` now expose shared
cores. Arm A's `clean_summary.json` **and** `screen_summary.json` came back
**byte-identical**.

### THE OPEN QUESTION — read `docs/brca_label_audit.md` before continuing

`ml/src/audit_brca_labels.py` measures every candidate TCGA BRCA label against
the arm A audit's own criteria. **Only one of five clears all four:**

| Label | ground truth from | panel | spread | 1 gene | verdict |
|---|---|---|---|---|---|
| PAM50 LumA/LumB | expression classifier | 0.898–0.927 | 0.029 | 0.9075 | **label computed from the features** |
| histology ductal/lobular | pathologist | 0.937–0.952 | 0.016 | 0.9064 | **USABLE** |
| HER2 | IHC/FISH | 0.918–0.947 | 0.028 | 0.9383 | one gene matches the panel |
| ER | IHC | 0.943–0.957 | 0.014 | 0.9611 | one gene BEATS the panel |
| stage I/II vs III/IV | pathology | 0.520–0.558 | 0.038 | 0.6032 | near chance at 12 markers |

**Arm D is currently built on PAM50, which is the circular one.** PAM50 calls
are produced by an expression classifier, so predicting them from expression is
partly circular — not train/test leakage, but the "ground truth" is an
algorithm reading the same numbers the model reads. It has a real defence
(*panel compression*: can 12 genes reproduce a 50-gene clinical call?) and it
gives the more interesting result. **Ductal vs lobular is the only fully
defensible label** and costs a ~25 min re-run. **This choice is not made yet.**

### DECIDED 2026-09-07 — arm D is parked as future work

**The label question was not answered; the arm was descoped instead.** Neither
path was taken — not PAM50-as-panel-compression, not the ~25 min re-run onto
ductal-vs-lobular. With seven days to the internal round, the remaining effort
goes to the three arms that are finished. The code, the artifacts and
`docs/brca_label_audit.md` all stay; the open choice is recorded there for
whoever picks it up.

**Parking was done properly, because a built-but-unendorsed arm is reachable.**
Arm D was registered in `backend/app/artifacts.py`'s `ARMS`, and every screen
carries a global arm switcher — so a judge could have clicked to arm D and seen
numbers with no addendum entry, no data card and **no PITCH.md registry row**,
meaning no claims test was checking them. Same shape as the arm B sealed-rule
gap (Day 6b) and the tier inversion before it.

- Arm D removed from `ARMS`, kept as a commented `ARM_D_PARKED` block with its
  four re-enable conditions written beside it. `/api/arms` serves A, B, C; the
  frontend takes its list from that route, so the switcher de-lists it with no
  frontend change.
- `significance.py` gained `ARM_CAVEATS`; arm D's caveat now prints **directly
  under its heading in `docs/verdict.md`**, above its numbers. The
  pre-registration paragraph said "arms B and C" were post-hoc; arm D is in
  **neither** file and now says so.
- `vqc.py:149`, `shap_panel.py:76`, `scaling.py:68` left raising
  `unknown arm 'D'` — they raise only when asked for arm D, and nothing asks.
  Arm B has no VQC either, and that is stated rather than hidden.

Suite **174 → 170.** The four that went are `test_tier_orientation.py`'s arm D
`@parametrize` cases; de-listing the arm de-parameterises them. Verified by
diffing collected test ids, not by trusting the count. Arm D's orientation is
still pinned in `ml/src/common.py` — the agreement test compares class-name
sets, not arm keys. Both seals verify. `npx tsc --noEmit` clean. Nothing
committed.

## State at handoff — 2026-09-06 (evening)

**Every task in this file is done.** P0.1–P0.4, P1.1–P1.4, P2.1–P2.6,
P3.1–P3.3, P4.1–P4.3, P5.1–P5.7. Suite **169 passing** (was 46 at the start of
this rebuild), both seals verify (`8735533a…`, `4341cf0a…`), `npx tsc --noEmit`
and `npx next build` clean, all fourteen routes driven in a headless browser
with zero console errors.

**Nothing is committed yet.**

**Known gaps, none of them in this plan's scope:**

- **No hardware run.** `hardware.json` is `attempted: true, completed: false`.
  Stated everywhere, and the claim is explicitly forbidden.
- **No energy accounting.** `energy_kwh` is `null` on every model on every arm.
  The efficiency claim is circuit evaluations and runtime.
- **The seal is unpublished.** `seal.json`'s `url` is empty. The hash proves the
  protocol has not changed; the repository is private, so it does not prove to
  an outsider that it predates the results.
- **Neither early-detection analysis is sealed.** Said in the artifact, on the
  screen, in `criteria.md` and in the demo script.
- **Minimum detectable difference is still not computed** on arm C.

**One thing observed once and not reproduced.** A single `/api/live/status`
reply reported `worker.up_seconds` as 11248.4 on a freshly booted API. Three
subsequent clean boots gave 1.0 / 3.1 / 5.1, incrementing correctly, and it has
not recurred. It is cosmetic — the field is a display counter, not used in any
decision — but it is written down rather than explained away, because this repo
has already been wrong three times about something that "looked like a bug".

---

## The teammate notebook — 2026-09-07

The outstanding deliverable, and it already existed: 62 cells, committed **with
its outputs stored**. Read against the current repo it had **four committed
defects**, three of them the same bug.

**It was a claims surface nobody scanned.** `test_claims_consistency.py` covered
`.md`, `.py`, `.ts`, `.tsx` — not `.ipynb`. The one document five teammates
rehearse from was outside the mechanism. Adding it (with a `_readable()` that
flattens cell sources, since raw notebook JSON is one line and collapses the
paragraph-level exemptions) surfaced **eight live retired claims**: `~400x` in
six places, "arm B has no model scored", and "we pre-registered" said of arm C.

| # | Defect | Cause |
|---|---|---|
| 1 | Section 9, the sealed verdict, printed **`NOT COMPUTABLE: unknown`** for every arm | read `pc["delta"]`; the key is `delta_auroc`. A key mismatch rendered as a missing artifact — in the cell the credibility argument rests on |
| 2 | The fold table printed **0/0/0** for all three arms | read `train`/`calibration`/`test`; the keys are `train_ids`/`calib_ids`/`test_ids` |
| 3 | The sealed rule was reported on **arms A and C only** | it fires on arm B too. Third occurrence of the Day 6b shape |
| 4 | **"Arm B has no model scored"** | scored since 2026-09-06. The `arm_b_unscored` rule matched neither phrasing — and once widened, caught `PROGRESS.md:363` as well |

Defects 1 and 2 are the same failure: `.get(key, default)` turning a **key
error into a plausible-looking value**. That is the silent substitution this
project forbids by name.

**Added:** the five links (the notebook predates the presentation rebuild and
never mentioned the chain), the 30-second script and say/never-say table with
an explicit *AUROC is a ranking, not an accuracy* note; the arm A audit as a
live cell; early detection with **both** halves including the lead-time null;
and arm D's parked status.

**Guarded:** `ml/tests/test_notebook_outputs.py`, 8 tests over the **stored
outputs** — because the defect was committing broken output, and executing the
notebook would test the code and pass right over the artifact. Negative
control: **6 of 8 fail** against the previously-committed notebook.

Suite **170 → 178.** Both seals verify, `tsc` and `next build` clean, notebook
executes end to end. Nothing committed.

---

## C — The clinical workup application (2026-09-07)

The research dashboard proves a method across fourteen screens. It does not
answer *"what would this look like in a clinic?"*. So: a **separate app**
(`clinical/`, port 3001) against the same backend, four more condition heads on
the kernel already paid for, and a measured escalation ladder in place of the
test-ordering feature this data cannot support.

Full write-up in [documentation.md](documentation.md), Day 7c.

### Build

- [x] **C.1** CORS for `:3001`; `clinical/` Next app scaffold, clinical theme,
      `api.ts`/`useApi.ts` copied rather than shared. *(link 5)*
- [x] **C.2** `POST /api/live/predict/upload` — wires the `predict_by_path`
      that had existed unrouted at `backend/app/live.py:315`. *(link 1)*
- [x] **C.3** `ml/src/condition_heads_ptbxl.py` — four heads on the cached
      Gram, **zero new circuit evaluations**, both exact guards. *(link 3)*
- [x] **C.4** `ml/src/export_inference.py` extended: heads and per-condition
      calibrators in the bundle, re-exported once and verified. *(link 5)*
- [x] **C.5** `conditions` block in `ml/src/infer_ptbxl.py` — one kernel row,
      five answers, backward compatible. *(link 3)*
- [x] **C.6** `ml/src/escalation_ladder.py` — retrospective replay from stored
      predictions, with the null it volunteers. *(link 4)*
- [x] **C.7** `/api/clinical/{conditions,escalation,workup,workup/upload,stream,batch}`
      — subprocess only, `ready:false` never 404. *(link 5)*
- [x] **C.8** The workspace: one page, one column, five progressive sections,
      no sidebar and no routing between steps. *(links 1–5)*
- [x] **C.9** `/report/[id]` — printable, re-runs the deterministic workup, and
      a **Basis and limitations** block that does not collapse. *(link 5)*
- [x] **C.10** `ml/tests/test_clinical_app.py`, 11 guards, and the claims scan
      asserted to reach `clinical/`. *(link 5)*
- [ ] **C.11** Part 7 — the dataset registry (`ml/src/datasets.py` +
      `test_registry_reproduces_arms.py`). Deliberately **not started**: it is
      a separate workstream with a high blast radius, and it touches every
      arm's constants. Do it on its own, against green tests.
- [~] **C.12** Browser click-through of all five steps. The app builds clean,
      both routes serve 200 with the disclaimer and the intake chips in the
      server-rendered HTML, and every route behind them was exercised against a
      running API — but **nobody has clicked through it in a browser yet**.
      That is the gap; do it before the demo.

### The five heads

Zero new circuit evaluations — a Gram matrix is a function of the features and
the circuit, not of the labels.

| Head | AUROC | 95% CI | Best classical | `dummy` |
|---|---|---|---|---|
| NORM *(sealed)* | 0.8089 | [0.8033, 0.8146] | `pca12_rbf_svm` 0.8314 | 0.5016 |
| CD | 0.7980 | [0.7900, 0.8053] | `pca12_rbf_svm` 0.8066 | 0.4975 |
| MI | 0.7449 | [0.7364, 0.7526] | `pca12_rbf_svm` 0.7735 | 0.5039 |
| HYP | 0.7314 | [0.7190, 0.7442] | `pca12_rbf_svm` 0.8058 | 0.5022 |
| STTC | 0.6798 | [0.6711, 0.6886] | `pca12_rbf_svm` 0.7251 | 0.5035 |

**STTC is the weakest head**, and it ships with that label on the gauge. The
plan predicted HYP; the measurement disagreed, and the payload names whichever
is actually lowest rather than the one we expected. **A classical model leads
on all five** — the same finding the scoreboard already carries, restated per
condition rather than quietly dropped, and pinned by a test.

### The ladder, and its null

| Rung | Model | Resolved | Accuracy |
|---|---|---|---|
| 1 · screen | `rbf_svm`, 12 QUBO markers | 82.5% | 0.7753 |
| 2 · full model | `quantum_svm_trained` | 4.7% | 0.5665 |
| 3 · clinician | human over-read | 12.8% | — |

On the 17,978 recordings the screen resolved, the full quantum model scores
**0.7751** against the screen's **0.7753**. **The ladder buys latency, not
accuracy** — stated first, not extracted under questioning.

### Three things the plan had wrong, caught by measuring

1. **`labels.csv` carries two NORM columns.** Guard A stopped the very first
   run with **1,303 mismatches**: `label_norm_vs_rest` (the sealed, exclusive
   label) and the multi-hot `NORM` disagree on **445 of 21,799** records. Had
   the guard been written after the heads instead of before them, four heads
   would have sat beside a NORM head measuring a subtly different task, and
   every number would have looked entirely plausible.
2. **The out-of-distribution rule fired on 58% of the cohort.** "Escalate if
   any marker was clipped" is meaningless when the clip bounds *are* the 1st
   and 99th training percentiles over 121 features. Replaced by a cut on the
   count, fitted on **training rows only** at p99 → **1.0%** flagged. The plan
   also assumed this flag could not be replayed retrospectively; it can, so the
   replay now brackets the live system instead of being a lower bound. Only the
   **fold spread** is genuinely live-only.
3. **The upload route asserted `known_to_ptbxl: false` without checking it.**
   PTB-XL records are named `<ecg_id>_lr`, so the first demo of the feature
   would very likely have uploaded a dataset record and scored it with the four
   folds that **trained** on it.

### Verification

| Check | Result |
|---|---|
| `pytest ml/tests -q` | **190 passed** (178 + 11 clinical guards + 1 scan-coverage) |
| `seal.py --verify` | intact, `8735533a…` |
| `seal.py --addendum --verify` | intact, `4341cf0a…` |
| `condition_heads_ptbxl.py` | 0 alignment mismatches, reproduction `0.0` |
| `export_inference.py` | `clean 0.0`, every model `0.0`, `heads 0`, five folds |
| `cd clinical && npx tsc --noEmit && npx next build` | clean, 3 routes |
| new guards, negative-controlled | inversion and `early` both fail on an injected violation |
