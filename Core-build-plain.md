# Egreen Quanta — Daily Build Plan

## Page 1

Egreen Quanta — Daily Build Plan
SIH26139 · Six parallel tasks per day · One technical lead, five rotating members
How this plan works
One lead, five members. The lead owns the repository, all integration, all refinement, and writes the scaffold for the next day's work. Members do not need to understand the whole system — they run what the lead
prepared, verify it worked, tune values, and document what they saw.
The lead runs one day ahead. Every evening the lead pushes tomorrow's scaffolds: scripts with clear inputs and outputs, and a one-line command to run each. Members never start from a blank file.
Assignment is daily, not fixed. Each morning the lead reads the day's six tasks, sees who is available and how confident they were yesterday, and assigns by tier. A member who did a T1 task on Tuesday may do a T2
task on Thursday. Nobody owns a permanent role except the lead.
Colour code — what it means for scheduling
RED
Blocker. Tomorrow does not start until this is finished. If it slips, the lead reassigns extra people to it immediately and cuts something else. Never assign a red task to someone who might not finish.
AMBER
Dependent. Cannot begin until a specific earlier output exists. The dependency is named in the table. If the input is late, this person switches to a green task from the parking lot rather than waiting idle.
GREEN
Independent. No dependencies. Can be done any day, by anyone, in any order. Safe to reassign, safe to postpone, safe to hand to whoever is free.
BLUE
Lead only. Integration, repository, scaffolds, refinement. Not assignable to members.
Difficulty tiers — how the lead assigns
T1
No coding. Download a file, run one given command, read the output, take a screenshot, fill in a document, click through the app, rehearse. Anyone can do these on day one.
T2
Run and tune. Execute a script the lead wrote, change a number or two at the top of the file, re-run, compare outputs, pick the best, save it. Requires reading an error message and asking for help.
T3
Write code. Implement something from a spec. Assign to the lead, or to the strongest member with the lead pairing for the first hour.
The daily rhythm. 15-minute standup each morning: lead reads out the six tasks and assigns. 10-minute check at midday: anyone blocked says so. 15-minute close each evening: everyone confirms their output file
exists in artifacts/, and the lead pushes tomorrow's scaffolds.

## Page 2

PHASE 1 — Foundation (Day 1)
Goal: the repository exists, the data is in it, the folds are frozen, and the envelope is sealed. Nothing scientific happens today.
Slot
Tier
Task
Depends on / Done when
LEAD
T3
Repo, environment, scaffolds. Create the repo and folder tree. Write requirements.txt. Write and test the fold-generator script, the cleaning
script, and the screening script so members can run them tomorrow with one command each.
Nothing. 
Done: members can clone and run python
src/make_folds.py without editing anything.
M1
T1
Run the fold generator, publish the fold file. Clone repo, run the one command the lead provided, confirm it prints "Wrote 5 folds", push
fold_manifest.json, announce in the group chat.
Lead's script.
Done: file is in the repo and everyone has been told.
Everything tomorrow depends on this.
M2
T1
Seal the envelope. Fill in the protocol.yaml template with the agreed model list and metrics. Copy the fold file next to it. Run the hash command.
Post the hash publicly with today's date. Screenshot it.
M1's fold file.
Done: 64-character hash is published and screenshotted.
Must happen before any experiment.






M3
T1
Get the data. Download the dataset, put it in data/raw/, record the exact licence wording, file size, row and column counts. Write the one-page data
card.
Nothing.
Done: data card in docs/ and files in place.
M4
T1
Get everyone installed. Walk each member through Python, VS Code, and the install command. Fix the "Add Python to PATH" problem. Write down
every error you hit and its fix.
Nothing.
Done: all six can run the import check successfully.
M5
T1
Email the SPOC. Start the criteria table. Request the official rules, rubric, PPT template, team composition. Then build a table listing every judging
criterion with a blank column for "which file proves this".
Nothing.
Done: email sent, table exists with gaps visible.










