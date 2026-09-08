# Demo script — six people, one story

**Who says what, in order, with timings.** This is the running order for the
internal round. Read it with [PITCH.md](PITCH.md) open: every number below is
in that registry and nowhere else, and the plain-language wordings are in
[GLOSSARY.md](GLOSSARY.md)'s plain tier — which is also what the screens say,
enforced by `ml/tests/test_glossary_plain_tier.py`.

**The single most important rule.** We volunteer the bad news before we are
asked. The quantum model did not win, the lead-time analysis returned a null,
and the hardware run validated the circuit rather than the results. A judge who discovers one of those themselves
will discount everything else we said. A judge who hears it from us in minute
two will believe the rest.

---

## Before anyone speaks

| | |
|---|---|
| **Start the platform** | `bash scripts/demo.sh` — waits for both services, pre-warms the inference worker, prints the URL. Refuses to start if a port is busy rather than showing you a stale server |
| **Check** | The sidebar shows three modes. `/screening` loads. The clinic's worker badge says **warm** |
| **Then unplug the WiFi** | Everything below runs offline. Do it in front of them if the room allows — it is the cheapest credibility we have |
| **Open on** | `/` — the five links. Not the scoreboard |

If `demo.sh` fails, run the two commands by hand and say nothing about it:

```bash
venv/bin/python -m uvicorn app.main:app --port 8000 --app-dir backend
cd frontend && npm run dev
```

---

## The running order — 8 minutes, then questions

| # | Who | Minutes | Screen | What they do |
|---|---|---|---|---|
| 1 | **Opener** | 0:00–1:00 | `/` | The problem and the chain |
| 2 | **Demo driver** | 1:00–4:00 | `/screening` | Worklist → patient → **the Reveal** |
| 3 | **Panel** | 4:00–5:15 | `/markers` | The QUBO — the flagship |
| 4 | **Quantum** | 5:15–6:15 | `/quantum`, `/clinic` | One circuit per patient; score a live ECG |
| 5 | **Evidence** | 6:15–7:30 | `/scoreboard`, `/envelope`, `/early` | What we measured, including what failed |
| 6 | **Close** | 7:30–8:00 | `/limitations` | What this is not, and what we would do next |

---

### 1 · Opener — 60 seconds, screen `/`

> "Early detection means screening — looking at people who seem fine, most of
> whom are fine. Screening fails for two reasons, and neither is that the model
> isn't accurate enough.
>
> The test costs too much to give everybody. And the markers you pick tend to
> fail on the **same** patients — so you systematically miss the same kind of
> person, and you never find out, because those people don't come back until
> they're late.
>
> Our platform is five things, and they're five links in one chain. Everything
> you'll see is one of these five."

Point at links 1 through 5 on screen. **Do not read them out** — they are on the
wall. Land on link 2 and say *"this one is the flagship, and it's the only one
that is specifically an early-detection argument."*

**Do not** open on the scoreboard. A classical model wins there, and it is the
worst possible first sentence.

---

### 2 · Demo driver — 3 minutes, screen `/screening`

This is the demo. It reads one stored file: no compute, no network, and it
cannot fail on stage.

**View 1, the worklist (45 s).** 200 held-out patients ranked by risk.

> "Say your clinic can review twenty people today."

Move the capacity slider to 20. Read the two sentences underneath — they are
PPV and NPV in English, and they are what the system believed that morning, not
the answers.

Then, unprompted:

> "One thing you should know before you trust this list. PTB-XL is a hospital
> referral population — 58% of these recordings are abnormal. That's not a
> screening population, so we redrew the list at 20% prevalence, which is the
> number sealed in our protocol back on the 2nd. It changes **which** patients
> are on the list. It changes **nobody's** probability."

It is on screen, in amber, so say it before they read it.

Show the 31 declined patients:

> "The system refuses to score these. It's saying it sits too close to the
> fence to call it — which is about the decision boundary, not about the
> patient being unusual. Those are different things and we only measure the
> first."

**View 2, the patient card (45 s).** Open one. Real ECG trace, drawn from
numbers in the file. Show the sealed tier and the clinical tier side by side and
say why they differ: *"our positive class on this arm is NORM — the healthy
class — so a 'high' sealed tier is high confidence the patient is **fine**. We
had that backwards on screen a week ago; it's now declared in one place and
tested."*

