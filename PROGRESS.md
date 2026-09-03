# Progress Checklist

Per-day checklists derived from [BUILD_PLAN.md](docs/BUILD_PLAN.md). One line per
task in the seven-day plan, with the file that proves it.

**How to use this.** Tick a box only when the named evidence file exists on
disk and you have looked at it. A box ticked because someone said the task was
done is worse than an empty box — it hides the gap until Day 7.

**Legend.** `[x]` done and verified · `[~]` partly done, detail in the note ·
`[ ]` not started. Colours are from the build plan: RED blocker, AMBER
dependent, GREEN independent, BLUE lead only.

**Last audited:** 2026-09-03 (Day 2, after the lead's three scripts ran),
against the working tree on `main`. Every tick below was checked against a
file, not a report.

---

## Status at a glance

| Day | Done | Partial | Not started | Total |
|---|---|---|---|---|
| Day 1 — Foundation | 3 | 3 | 1 | 7 |
| Day 2 — Clean data and safety net | 4 | 0 | 2 | 6 |
| Day 3 — Markers and kernel | 2 | 0 | 3 | 5 |
| Day 4 — Tuning and explanations | 0 | 0 | 5 | 5 |
| Day 5 — Decision support and verdict | 0 | 0 | 6 | 6 |
| Day 6 — Polish and proof | 0 | 0 | 5 | 5 |
| Day 7 — Rehearsal | 0 | 0 | 4 | 4 |
| **Total** | **9** | **3** | **26** | **38** |

The pipeline is five stages deep — cleaned, screened, panel-selected, encoded
and kernelled — out of roughly ten, plus the classical baselines. Day 3's two
main tasks landed on Day 2, so the build is a day ahead on the ML path.

The schedule is no longer the risk. The result is: Arm A scores AUROC 1.000
and cannot resolve the comparison the seal commits us to. See blocker 1.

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
      Hash computed, committed and re-verified intact on 2026-09-03:
      `8735533aa890057016c617d32da280c444cf6952b50562978570892740e1c2b4`.
      **Outstanding and now urgent:** `url` in `seal.json` is still `""`. The
      hash has not been published anywhere public, so it proves nothing to
      anyone outside the team — a private file can be edited and re-hashed.
      Five pipeline stages have now run, so the "sealed before results" claim
      weakens every day this slips. Ready-to-post text is in
      `documentation.md`; it needs a real account and a timestamp we do not
      control. Also still needed: screenshot, and the printed copy for Day 6.
- [x] **M3 · T1 — Get the data · write the data card**
      → `docs/data_card.md`, `artifacts/clean/ingest_summary.json`
      Data downloaded and validated (801 × 20,531, 0 missing cells, 267
      constant columns). Card completed 2026-09-03: licence quoted verbatim
      from the UCI page, DOI `10.24432/C5R88H`, class counts read from
      `ingest_summary.json`. The saturation finding is recorded as a
      limitation with the measured numbers.
- [~] **M4 · T1 — Get everyone installed**
      → sign-off table in `documentation.md`
      `check_env.py` passes for the lead. **5 of 6 members have no record.**
      The script prints a pass but writes no file, so a sign-off table now
      exists for members to fill in themselves. Aadya and Mili have both run
      scripts successfully, so their environments work in practice — but
      neither has signed.
- [~] **M5 · T1 — Email the SPOC · start the criteria table**
      → `docs/criteria.md`
      Table audited row by row against files on disk: **5 of 22 complete, 2
      partial.** One row pointed at `artifacts/results/data_quality.json`,
      which has never existed — corrected to `clean_summary.json`.
      **The SPOC email is still outstanding.**
- [ ] **M-frontend · T2 · GREEN — Frontend skeleton with mock data**
      → `frontend/app`, `frontend/components`, `frontend/lib`
      All three directories contain only `.gitkeep`. Not started.

## Day 2 — Clean data and safety net · 2026-09-03 (today)

- [x] **LEAD · T3 · BLUE — Integrate; write baseline, QUBO and kernel scripts**
      → `ml/src/baselines.py`, `ml/src/qubo_select.py`, `ml/src/quantum_kernel.py`
      All three written and run end to end. 10/10 tests pass.
- [x] **M1 · T2 · RED — Run the cleaner**
      → `artifacts/clean/fold_*/data.npz`, `artifacts/clean/clean_summary.json`
      All 5 folds present. 20,054–20,084 features kept per fold, 0 imputed,
      448–478 constant columns dropped. Fitted on training rows only.
- [x] **M2 · T2 · AMBER — Screen 20,531 → 300**
      → `artifacts/clean/fold_*/screened.npz`, `artifacts/clean/screen_summary.json`
      All 5 folds at 300 candidates, ANOVA-F on training rows. `gene_7964` is
      top in every fold; pairwise overlap 253–267 of 300.
- [x] **M3 · T2 · AMBER — Run the five classical models**
      → `artifacts/results/metrics.json`
      Six models over all 5 folds on the selected panel. `dummy` = 0.487, so
      the leakage sanity check passes. **Every other model is at AUROC 1.000**
      — see the saturation note under Open blockers. Confidence intervals are
      `null` until `bootstrap_ci.py` runs.
- [ ] **M4 · T2 — Backend wired to two screens**
      → `backend/app/routers/*.py`
      `backend/` contains only `requirements.txt` and an empty router folder.
      No FastAPI application exists yet.
- [ ] **M5 · T1 — Get Qiskit running**
      → a 4-qubit circuit output
      Dependencies are pinned and importable, but nothing has been run or saved.

## Day 3 — Markers and kernel

- [ ] **LEAD · BLUE — Integration and scaffolds for Day 4**
- [x] **RED — QUBO panel selection** → `artifacts/panels/fold_*.json`
      Done early, on Day 2. 12 of 300 per fold. Shared failure within the panel
      0.031–0.039 vs 0.089–0.144 for a naive top-12. Stability 6–12 of 20
      seeds. **Anneal alone underperformed greedy**; a 1-swap refinement fixes
      it and does most of the optimisation — all three objectives are recorded
      in `panel_summary.json` and all three must be quoted together.
- [x] **AMBER — Quantum kernel** → `artifacts/grams/fold_*/`
      Done early, on Day 2. 801 circuit evaluations per fold in ~5s — the O(n)
      path, verified by the printed count. Kernel off-diagonal sd 0.24–0.26, no
      concentration. 24 of 36 projection dims are active (the Y expectations
      are zero by construction for an RY+CZ circuit).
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
      complete with verbatim licence. **Not on `main`.** The CSV-in-git problem
      was fixed by Aadya in `f942cd0`, but the 5.3 MB blob is still reachable
      in branch history at `50bf173` — **merge with `--squash`, never a plain
      merge.**
- [ ] **Arm B — grouped fold manifest** — **not started, and it is the
      blocker for this arm.** Group key is `id`. A row-level split puts the
      same voice in train and test and invalidates every arm B number.
- [~] **Arm C — PTB-XL** — acquired, verified and documented on the unmerged
      branch `origin/Mili/arm-c-ptbxl`. 21,799 records, 18,869 patients, v1.0.3,
      CC BY 4.0 quoted verbatim from the shipped `LICENSE.txt`. No data
      committed; the branch is clean and merges without special handling.
      Mili also caught that the circulated task brief's expected counts
      (21,837 / 18,885) are wrong for v1.0.3 and reported the observed numbers
      rather than adjusting to match. **Verification only** — no processing,
      no folds, no ingestion adapter.

---

## Criteria traceability

[criteria.md](docs/criteria.md) is the judge-facing map from requirement to evidence
file. **0 of 19 rows are ticked.** The build plan calls an empty row on Day 5
an alarm; it is Day 2, so this is not yet late, but nothing has moved.

## Open blockers, in the order they will bite

1. **Arm A is saturated and cannot answer the sealed question.** Confirmed
   with real numbers on Day 2, not predicted: logistic regression, linear SVM,
   RBF SVM and the PCA arm all score **exactly AUROC 1.000** on every fold;
   random forest 0.999953. `dummy` is 0.487, so this is not leakage — the task
   is simply trivially separable.

   The seal fixes the primary comparison as `quantum_svm_trained` minus
   `rbf_svm`, claiming an advantage only if the 95% interval excludes zero.
   With the classical arm at 1.000 the difference cannot be positive: the best
   available outcome is a tie at the ceiling. Bandwidth sweeps and circuit
   training cannot change that arithmetic.

   **A decision is needed now, not on Day 5.** The options are to headline a
   non-saturated arm (B or C) for the primary comparison, or to keep Arm A and
   present "no significant difference on a task where nothing can differ" as
   the honest finding — which is defensible under a committed protocol, but is
   a weaker story and should be a deliberate choice. `commitment/protocol.yaml`
   must not be edited either way; the seal stands.

2. **Baselines, QUBO and kernel scripts** — resolved on Day 2. All three run.
3. **The seal is unpublished.** The hash is the project's credibility
   mechanism and it is currently private. A timestamped public post costs
   minutes and gets harder to backdate honestly every day it slips.
4. **No backend and no frontend.** Two full layers, both untouched, with the
   app work concentrated in Days 5–6.
5. **Arm A's data card is unfinished** while arm B's is done.
6. **No grouped-split support** for arm B — and blocker 1 makes this urgent,
   because Arm B is now a candidate to carry the primary comparison.
7. **Statistical power is unmeasured** for both arms. Arm A is confirmed
   saturated at 1.000 (blocker 1) and arm B has 252 subjects; neither has been
   shown able to resolve the AUROC difference the sealed decision rule turns
   on. Compute the minimum detectable difference and report it — see the note
   in [LIMITATIONS.md](docs/LIMITATIONS.md).
