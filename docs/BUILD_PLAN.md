# Build Plan

Seven days. One technical lead plus five rotating members. Six parallel tasks per day.

## Roles

**Lead** owns the repository, all real code, all integration, and writes tomorrow's scaffolds today. Members never start from a blank file.

**Members** are assigned fresh each morning by difficulty tier. Nobody owns a permanent territory.

| Tier | Means |
|---|---|
| T1 | No coding. Run a given command, read output, screenshot, document, click, rehearse. |
| T2 | Run a script the lead wrote, change a value or two, compare outputs, save the best. |
| T3 | Write code from a spec. Four of these all week; the lead does them all. |

## Colours

| Colour | Scheduling meaning |
|---|---|
| RED | Blocker. Tomorrow does not start until it's done. |
| AMBER | Dependent. Cannot begin until a named input exists. If late, take a parking-lot task. |
| GREEN | Independent. Any day, anyone, any order. |
| BLUE | Lead only. |

## Days

**Day 1 — Foundation.** Repo and scaffolds (lead). Fold generator [RED]. Seal the envelope [RED]. Download data. Install everyone. Email the SPOC and start the criteria table. Frontend skeleton with mock data.

**Day 2 — Clean data and safety net.** Cleaner [RED]. Screen to 300 [AMBER]. Five classical baselines [AMBER]. Backend wired to two screens. PennyLane running.

**Day 3 — Markers and kernel.** QUBO selection [RED]. Quantum kernel [AMBER]. Confidence intervals [AMBER]. Marker selection screen. Deck v1 and energy tracking.

**Day 4 — Tuning and explanations.** Trainable circuit (lead). Bandwidth sweep [RED]. Calibration and risk tiers [AMBER]. Panel stability [AMBER]. SHAP and quantum screen. Noise stress test.

**Day 5 — Decision support and verdict.** VQC arm (lead). Abstention with coverage proof [RED]. Final scoreboard [AMBER]. Prevalence sweep [AMBER]. Threshold slider and marker dropout. Selector comparison and limitations page.

**Day 6 — Polish and proof.** Live Train (lead). Remove every fake number [RED]. Screens 9 and 10 [optional]. Hardware run and scaling. Backup video and printed seal.

**Day 7 — Rehearsal.** Freeze, verify every number against its file, Q&A drill. Cross-teaching, then three timed run-throughs with WiFi off. **No new features.**

## Kill decisions

**End of Day 4** — if kernels aren't saving to disk, freeze what works, report honestly, move that person to the app.

**End of Day 5** — if the trainable circuit isn't converging, ship the fixed-parameter version and say so on stage. Do not let it consume Day 6.

**Any day** — a new feature proposal goes on the Roadmap slide, not into the build.

## Dependency chain

```
fold manifest -> cleaning -> screening -> QUBO panel -> quantum kernel -> classification
                     |            |            |              |
                  baselines   PCA arm       SHAP        abstention, calibration
```

If the fold manifest is late, everything stops. Ship a rough version by lunchtime on Day 1.

## Parking lot

Blocked? Take one of these rather than waiting: README, verbatim licence, criteria table, memorising the Q&A, architecture diagram, verifying free-tier terms, app glossary, index-card prop, accessibility pass, loading states, second-modality adapter.

## Three rules above the schedule

1. Nobody makes their own patient split.
2. Everybody writes results to files; nobody imports anybody's code.
3. Everybody can explain the whole pipeline, not just their part. Judges pick at random.
