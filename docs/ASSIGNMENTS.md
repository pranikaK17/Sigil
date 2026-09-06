# Days 3–7 — assignment sheet

> **Historical record — written 2026-09-03, do not read as current state.**
> Both dataset arms have since been merged and the pipeline has run to
> completion, so notes here about unmerged branches are stale. For current
> state see [PROGRESS.md](../PROGRESS.md) and [criteria.md](criteria.md).

**Who this is for:** the lead, allocating five members across the four build
days that remain. Members read their own row, not the whole sheet.

**Written:** 2026-09-03, end of Day 2, against the state audited in
[PROGRESS.md](../PROGRESS.md). Day 2 finished ahead — QUBO selection and the
quantum kernel, both Day 3 tasks, already ran.

---

## The capacity problem, stated plainly

Four build days remain (Days 3–6). Day 7 is rehearsal — no new features, that
rule is not negotiable.

| | Available | Needed at full scope |
|---|---|---|
| Member slots | 5 members × 4 days = **20** | ~21 tasks |
| Lead slots | **4 days** | ~12 substantial code pieces |

Members are within a rounding error of capacity. **The lead is not.** Every
T1/T2 task on this sheet needs a script or a scaffold that only the lead can
write, so lead-days are the binding constraint on the whole team, not just on
the lead's own list.

At full scope this does not close. Scope must come out now, on Day 3, while
cutting is still cheap.

## Cut these, and say so on the Roadmap slide

| Cut | Why it is safe to lose |
|---|---|
| **VQC arm** (Day 5, lead) | A second quantum arm. The sealed primary comparison does not use it. Costs a lead-day for a bar on a chart. |
| **Trainable circuit** (Day 4, lead) | The Day 5 kill decision already anticipates shipping the fixed-parameter version. Make that call on Day 3 instead of Day 5 and recover the day. |
| **Live Train mode** (Day 6, lead) | The most demo-fragile feature in the build, on the day with the least slack. |
| **Hardware validation run** (Day 6) | Nice to have. Nothing depends on it. |
| **Screens 9 and 10** | Already marked optional. |

That is roughly three lead-days recovered, and they go straight into the
backend and frontend, which are load-bearing for Deliverable 5 and are the
only two layers still at zero.

**Do not cut:** bootstrap CIs, calibration, abstention, SHAP, the prevalence
sweep, or the limitations page. Those are what the sealed protocol commits to
and what the judges' criteria table maps onto.

## The decision that blocks Day 4 planning

Arm A returns **AUROC 1.000** on four of six models. The sealed comparison is
`quantum_svm_trained` − `rbf_svm`, claimed only if the 95% interval excludes
zero — against a ceiling, that difference cannot be positive.

Decide on **Day 3 morning** which arm carries the primary comparison. Every
Day 4–5 assignment below marked *(arm decision)* changes depending on the
answer. Do not edit `commitment/protocol.yaml` either way — the seal stands,
and the verdict is reported against it whatever it says.

---

## Day 3 — catch up on Day 1 debt, unblock the arms

Nothing here needs new code from the lead except the CI script. Assign it all
first thing.

| Who | Tier | Task | Evidence | Notes |
|---|---|---|---|---|
| M1 | T1 | **Publish the seal.** Post the hash publicly with the date, screenshot it, fill the `url` field in `seal.json` | `artifacts/results/seal.json` | RED. Zero code. Gets harder to do honestly every day it slips. **Assign this before anything else.** |
| M2 | T1 | ~~Finish the Arm A data card~~ — **done 2026-09-03.** Card has no `TBD`; licence and citation verified verbatim against the live UCI page. **Reassign:** walk `docs/DATASETS.md` and confirm every arm's card names its licence, DOI and citation | `docs/data_card.md` | Arm A and Arm B cards are both complete. Arm C's card is on the unmerged `Mili/arm-c-ptbxl` branch — check it after M3's merge |
| M3 | T2 | **Merge review of the two dataset branches.** Strip the 5.3 MB CSV from `dataset-acquisition`, confirm `Mili/arm-c-ptbxl` merges clean | both branches on `main` | Blocks Arm B and C from being usable at all |
| M4 | T1 | **Criteria table.** Walk all 19 rows, tick what the artifacts already prove | `docs/criteria.md` | 0 of 19 ticked. Five stages now have evidence files — several rows can close today |
| M5 | T2 | **Run `bootstrap_ci.py`**, 2000 paired indices, fill `auroc_lo`/`auroc_hi` | `artifacts/results/metrics.json` | AMBER — needs the lead's script. Parking-lot task until it lands |
| **Lead** | | `bootstrap_ci.py`; **make the arm decision**; grouped-split support in `make_folds.py`; start the backend app | | Grouped split is what makes Arm B usable — group key is `id` |

