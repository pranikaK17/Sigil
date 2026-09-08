# Brief — presenting the quantum hardware run

**Owner:** whoever presents the quantum section.
**Status:** the run is **done**. Nothing needs to be executed before the
presentation. This brief is preparation, not a task.
**Written:** 2026-09-08. Every number here comes from
`artifacts/results/hardware_ptbxl.json`, which is committed.

---

## 1. What actually happened, in one paragraph

On 2026-09-08 we took the *exact same* `QuantumCircuit` object our simulator
uses, and submitted it to **`ibm_fez`** — a real 156-qubit IBM Heron r2
quantum processor — with eight PTB-XL ECG recordings encoded into it. The
hardware returned expectation values that matched our simulator to within the
machine's own noise. This proves the circuit we describe is the circuit that
really runs. **It does not prove anything about our accuracy**, because those
eight recordings had no labels attached and were never scored.

---

## 2. The numbers — memorise the four in bold

| What | Value |
|---|---|
| Device | **`ibm_fez`** (IBM Heron r2, 156 qubits) |
| Job ID | **`dafoa4d1ierc738nkpfg`** |
| Arm | C — PTB-XL ECG (fold 0) |
| Recordings sent | **8** |
| Qubits used | 12 (one per marker in our panel) |
| Observables per recording | 36 (Pauli X, Y, Z on each of 12 qubits) |
| Total measured values | 288 |
| Shots per circuit | 4,096 |
| Error mitigation | **none** |
| Queue at submission | 2 jobs |
| Wall clock | 87.7 seconds |
| Circuit depth | 12 → **15** after transpilation |
| mean \|hardware − simulator\| | **0.0153** |
| Shot noise (1/√4096) | **0.0156** |
| Within 3× shot noise | **93.8%** (270 of 288) |
| Worst single value | 0.1387 (8.9× shot noise) |

**The headline comparison:** the average disagreement (0.0153) is *slightly
below* the theoretical noise floor of taking 4,096 samples (0.0156). That is
about as good as an uncorrected device gets.

---

## 2b. The second run — 83 patients actually scored on a QPU

The run above proved the circuit. A second run, same day, went further: it
**scored 83 real ECG patients** using quantum features measured on
**`ibm_marrakesh`** (a different device — `least_busy` picked it), across 4
jobs and 742 seconds.

| | AUROC | 95% CI |
|---|---|---|
| **Hardware features** | **0.8253** | [0.7334, 0.9061] |
| Simulated features, same 83 patients | 0.8286 | [0.7369, 0.9124] |
| Difference | −0.0033 | |

**Mean per-patient probability difference: 0.0175.** Lead with this number, not
the AUROC. It is *paired* — the same patient scored both ways — so it is not
limited by the small sample the way the AUROC is. Scoring a patient on real
hardware instead of in simulation moves their predicted probability by under
two percentage points.

**Say it like this:**

> "We also scored 83 real patients using features measured on a quantum
> processor. The AUROC came out at 0.825 against 0.829 in simulation on the
> same patients — and per patient, the predicted probability moved by 0.0175.
> The model does not care that it was measured on noisy hardware."

**The four qualifiers, which must travel with it:**

1. The **training kernel is simulated** — 4,000 circuits do not fit the free plan.
   Only the test patients were measured.
2. **One fold**, not five.
3. **83 patients** of 4,356 in the test set.
4. The interval is **±0.09**, wide enough to cover our whole classical
   scoreboard. It supports *"consistent with our simulator"* and nothing stronger.

**Never say** "our benchmark ran on quantum hardware." The sealed comparison is
five folds and the full test set. This is a separate experiment, stored under
its own name, in no metrics file.

---

## 3. What to show — two things, about 60 seconds

### (a) The terminal

```bash
cd ~/Sigil
venv/bin/python scripts/present.py
```

Press **Enter** to reach **screen 10 of 12** (*"The circuit on real quantum hardware"*)
and **screen 11** (*"Scoring real patients on the QPU"*). Press `b` + Enter to go back, `q` +
Enter to quit.

Every number on that screen is read from the artifact file at the moment you
press Enter. Nothing is hard-coded, which is worth saying out loud if anyone
asks whether the numbers are typed in.

### (b) The IBM dashboard — this is the one that lands

Open **quantum.cloud.ibm.com** → sign in → **Workloads** → find job
**`dafoa4d1ierc738nkpfg`**.

This is third-party evidence, in our own IBM account, that we did not generate
ourselves. No slide can match it. **Open this tab before the presentation
starts and leave it open** — do not log in live in front of judges.

---

## 4. What to say — the script

> "We ran our kernel circuit on `ibm_fez`, a 156-qubit IBM Heron processor.
> Here's the job in our IBM account.
>
> Twelve qubits — one per marker in our panel. Thirty-six observables. Four
> thousand ninety-six shots. No error mitigation. The hardware agreed with our
> simulator to a mean difference of 0.0153, against a shot-noise floor of
> 0.0156 — so on average, within the noise of the machine itself.
>
> That validates the **circuit**, not the results. It was eight recordings
> with no labels and it produced no score. Every number on our scoreboard is
> an exact simulation. We say *'the circuit was validated on hardware'*. We do
> not say *'the results were produced on hardware'*."