PHASE 2 — Data and safety net (Days 2–3)
Goal: clean data, a working classical result, and the twelve markers. After Day 3 the project cannot completely fail.
Day 2
Slot
Tier
Task
Depends on / Done when
LEAD
T3
Integrate and scaffold ahead. Review yesterday's outputs. Write the baseline-training script, the QUBO script, and the quantum similarity script for
tomorrow. Write the leakage test.
Day 1 outputs.
Done: three runnable scripts pushed.
M1
T2
Run the cleaner. Execute the cleaning script on the raw data. Confirm zero blanks afterwards. Record how many values were imputed, clipped, and
how many columns dropped.
Fold file + data.
Done: cleaned arrays saved; quality numbers written down.
M2
T2
Screen 20,531 down to 300. Run the screening script inside each fold. Confirm you get 300 columns per fold and that different folds give slightly
different sets — that is correct.
Cleaned data (M1).
Done: 300-column arrays saved per fold.
M3
T2
Run the five classical models. Execute the baseline script. Print AUROC for each. Confirm the dummy model scores about 0.5 — if it scores high,
something is wrong, tell the lead.
Cleaned data (M1).
Done: five numbers, saved to metrics.json.
M4
T2
Build the app skeleton. Take the lead's Streamlit template. Make all eight screens exist and be clickable, filled entirely with made-up numbers. No
real data at all today.
Nothing.
Done: eight screens open and navigate.
M5
T1
Get Qiskit running. Install it, run the lead's 4-qubit hello-world circuit, confirm numbers come out. Then read the two-page explainer the lead
wrote and be ready to explain what a qubit is.
Nothing.
Done: circuit runs; can explain it aloud.
Day 3
Slot
Tier
Task
Depends on / Done when
LEAD
T3
Integrate. Write the trainable circuit. Merge yesterday's outputs. Run the leakage test and fix anything it catches. Begin the parameterized circuit
— this is the hardest piece and the lead owns it.
Day 2 outputs.
Done: leakage test passes; trainable circuit skeleton runs.
M1
T2
Solve the marker puzzle. Run the QUBO script on the 300 candidates. Confirm exactly twelve come out. Save them.
300-column arrays (D2/M2).

## Page 3

Done: twelve markers saved per fold. The quantum work
depends on this.
M2
T2
Build the similarity table. Run the quantum kernel script on the twelve markers. Confirm it takes seconds, not hours — if it is slow, you built the
expensive version, tell the lead.
Twelve markers (M1).
Done: .npz saved with a 1.0 diagonal.
M3
T1
Confidence intervals. Run the bootstrap script on yesterday's baseline results. Write down each model's range. Highlight any two models whose
ranges overlap.
Baseline results (D2/M3).
Done: ranges saved and recorded.
M4
T2
Wire real files into the app. Replace the fake numbers on Screens 1, 2 and 7 with real saved files. Leave the rest fake for now.
Any saved artifacts.
Done: three screens show real data.
M5
T1
Deck version one. Energy tracking. Build slides using the official delivery table's five headings as the section titles. Add CodeCarbon to one script
and confirm it writes a number.
Nothing.
Done: deck outline exists; one energy number recorded.

## Page 4