**View 3, the Reveal (90 s).** ← this is the whole demo.

> "You've got twenty slots. Pick your twenty."

Hand it over. Let a judge tick rows. Then reveal:

```
Your 20                   however many they got
The platform's 20         12 had something
Picking by age alone       8
Picking at random          4
                          (40 abnormal among the 200)
```

Do not explain it. The numbers are the argument. If they ask whether the
refusals are flattering the result: *"we checked — ranking the declined
patients anyway gives 12 as well. They sit near 50/50 and were never in the top
twenty. There's a test that fails if that gap ever grows."*

---

### 3 · Panel — 75 seconds, screen `/markers`

The flagship. This is the part that is specifically about early detection.

> "In late-stage disease the signal is loud and every marker fires, so which
> twelve you pick barely matters. In early disease the signal is weak and it
> looks different in different people — so you're relying on whichever marker
> happens to catch **this** patient's presentation.
>
> So we don't pick the twelve best markers. We pick twelve that don't fail on
> the same patient — portfolio selection, applied to diagnostics. You
> diversify a portfolio because correlated failure is what ruins you, and
> correlated failure is exactly what makes a screening panel miss whole
> subgroups.
>
> That's a combinatorial problem: 300 choose 12 is about 10²⁰, and the
> objective is over *pairs*, so greedy selection can't solve it. It's a QUBO,
> which is the problem class annealing hardware exists for.
>
> Measured: **3.4x fewer patients where the whole panel fails at once — on the
> gene-expression arm.**"

**Say the arm.** The gain is 1.5x on the ECG arm and 1.2x on the voice arm,
because the effect shrinks as the candidate pool shrinks — 12 from 20,531
against 12 from 120. Never say "4x" on its own; if you do, the first question
will be which arm, and you will have made them find it.

If asked how much of that the annealer did: *"annealing alone loses to greedy.
A one-swap refinement does most of the optimisation. All three objectives are
reported side by side on that screen — we didn't hide the comparison."*

---

### 4 · Quantum — 60 seconds, `/quantum` (hardware card) then `/clinic`

> "Comparing patients with a quantum kernel normally means one circuit per
> **pair** of patients. We run one per **patient** and compare the results.
> 801 circuit evaluations instead of 384,480 on the gene arm — 480x. On the
> ECG arm it's 12,722 against nearly 51 million, four thousand times fewer."

Then switch to `/clinic` and score a recording live.

> "That's a raw ECG file on disk — header and waveform. It's being featurised,
> reduced to the twelve markers, and run through one statevector simulation
> right now."

~200 ms warm. Then the honesty line:

> "And this is the same model that produced every number you've seen. There's a
> test that replays held-out recordings from their raw bytes and requires the
> answer to match the stored pipeline — it agrees to six times ten to the minus
> eight."

If it comes back slow and says **cold**: *"the warm process wasn't up, so it
started a fresh interpreter — same script, same models, same number."* That is
the whole answer. Do not apologise for it; the screen already said it.

---

### 5 · Evidence — 75 seconds

**`/scoreboard` first, and lead with the loss.**

> "We did not beat classical. On the arm carrying our comparison the quantum
> model ranks **third of nine**. PCA-12 with an RBF SVM gets 0.8314 against our
> 0.8089 — it beats us by seven and a half times the margin our own sealed test
> was looking for.
>
> Our sealed test does fire: quantum minus RBF-SVM is +0.0030, and the interval
> excludes zero. But that test names one comparator, and reporting it without
> the ranking wouldn't survive this conversation. So we report both."

If a judge switches the arm selector while you are on this screen: **arm B
behaves the same way and you should say so unprompted** — the sealed rule fires
there too at +0.0077, the quantum arm ranks 4 of 8, and `random_forest` beats
it by 0.0345 with an interval that excludes zero. Arm A is the saturation
control: every model ties at 1.000 because tissue-of-origin across four organs
is a solved task, and the sealed interval there has **zero width**, so no
advantage is provable in either direction.

**`/envelope`.**

> "We wrote down what would count as success, hashed it, and committed the hash
> on the 2nd — before running anything. That's arm A, and arm A returned a
> null. Arms B and C were run under the same rule but **recorded afterwards**,
> in a separate file, hashed separately and dated honestly. The hash proves the
> record hasn't changed. It does not prove it predates the results, because it
> doesn't."