## Day 4 — tuning, explanations, and the app starts

| Who | Tier | Task | Evidence | Notes |
|---|---|---|---|---|
| M1 | T2 | **Bandwidth sweep.** Run c over {0.05, 0.1, 0.2, 0.4, 0.7, 1.0}, keep the best on training folds only | `artifacts/grams/` | RED. Selection on training folds **only** — this is the leakage trap in this task |
| M2 | T2 | **Calibration and risk tiers.** Tiers are sealed at low 0.20 / high 0.60 — do not retune them | `artifacts/results/calibration.json` | AMBER |
| M3 | T2 | **Panel stability across folds.** Numbers already exist in `panel_summary.json`; turn them into the figure and the paragraph | `docs/` + deck | Stability is 6–12 of 20 seeds. Report it as it is |
| M4 | T1 | **Deck v1.** Every number traced to its file. Include all three QUBO objectives — anneal, refined, greedy | deck | See the honesty note in `qubo_select.py` |
| M5 | T2 | **Noise stress test.** 5/10/20% of test values damaged, AUROC retention curve | `artifacts/results/robustness.json` | GREEN once the script exists |
| **Lead** | | SHAP; calibration and bandwidth scripts; backend routes | | Ship the fixed-parameter circuit — do not start the trainable one |

## Day 5 — decision support and the verdict

| Who | Tier | Task | Evidence | Notes |
|---|---|---|---|---|
| M1 | T2 | **Abstention with coverage proof.** Sweep target 70–95%, plot requested vs achieved | `artifacts/results/abstention.json` | RED. Points near the diagonal is the evidence. Always report abstention rate beside accuracy |
| M2 | T2 | **Prevalence sweep** at 0.001, 0.01, 0.05, 0.20 | `artifacts/results/robustness.json` | Highest value-per-hour analysis in the project. It is arithmetic, not a model defect |
| M3 | T2 | **Marker dropout.** Each of the 12 removed in turn, replaced by its training mean | `artifacts/results/robustness.json` | Answers "what if a clinic can only run nine?" |
| M4 | T1 | **Limitations page.** Draft text exists — make it match the final numbers | `docs/limitations_page.md` | This text ships to users. Includes the Arm A saturation finding |
| M5 | T1 | **Selector comparison.** mRMR / lasso / random / naive panels are already in `fold_*.json` under `alternatives` — no re-run needed | deck + screen | Cheap win, already computed |
| **Lead** | | Significance test and `verdict.md`; final scoreboard; frontend screens | | One sentence, stated plainly. Null result is a valid finding |

## Day 6 — polish and proof

| Who | Tier | Task | Evidence | Notes |
|---|---|---|---|---|
| M1 | T1 | **Remove every fake number.** Every panel reads from a file or shows an empty state | all screens | RED. A placeholder that looks real is worse than a blank panel |
| M2 | T1 | **Backup video** of the full demo, and the printed seal for the table | video file | Insurance against the WiFi |
| M3 | T1 | **Qubit scaling figure** — construction time and kernel variance at 4, 6, 8, 10, 12 | `artifacts/results/robustness.json` | Declining variance indicates concentration. Measuring it is itself a contribution |
| M4 | T1 | **Accessibility and loading states** pass over the app | frontend | Parking-lot task promoted |
| M5 | T1 | **Label permutation run.** Shuffle labels, re-run, AUROC must collapse to ~0.5 | `artifacts/results/robustness.json` | The direct empirical test for leakage. Do this before Day 7, not on it |
| **Lead** | | Freeze the pipeline; final integration | | |

## Day 7 — rehearsal only

Everyone, no exceptions, no new features.

| Slot | Task |
|---|---|
| Morning | Freeze the repository. Verify every number on every slide against its source file |
| Midday | Q&A drill. **Cross-teaching — everybody can explain the whole pipeline, not just their part.** Judges pick at random |
| Afternoon | Three timed run-throughs with WiFi off |

Four questions every member must be able to answer cold:

1. Why do the folds come from one file?
2. What does the QUBO actually optimise, and how much of the optimisation did the annealer do?
3. Why is AUROC 1.000 not a good result?
4. What does the seal prove, and what does it not prove?

---

## Standing rules

1. Nobody makes their own patient split.
2. Everybody writes results to files; nobody imports anybody's code.
3. Blocked? Take a [parking-lot](BUILD_PLAN.md#parking-lot) task rather than waiting.
4. Log every task in [documentation.md](../documentation.md) the same day it lands — errors and fixes always go in the table at the bottom.