PHASE 3 — Quantum depth and decision support (Days 4–5)
Goal: the circuit learns, the system produces risk tiers, and it knows when to refuse.
Day 4
Slot
Tier
Task
Depends on / Done when
LEAD
T3
Finish the trainable circuit. Get the alignment training converging. Save the learning curve. This is the highest-priority item in the entire project — it
closes the "parameterized quantum circuits" requirement.
Similarity table (D3/M2).
Done: alignment number climbs across 30 steps; curve
saved.
M1
T2
Tune the bandwidth dial. Re-run the similarity script six times with c = 0.05, 0.1, 0.2, 0.4, 0.7, 1.0. Record the AUROC for each. Keep the best.
Skipping this is the single most common reason quantum results look bad.
Similarity table.
Done: six numbers recorded, best value saved to config.
M2
T2
Calibration and risk tiers. Run the calibration script, draw the curve, then apply the tier thresholds (20% / 60%) and check the tier counts look
sensible.
Baseline results.
Done: calibration curve saved; tier counts recorded.
M3
T2
Panel stability check. Re-run the QUBO twenty times with different seeds. Count how often each marker is chosen. Build the stability table.
QUBO script (D3/M1).
Done: table showing each marker's selection frequency.
M4
T2
SHAP and the diversity heatmaps. Run the SHAP script. Then build the two side-by-side correlation heatmaps: naive top-twelve versus the QUBO
panel.
Twelve markers.
Done: SHAP plot and both heatmaps saved as images.
M5
T1
Noise stress test. Run the damage script at 5%, 10% and 20%. Record AUROC at each level for both arms. Plot it.
Any trained model.
Done: four-point degradation chart saved.
Day 5
Slot
Tier
Task
Depends on / Done when
LEAD
T3
VQC arm. Integration. Add the small variational classifier (8 qubits, 3 layers) as a second quantum arm. Merge everything. Re-run the leakage test.
Twelve markers.
Done: VQC produces an AUROC; full pipeline runs end to
end.
M1
T2
The abstention layer. Run the calibration-threshold script. Then sweep the target from 70% to 95% and plot promised versus actual reliability. This
one chart is what convinces a technical judge.
Calibrated model (D4/M2).
Done: dots sit close to the diagonal; chart saved.
M2
T2
The final scoreboard. Run the significance script comparing quantum against best classical. Write down the difference and its interval. Note plainly
whether it crosses zero.
All model results.
Done: one sentence stating the verdict.
M3
T2
Prevalence sweep. Recompute PPV at 0.1%, 1%, 5% and 20% disease prevalence. Plot it. Highest value-per-hour task in the plan.
Calibrated probabilities.
Done: PPV-versus-prevalence curve saved.
M4
T2
Threshold slider and marker dropout. Add the live slider with Screening and Confirmatory presets. Then test performance with each of the twelve
markers removed in turn.
Calibrated model.
Done: slider works; twelve dropout numbers recorded.
M5
T1
Selector comparison. Docs. Run the comparison of the QUBO panel against mRMR, LASSO, PCA and twelve random markers. Then write the
limitations page and model card.
Twelve markers.
Done: five-way comparison table; limitations page drafted.
Day 5 kill decision. If the trainable circuit is not converging by this evening, stop. Ship the fixed-parameter version, say so plainly on stage, show the code. Do not let it consume Day 6.

## Page 5