**Say that last paragraph without being asked.** It is the strongest move
available. Most teams will claim a QPU ran their model; we are the team that
ran one *and* drew the line correctly. Volunteering the limit is what makes
the rest of our numbers believable.

---

## 5. Questions you will get, and the answers

**"Why only 8 patients?"**
> "Free-tier access on a queue-shared device — ten minutes of QPU time a
> month. Eight recordings is enough to prove the encoding transpiles correctly
> and returns the right expectation values, which is what we were testing.
> Scoring a full test fold is 4,356 recordings, about five hundred times the
> circuits. That is a budget constraint, not a physics one."

**"So did quantum actually help?"**
> "Not on accuracy, and we say so on the scoreboard. Our quantum model ranks
> third of nine on the ECG arm — a classical model beats it. What the quantum
> step buys is the panel: twelve measurable markers chosen so they don't all
> fail on the same patient."

**"Is this real quantum or a simulator?"**
> "Both, deliberately. The results are exact statevector simulation. This
> particular run is a real quantum processor — here's the job ID. We keep the
> two clearly separated, and we never mix them."

**"Why is the worst-case difference so much bigger than shot noise?"**
> "That's device noise, not sampling. Real qubits decohere and gates have
> errors, and we applied no error mitigation. 93.8 percent of our values are
> within three times shot noise; the tail is the hardware being hardware. We
> report the worst case rather than only the average."

**"Does the depth increase matter?"**
> "Depth went from 12 to 15 when transpiled onto the device's real
> connectivity — a very small increase, because our circuit uses a linear
> chain of CZ gates that maps almost directly onto the chip's layout. That is
> a design choice, not luck."

**"Could you run the whole thing on hardware?"**
> "Yes, with paid QPU time. The architecture doesn't change — one circuit per
> patient, which is why our cost scales linearly. It's the same code path;
> we'd only change how many rows we send."

---

## 6. Sentences that must never be said

| Never say | Because |
|---|---|
| "We ran our model on a quantum computer" | We ran the *circuit*. The model was never scored on hardware. |
| "Our results were produced on quantum hardware" | Every AUROC on every arm is simulated. |
| "We validated our results on hardware" | It validated the encoding, on 8 unlabelled recordings. |
| "We achieved quantum advantage" | We rank 3 of 9 on arm C. `pca12_rbf_svm` beats us by 8× the sealed margin. |
| "It ran faster on the QPU" | We measured no such thing. Efficiency is circuit evaluations and runtime. |
| Anything in kWh, joules, or carbon | `energy_kwh` is null everywhere. We never measured energy. |

The distinction that carries all of this: **circuit ≠ results**. If in doubt,
say "the circuit" and you cannot go wrong.

---

## 7. Arm C only — do not get this wrong

The hardware run covers **arm C (ECG) only**. Arms A (gene expression) and B
(Parkinson's voice) have **never** been submitted to a device.

The app enforces this: `/api/hardware` is keyed per arm, so the Limitations
screen shows the QPU run only while **arm C** is selected. If someone switches
the arm switcher to A or B, that screen correctly reports no hardware run.
`ml/tests/test_hardware_is_arm_c_only.py` guards it.

If you are demonstrating the Limitations screen, **make sure arm C is
selected** before you point at the hardware card.

---

## 8. How to reproduce it, if you are asked to

You do not need to. But if a judge asks "can you run it now", the honest
answer is *"yes, but it queues — minutes to hours, and it would spend our
remaining free QPU time."* The commands are:

```bash
bash scripts/setup_hardware.sh          # one-time; builds venv-hw/
export QISKIT_IBM_TOKEN="<api key>"     # from quantum.cloud.ibm.com
venv-hw/bin/python ml/src/hardware_run_ptbxl.py
```

**Why a second virtual environment.** `qiskit-ibm-runtime` needs Qiskit 2.x,
but our measured pipeline is pinned to Qiskit 1.2.4. Installing the hardware
SDK into the main `venv/` would silently change the simulator that produced
every number in `artifacts/`. So `venv-hw/` sits beside it: **`venv/`
measures, `venv-hw/` talks to hardware.** We verified the two produce
identical projections — difference exactly **0.0** — so the separation costs
us nothing.

If asked why we bothered: *"we didn't want a hardware experiment to change the
numbers we'd already committed to."* That is a rigour point, not an
inconvenience.

---

## 9. If something breaks live

| Problem | Do this |
|---|---|
| `present.py` prints "not computed" for hardware | You are in the wrong directory. `cd ~/Sigil` first. |
| Terminal colours look like garbage | Run `NO_COLOR=1 venv/bin/python scripts/present.py` |
| IBM dashboard asks you to log in | Skip it. The terminal screen is sufficient. Never log in live. |
| Someone asks for the raw file | `cat artifacts/results/hardware_ptbxl.json` — it is committed and readable. |
| You blank on a number | The screen has all of them. Read it off. That is why it exists. |

---

## 10. The one-sentence version

> **"We put our actual circuit on a real IBM quantum processor, it matched our
> simulator to within the machine's own noise, and here's the job ID — but
> that validated the circuit, not our results, and we're careful about the
> difference."**

If you remember nothing else, that sentence is defensible on its own.
