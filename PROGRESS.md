# Progress Checklist

Per-day checklists derived from [BUILD_PLAN.md](docs/BUILD_PLAN.md). One line per
task in the seven-day plan, with the file that proves it.

**How to use this.** Tick a box only when the named evidence file exists on
disk and you have looked at it. A box ticked because someone said the task was
done is worse than an empty box — it hides the gap until Day 7.

**Legend.** `[x]` done and verified · `[~]` partly done, detail in the note ·
`[ ]` not started. Colours are from the build plan: RED blocker, AMBER
dependent, GREEN independent, BLUE lead only.

**Last audited:** 2026-09-03 (Day 2 morning), against the working tree on
`main` at `0e8fd9a`. Every tick below was checked against a file, not a report.

---

## Status at a glance

| Day | Done | Partial | Not started | Total |
|---|---|---|---|---|
| Day 1 — Foundation | 3 | 2 | 2 | 7 |
| Day 2 — Clean data and safety net | 2 | 0 | 4 | 6 |
| Day 3 — Markers and kernel | 0 | 0 | 5 | 5 |
| Day 4 — Tuning and explanations | 0 | 0 | 5 | 5 |
| Day 5 — Decision support and verdict | 0 | 0 | 6 | 6 |
| Day 6 — Polish and proof | 0 | 0 | 5 | 5 |
| Day 7 — Rehearsal | 0 | 0 | 4 | 4 |
| **Total** | **5** | **2** | **31** | **38** |

The pipeline is two stages deep — cleaned and screened — out of roughly ten.
That is on schedule for Day 2 morning, but every remaining stage is unwritten
code, and four of the seven RED blockers are still ahead.

---

## Day 1 — Foundation · 2026-09-02

- [x] **LEAD · T3 · BLUE — Repo, environment, scaffolds**
      → `ml/src/*.py`, `scripts/setup.sh`, `scripts/check_env.py`, `SETUP.md`
      Seven scripts present. Python pinned to 3.11/3.12 with four dependency
      pins recorded in `documentation.md`. Test suite: 10 passed.
- [x] **M1 · T1 · RED — Fold generator, publish the fold file**
      → `artifacts/folds/fold_manifest.json`
      801 patients, 5 folds, 480 train / 161 calib / 160 test, seed 42.
      37.5% positive in every split of every fold. **Frozen — never re-run.**
- [~] **M2 · T1 · RED — Seal the envelope**
      → `artifacts/results/seal.json`
      Hash computed, committed and reproducible:
      `8735533aa890057016c617d32da280c444cf6952b50562978570892740e1c2b4`.
      **Outstanding:** the `url` field in `seal.json` is still `""`. The hash
      has not been published anywhere public, so it currently proves nothing to
      anyone outside the team. Also still needed: screenshot of the post, and
      the printed copy for Day 6.
- [~] **M3 · T1 — Get the data · write the data card**
      → `docs/data_card.md`, `artifacts/clean/ingest_summary.json`
      Data downloaded and validated (801 × 20,531, 0 missing cells, 267
      constant columns). **The arm A data card is still a template** — five
      `TBD` fields and `PASTE EXACT TEXT HERE` where the licence belongs. Note
      the arm B card is finished while arm A's is not.
- [X] **M4 · T1 — Get everyone installed**
      → every member passes `scripts/check_env.py`
      No record that anyone but the lead has a working environment.
- [X] **M5 · T1 — Email the SPOC · start the criteria table**
      → `docs/criteria.md`
      Table exists as a template. **0 of 19 rows ticked.**
- [ ] **M-frontend · T2 · GREEN — Frontend skeleton with mock data**
      → `frontend/app`, `frontend/components`, `frontend/lib`
      All three directories contain only `.gitkeep`. Not started.

## Day 2 — Clean data and safety net · 2026-09-03 (today)

- [ ] **LEAD · T3 · BLUE — Integrate; write baseline, QUBO and kernel scripts**
      → `ml/src/baselines.py`, `ml/src/qubo_select.py`, `ml/src/quantum_kernel.py`
      None of the three exist. This blocks M3 today and all of Day 3.
- [x] **M1 · T2 · RED — Run the cleaner**
      → `artifacts/clean/fold_*/data.npz`, `artifacts/clean/clean_summary.json`
      All 5 folds present. 20,054–20,084 features kept per fold, 0 imputed,
      448–478 constant columns dropped. Fitted on training rows only.
- [x] **M2 · T2 · AMBER — Screen 20,531 → 300**
      → `artifacts/clean/fold_*/screened.npz`, `artifacts/clean/screen_summary.json`
      All 5 folds at 300 candidates, ANOVA-F on training rows. `gene_7964` is
      top in every fold; pairwise overlap 253–267 of 300.
- [ ] **M3 · T2 · AMBER — Run the five classical models**
      → `artifacts/results/metrics.json`
      Blocked on the lead's `baselines.py`.
- [ ] **M4 · T2 — Backend wired to two screens**
      → `backend/app/routers/*.py`
      `backend/` contains only `requirements.txt` and an empty router folder.
      No FastAPI application exists yet.