Never say "we pre-registered our results". Only arm A was pre-registered.

**`/early`, if there is time — and if a judge has said "early detection", make
time.**

> "Two experiments. Among patients with a recorded infarction we separate
> recent from chronic at 0.646, and it isn't age — the age-only control comes
> back at 0.4884, which is chance, and the two groups have the same median age,
> 69 and 68.
>
> The second one is a null and we're showing it anyway. We asked whether we
> spot disease before a clinician does: 193 patients, median 24 days of lead
> time. The model scored 0.5643. **Age alone scored 0.6754** — better than the
> model. Put them together and the model's contribution over age includes zero.
> So the answer is no, and the artifact says `explained_by_age` so nobody can
> quote the 0.5643 on its own.
>
> Neither of those is sealed. We're telling you that rather than waiting to be
> asked."

---

### 6 · Close — 30 seconds, screen `/limitations`

> "What this is not. Our results did not come off a quantum computer — every
> number here is simulated. We did put the circuit on a real IBM machine,
> ibm_fez, and it matched the simulator to within the machine's own noise;
> that's the job ID on screen. But it was eight recordings with no labels and
> it produced no score, so it validates the circuit, not the results.
> We report no energy figures, because we never ran the accounting; the
> efficiency claim is circuit evaluations and runtime.
>
> What we have is a panel cheap enough to screen with, chosen so it doesn't
> miss the same people twice, a system that refuses to answer when it should,
> and every null we found, reported."

---

## The three questions that come back

Short forms. The full prepared answers are in [DEFENCE.md](DEFENCE.md).

**"Did you beat classical?"** — No, and we can put an interval on it. Third of
nine on the arm that carries the comparison, fourth of eight on the voice arm,
and on **both** the gap to the best classical model has a 95% interval that
excludes zero. So it is not "quantum nearly won" — classical won, and we can
prove it. What the quantum part buys is the panel, not the accuracy.

**"But your sealed test passed."** — It did, on two arms, and that is exactly
why we never quote it without the ranking. The sealed rule names **one**
comparator, `rbf_svm`: arm C +0.0030, arm B +0.0077, both excluding zero.
Beating one named model is what the protocol asked for. It is not the same as
being the best model, and on both arms we are not — `pca12_rbf_svm` leads arm C
by 7.5x that margin and `random_forest` leads arm B by 4.5x. Arm A, the only
genuinely pre-registered arm, returned a flat null.

**"Were your results pre-registered?"** — Arm A was, and it returned a null.
Arms B and C are a post-hoc record, hashed separately and dated honestly.

**"Is the demo just a video?"** — No. It reads one stored file, and every
probability in it came from the fold that held that patient out. The clinic
screen scores a raw waveform live and replays the measured pipeline to 6.35e-08.

---

## Never say

Straight from PITCH.md. If you catch yourself starting one of these, stop
mid-sentence and use the right-hand column — that is less damaging than
finishing it.

| Never | Say instead |
|---|---|
| "Quantum is more accurate" | "Cheap enough to screen with, diverse enough not to miss the same people twice" |
| "We ran the QUBO on quantum hardware" | "The QUBO formulation runs on annealing hardware unmodified" — the panel was chosen with `neal` simulated annealing |
| "Our results ran on a quantum computer" | "The circuit was validated on `ibm_fez` and matched the simulator. The results are simulated — that run had 8 recordings and no score" |
| "4x fewer failures" | "3.4x — on the gene-expression arm" |
| Anything in kWh, joules or carbon | "Runtime and circuit evaluations" |
| "We pre-registered our results" | "Arm A was pre-registered, and it returned a null" |
| "We found 12 of the sick ones out of 200" | "…on a list drawn at the sealed 20% prevalence, because PTB-XL is a referral population at 58%" |
| "We detect heart attacks early" | "Among patients with a recorded infarction…" |
| "We detect disease earlier than a clinician" | "We tested that. On our data the signal was age. We report it as a null." |
| "81% accurate" (for an AUROC) | "Given one sick and one healthy person we rank the sick one higher 81 times in 100" |

## If you do not know

Say so, name the file, and offer to open it. Every number on every screen comes
from a file in `artifacts/`, and we can show any of them. Guessing in front of a
judge costs more than the answer was worth — see [DEFENCE.md §12](DEFENCE.md).