PHASE 4 — Polish and proof (Day 6)
Goal: everything real, everything visible, nothing left to build.
Slot
Tier
Task
Depends on / Done when
LEAD
T3
Live Train mode. Final integration. Add the real Train button running a reduced configuration (150 patients, 8 qubits, 1 fold) with a hard timeout
and automatic fallback to cached results. Freeze the repo.
Full pipeline.
Done: button completes in under 90 seconds, twice in a
row.
M1
T2
Wire every remaining screen to real files. No fake numbers anywhere. Walk all eight screens and confirm each figure traces to a file in
artifacts/.
All artifacts.
Done: zero placeholder values remain.
M2
T2
Screen 9 — Trial Results. Lay out the pre-registered endpoints in the order they appear in protocol.yaml, each with its verdict. Add the enrolment
flow diagram.
Final scoreboard (D5/M2).
Done: endpoint order matches the sealed file exactly.
M3
T2
Screen 10 — Sensitivity analyses. Four buttons reading cached results: label shuffle, noise, prevalence, marker dropout. Each must respond in
under two seconds.
D4/M5 and D5/M3, M4.
Done: all four buttons work offline.
M4
T1
Hardware run and the qubit scaling chart. Sign up for IBM Quantum free tier, run one tiny job, record the job ID. Then run the scaling sweep from
4 to 16 qubits and plot time against qubit count.
Nothing.
Done: job ID written down; scaling chart saved.
**NOT DONE (2026-09-06).** The scaling chart exists (`artifacts/results/scaling.json`).
The hardware run was attempted and never completed -- no IBM Quantum token was
available -- so there is no job ID. `artifacts/results/hardware.json` records
`completed: false`. This line is the original plan, kept as history; do not read
it as a record of what happened.
M5
T1
Record the backup video. Print the seal. Screen-capture a full clean run of the demo. Print the published hash on paper with its date, to hand to a
judge.
Working app.
Done: video on a phone and a USB stick; hash printed.
PHASE 5 — Rehearsal (Day 7)
Goal: nobody is surprised on stage. No new features today, under any circumstances.
Slot
Tier
Task
Depends on / Done when
LEAD
T1
Freeze. Verify. Drill. Tag the final commit. Check every number on every slide against its file. Run the Q&A drill — fire the ten expected questions at
random members.
Everything.
Done: every member answers every question without notes.
M1–M5
T1
Cross-teaching, then three timed rehearsals. Each member explains a part of the pipeline they did not build, to the person who did build it. Then
three full run-throughs with a stopwatch, including the Live Train button, with the WiFi turned off.
Working demo.
Done: three clean run-throughs under time; everyone can
give the 30-second version cold.
Why cross-teaching matters more than it sounds. Judges pick a random team member and ask what a part does. A team where only the lead understands the quantum piece loses to a weaker but coherent team.
This is the single most common avoidable loss.
Parking lot — green tasks, always available
If someone finishes early, or their amber task is blocked because an input is late, they take one of these instead of waiting. None of them depend on anything.
Task
Tier
Why it is worth doing
Write the README
T1
Required deliverable. Judges check documentation.
Record dataset licence wording verbatim
T1
Never paraphrase a licence. Quote it.
Build the criteria-to-file traceability table
T1
Exposes gaps early rather than on Day 7.
Draft answers to the ten expected questions
T1
Everyone needs these memorised, not read.
Make the architecture diagram
T1
Label each block with the official deliverable it satisfies.
Verify the IBM and D-Wave free-tier terms
T1
Offers change. Screenshot what you find.

## Page 6

Write the plain-English glossary for the app
T1
Every technical word on screen needs a tooltip.
Prepare the twelve index cards prop
T1
Ten seconds of demo that judges actually remember.
Second-modality data adapter
T2
Proves "platform" rather than "detector". Highest-value green task.
Dependency map — what blocks what
If this is late…
…then this stops
Action
Fold file (D1)
Everything. Cleaning, screening, baselines, QUBO, quantum, all of it.
Lead drops
all other
work and
ships a
rough
version by
lunchtime.
Seal (D1)
Nothing technically — but the seal becomes worthless if any experiment ran first.
Nobody runs
a model
until the
hash is
published.
Cleaned data (D2)
Screening, baselines, everything downstream.
Fall back to
raw
standardised
data; note it
in
limitations.
Twelve markers (D3)
Quantum kernel, SHAP, abstention, all quantum arms.
Fall back to
top-twelve
by simple
filter; report
the
substitution
honestly.
Similarity table (D3)
Trainable circuit, VQC, quantum scoreboard.
Freeze the
classical-
only result.
It is a
complete
platform on
its own.
Trainable circuit (D4–5)
The "parameterized circuits" claim.
Ship fixed-
parameter
version and
say so
plainly. Do
not overrun
into Day 6.
Screens 9 and 10 (D6)
Nothing. They are additive.
Cut without
hesitation.
Screen 9
alone carries
most of the
value.

## Page 7

Three rules that outrank the schedule
Nobody makes their own patient split. Everyone reads the one fold file. This is how teams cheat without meaning to, and it is what a sharp judge checks first.
Everybody writes results to files. Nobody imports anybody else's code. You exchange files in artifacts/. This is the mechanism that lets six people work at once instead of queuing behind each other.
Everybody must be able to explain the whole pipeline. Not just their own part. Cross-teach on Day 4 and Day 7.
The lead's veto. When someone proposes an exciting new feature mid-week, the answer is no, and it goes on the Roadmap slide. Scope creep after Day 4 is the most reliable way to lose.