- [ ] **M5 · T1 — Get PennyLane running**
      → a 4-qubit circuit output
      Dependencies are pinned and importable, but nothing has been run or saved.

## Day 3 — Markers and kernel

- [ ] **LEAD · BLUE — Integration and scaffolds for Day 4**
- [ ] **RED — QUBO panel selection** → `artifacts/panels/fold_*.json`
      Choose 12 of 300 via `neal` simulated annealing. Reward strength,
      penalise shared errors.
- [ ] **AMBER — Quantum kernel** → `artifacts/grams/fold_*/`
      **One circuit evaluation per patient, never per pair.** The pairwise
      variant is ~400× slower and is the known trap.
- [ ] **AMBER — Confidence intervals** → `artifacts/results/metrics.json`
      Bootstrap, 2000 paired indices, per the sealed protocol.
- [ ] **GREEN — Marker selection screen · deck v1 · energy tracking**

## Day 4 — Tuning and explanations

- [ ] **LEAD · BLUE — Trainable circuit** → `artifacts/grams/*/theta_trained.npz`
- [ ] **RED — Bandwidth sweep** (selected on training folds only)
- [ ] **AMBER — Calibration and risk tiers** → `artifacts/results/calibration.json`
      Tiers are sealed at low 0.20 / high 0.60.
- [ ] **AMBER — Panel stability across folds**
- [ ] **GREEN — SHAP and quantum screen · noise stress test** → `artifacts/shap/fold_*.json`

**Kill decision, end of Day 4:** if kernels are not saving to disk, freeze what
works, report it honestly, and move that person to the app.

## Day 5 — Decision support and verdict

- [ ] **LEAD · BLUE — VQC arm** → `artifacts/results/vqc.json`
- [ ] **RED — Abstention with coverage proof** (target 0.90)
- [ ] **AMBER — Final scoreboard** → `artifacts/results/metrics.json`
- [ ] **AMBER — Prevalence sweep** (sealed at 0.001, 0.01, 0.05, 0.20)
- [ ] **GREEN — Threshold slider · marker dropout**
- [ ] **GREEN — Selector comparison · limitations page** → `docs/limitations_page.md`
      Draft text already written; needs to match the final numbers.

**Kill decision, end of Day 5:** if the trainable circuit is not converging,
ship the fixed-parameter version and say so on stage. Do not let it eat Day 6.

## Day 6 — Polish and proof

- [ ] **LEAD · BLUE — Live Train mode** → `/api/train` with a hard timeout
- [ ] **RED — Remove every fake number**
      Every panel must read from a file or show an empty state.
- [ ] Screens 9 and 10 *(optional)*
- [ ] **GREEN — Hardware run and scaling**
- [ ] **GREEN — Backup video · printed seal**

## Day 7 — Rehearsal

- [ ] Freeze the repository
- [ ] Verify every number on every slide against its source file
- [ ] Q&A drill · cross-teaching
- [ ] Three timed run-throughs with WiFi off

**No new features on Day 7.**

---

## Multi-modality arms

Added after the original plan. See [DATASETS.md](docs/DATASETS.md) and
[ACQUISITION.md](docs/ACQUISITION.md).

- [x] **Arm A — UCI 401, gene expression** — downloaded, ingested, cleaned,
      screened. Data card still incomplete (see Day 1 / M3).
- [~] **Arm B — UCI 470, Parkinson's voice** — verified and documented on the
      unmerged branch `origin/dataset-acquisition`. 756 rows, 252 subjects,
      3 per subject, 753 predictors, 0 missing. `docs/data_card_parkinsons.md`
      complete with verbatim licence. **Not on `main`**, and the branch commits
      5.3 MB of processed CSV into git — see the review notes before merging.
- [ ] **Arm B — grouped fold manifest** — **not started, and it is the
      blocker for this arm.** Group key is `id`. A row-level split puts the
      same voice in train and test and invalidates every arm B number.
- [ ] **Arm C — PTB-XL** — not started. Do not begin without the lead.

---

## Criteria traceability

[criteria.md](docs/criteria.md) is the judge-facing map from requirement to evidence
file. **0 of 19 rows are ticked.** The build plan calls an empty row on Day 5
an alarm; it is Day 2, so this is not yet late, but nothing has moved.

## Open blockers, in the order they will bite

1. **Baselines, QUBO and kernel scripts do not exist.** Today's M3 has nothing
   to run, and Day 3's RED blocker depends on them. This is the critical path.
2. **The seal is unpublished.** The hash is the project's credibility
   mechanism and it is currently private. A timestamped public post costs
   minutes and gets harder to backdate honestly every day it slips.
3. **No backend and no frontend.** Two full layers, both untouched, with the
   app work concentrated in Days 5–6.
4. **Arm A's data card is unfinished** while arm B's is done.
5. **No grouped-split support** for arm B.
6. **Statistical power is unmeasured** for both arms. Arm A saturates near
   AUROC 1.0 and arm B has 252 subjects; neither can resolve the AUROC
   difference the sealed decision rule turns on. Compute the minimum detectable
   difference and report it — see the note in [LIMITATIONS.md](docs/LIMITATIONS.md).
