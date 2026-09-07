# Progress Checklist

Per-day checklists derived from [BUILD_PLAN.md](docs/BUILD_PLAN.md). One line per
task in the seven-day plan, with the file that proves it.

**How to use this.** Tick a box only when the named evidence file exists on
disk and you have looked at it. A box ticked because someone said the task was
done is worse than an empty box — it hides the gap until Day 7.

**Legend.** `[x]` done and verified · `[~]` partly done, detail in the note ·
`[ ]` not started. Colours are from the build plan: RED blocker, AMBER
dependent, GREEN independent, BLUE lead only.

**Last audited:** 2026-09-06 (Day 5), against the working tree on `main`.
Every tick below was checked against a file that was opened, not a report.

**The Day 4 and Day 5 pipeline stages have all run.** `artifacts/results/`
now holds `robustness.json`, `calibration.json`, `vqc.json`, `abstention.json`,
`bandwidth.json`, `scaling.json`, `hardware.json` and `metrics_ptbxl.json`, and
`theta_trained.npz` exists for all five folds on **both** arms. `bootstrap_ci.py`
and `significance.py` exist and have run; `docs/verdict.md` is written. The
backend serves all of it and the frontend reads the backend — `lib/mock.ts` is
deleted.

---

## Status at a glance

| Day | Done | Partial | Not started | Total |
|---|---|---|---|---|
| Day 1 — Foundation | 4 | 3 | 0 | 7 |
| Day 2 — Clean data and safety net | 6 | 0 | 0 | 6 |
| Day 3 — Markers and kernel | 4 | 1 | 0 | 5 |
| Day 4 — Tuning and explanations | 5 | 0 | 0 | 5 |
| Day 5 — Decision support and verdict | 5 | 1 | 0 | 6 |
| Day 6 — Polish and proof | 3 | 1 | 1 | 5 |
| Day 7 — Rehearsal | 0 | 0 | 4 | 4 |
| **Total** | **27** | **6** | **5** | **38** |

The pipeline is complete end to end: cleaned, screened, panel-selected,
encoded, kernelled, scored, calibrated, explained, stress-tested and
significance-tested, on two independent modalities. The platform is wired to
it and interactive.

**The sealed comparison now has a result on both arms.** The arm C scoring pass
was run on 2026-09-06: `quantum_svm_trained` is in `metrics_ptbxl.json` at
0.8089 [0.8033, 0.8146], and the sealed test returns +0.0030 [0.0022, 0.0037],
which excludes zero. The declared deviation is closed and
`commitment/protocol.yaml` was never edited.

**Read that number with its ranking, always.** The sealed rule names one
comparator. On the full board the quantum arm is 3 of 9 and `pca12_rbf_svm`
leads it by +0.0225 — 7.5x the sealed margin. "Passed the sealed test" and
"best model" are different claims and only the first is ours.

**The schedule risk is gone.** What remains is rehearsal and the seal
publication.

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
      Table audited row by row against files on disk: **6 of 22 complete, 2
      partial** as of 2026-09-03 (the D3 Quantum SVM row closed that day). One
      row pointed at `artifacts/results/data_quality.json`, which has never
      existed — corrected to `clean_summary.json`.
      **The SPOC email is still outstanding** — this is the half that keeps the
      row at `[~]`, and it has been outstanding for three days.
- [x] **M-frontend · T2 · GREEN — Frontend skeleton with mock data**
      → `frontend/app`, `frontend/components`, `frontend/lib`
      Landed on `main` in `9803f12`. The skeleton task is complete and has
      since been **superseded**: the screens now number ten, the mock data is
      deleted, and every number is fetched from the backend. See Day 6
      "remove every fake number" and [FRONTEND_WIRING.md](docs/FRONTEND_WIRING.md).

## Day 2 — Clean data and safety net · 2026-09-03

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
- [x] **M4 · T2 — Backend wired to two screens**
      → `backend/app/main.py`
      Exceeded: the FastAPI app serves **every** screen, not two — health,
      arms, dataset, seal, protocol, results, panel, quantum, predictions,
      verdict, calibration, robustness, abstention, bandwidth, scaling, vqc,
      hardware, ingest and the streamed train route. It imports nothing from
      `ml/src` and trains nothing outside `/api/train`. A stage with no
      artifact returns `{"ready": false}` with the command that would produce
      it.
- [x] **M5 · T1 — Get Qiskit running**
      → `ml/src/quantum_kernel.py`, `artifacts/grams/fold_*/pqk.npz`
      Overtaken and exceeded: the whole kernel was ported from PennyLane to
      Qiskit on Day 3 and 12-qubit circuits run in production at ~1.7s per
      fold. Verified exact against the old PennyLane kernels — worst element
      difference 2.287e-14. **Caveat on the tick:** this was the lead's port,
      not a member's learning exercise, so no member has a saved circuit output
      of their own and nobody but the lead has written Qiskit yet. The
      capability exists; the cross-teaching the task was really for does not.

## Day 3 — Markers and kernel · 2026-09-03

- [x] **LEAD · BLUE — Integration and scaffolds for Day 4**
      Day 4's scripts all exist and have run: `trainable_kernel.py`,
      `bandwidth.py`, `calibrate.py`, `shap_panel.py`, `robustness.py`.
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
- [x] **AMBER — Confidence intervals** → `artifacts/results/metrics.json`
      `ml/src/bootstrap_ci.py` exists and has run on both arms with the sealed
      `bootstrap_2000_paired_indices`. Every model now carries `auroc_lo` and
      `auroc_hi`. On arm A every model except `dummy` returns a **zero-width
      interval of [1.0000, 1.0000]** — which is what proves arm A cannot
      resolve the comparison. Arm C's intervals are informative
      (e.g. `rbf_svm` 0.8059 [0.8001, 0.8118]).
- [~] **GREEN — Marker selection screen · deck v1 · energy tracking**
      Marker screen now reads the real `artifacts/panels/fold_*.json` through
      `/api/panel/{fold}`, with a fold picker, per-marker strength and
      stability, the shared-failure comparison against a naive top-12, and all
      three optimiser objectives. Deck v1: not started. Energy tracking: not
      started — `energy_kwh` is still `null` on every model, so the efficiency
      claim must be stated as runtime, never as energy.

## Day 4 — Tuning and explanations · 2026-09-05

- [x] **LEAD · BLUE — Trainable circuit** → `artifacts/grams/*/theta_trained.npz`
      Present for all five folds on both arms. A bug where the rotations sat
      outside the entanglers — leaving the parameters dead — was found and
      fixed (commit `e0b1119`).
- [x] **RED — Bandwidth sweep** → `artifacts/results/bandwidth.json`
      3-fold CV inside training rows only. The sweep prefers c = 0.05; the
      results use c = 0.2. **Not silently corrected** — the curve is flat
      (every candidate scores ≥ 0.9999 on arm A) and changing c would
      invalidate every cached kernel, score and interval. The disagreement is
      shown on the Quantum Engine screen.
- [x] **AMBER — Calibration and risk tiers** → `artifacts/results/calibration.json`
      Tiers sealed at low 0.20 / high 0.60, read from
      `commitment/protocol.yaml`. Fitted on the calibration split only, never
      test. Isotonic where there are ≥ 200 rows.
- [x] **AMBER — Panel stability across folds** → `artifacts/panels/*_summary.json`
      Arm A 6–12 of 20 seeds, cross-fold overlap 1–5 of 12. Arm C is far
      better: 20/20 seeds and 8–12 of 12 agreement.
- [x] **GREEN — SHAP · noise stress test** → `artifacts/shap/fold_*.json`,
      `artifacts/results/robustness.json`
      TreeExplainer on `random_forest`, background 100 training rows, seed 42.
      Noise stress, label permutation, prevalence sweep and marker dropout all
      recorded and shown on the Robustness screen.

## Day 5 — Decision support and verdict · 2026-09-06

- [x] **LEAD · BLUE — VQC arm** → `artifacts/results/vqc.json`
      12 qubits, 48 trainable parameters, SPSA. Scored on both arms — 0.9469
      on arm A, 0.5555 on arm C. Reported as measured, including where it is
      the weakest arm.
- [x] **RED — Abstention with coverage proof** → `artifacts/results/abstention.json`
      Sealed target 0.90. Confidence is `|2p - 1|` on the calibrated
      probability, threshold fitted on the calibration split only. Coverage
      gaps are recorded rather than smoothed.
- [x] **AMBER — Final scoreboard** → `artifacts/results/metrics.json`,
      `metrics_ptbxl.json`
      Nine models on arm A, eight on arm C, all with paired bootstrap
      intervals, per-fold AUROC, and train/inference cost.
- [x] **AMBER — Prevalence sweep** (sealed at 0.001, 0.01, 0.05, 0.20)
      In `robustness.json`, held at sensitivity 1.0 / specificity 0.95, with
      PPV, NPV and screened-per-true-case. This is the table that keeps the
      screening claim honest.
- [x] **GREEN — Threshold slider · marker dropout**
      The threshold screen recomputes sensitivity, specificity, precision, F1
      and the full confusion matrix in-browser from pooled held-out
      predictions at any cut-off. Marker dropout is in `robustness.json`.
- [~] **GREEN — Selector comparison · limitations page** → `docs/limitations_page.md`
      Selector comparison done — mRMR, LASSO, random and naive top-12 are
      shown against the QUBO panel on the Markers screen. The limitations text
      ships at `/limitations`. Still to do: reconcile the wording with arm C,
      since the current text is written around arm A's gene expression.

## Day 6 — Polish and proof

- [x] **LEAD · BLUE — Live Train mode** → `/api/train` with a hard timeout
      Streams SSE from a reduced run — 2 folds, 120 rows, 25s deadline,
      nothing written to `artifacts/`. Every event carries `demo: true` and the
      cached full-pipeline figure is shown beside the live one throughout.
      Driven end to end in a browser.
- [x] **RED — Remove every fake number**
      `frontend/lib/mock.ts` is **deleted** and there is no `USE_MOCK` flag.
      Every screen fetches from the backend; a stage with no artifact renders
      "Not computed yet" plus the command that would produce it. Verified
      across all eleven routes in a headless browser: real data everywhere,
      zero console errors, nothing stuck loading.
- [x] Screens 9 and 10 *(optional)* — Robustness and Limitations both built.
- [~] **GREEN — Hardware run and scaling**
      Scaling done → `artifacts/results/scaling.json`, widths 4–12.
      Hardware **not** done → `hardware.json` records
      `attempted: true, completed: false`, reason: no `QISKIT_IBM_TOKEN`. This
      is reported on the Limitations screen rather than omitted.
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
      screened, panel-selected, kernelled and scored. Data card **complete**
      as of 2026-09-03 — licence and citation both verbatim, no `TBD` fields.
      (The earlier "still incomplete" note here contradicted Day 1 / M3 and was
      wrong; corrected 2026-09-05.)
- [~] **Arm B — UCI 470, Parkinson's voice** — **merged to `main`** (`9f9ebf6`).
      756 rows, 252 subjects, 3 per subject, 753 predictors, 0 missing.
      `docs/data_card_parkinsons.md` complete with verbatim licence. Cleaned
      and panel-selected: `artifacts/clean/parkinsons/` and
      `artifacts/panels/parkinsons_fold_*.json` exist for all five folds.
      **Superseded 2026-09-06 — this arm IS scored.** The line above said no
      model had been scored and no `metrics_parkinsons.json` existed. Both were
      true when written and false since Day 5. The file holds the same eight
      models as arms A and C; unlike arm A the arm does **not** saturate
      (`random_forest` 0.8094, `logistic_regression` 0.8028, `rbf_svm` 0.7671,
      `dummy` 0.4659), so it discriminates between models on ~150 test rows per
      fold. Calibration and the full robustness suite were added 2026-09-06;
      its label-permutation control passes at **0.4260**. Present it as a scored
      third arm.
- [x] **Arm B — grouped fold manifest** → `artifacts/folds/fold_manifest_parkinsons.json`
      Opened and checked: `grouped: true`, `group_key: "id"`, 252 groups
      across 756 rows, 5 folds, seed 42. The subject-level split is in place,
      so the same voice cannot appear in train and test.
- [x] **Arm C — PTB-XL** — **merged to `main` and carrying the primary
      comparison.** 21,799 recordings, 18,869 patients, v1.0.3, CC BY 4.0
      quoted verbatim from the shipped `LICENSE.txt`. No data committed; raw
      waveforms live locally under `data/raw/ptb-xl/` (gitignored).
      `ml/src/ptbxl_features.py` produces the 21,799 × 120 matrix — 10 features
      per lead across all 12 leads. Folds are the dataset authors' own
      `strat_fold`, paired 2/2/6 into five, with **0 of 18,869 patients
      spanning two official folds**, so the split is patient-disjoint without
      us having to defend a split of our own and the arm needs no seed.
      Cleaned, panel-selected, kernelled and scored — eight models in
      `artifacts/results/metrics_ptbxl.json` with paired bootstrap intervals.
      Mili caught that the circulated task brief's expected counts
      (21,837 / 18,885) are wrong for v1.0.3 and reported the observed numbers
      rather than adjusting to match.
      `quantum_svm_trained` was scored on 2026-09-06, bringing the arm to nine
      models and closing the sealed comparison.

---

## Branch inventory · audited 2026-09-05

Work that exists but is not on `main` is work the team cannot build against.
Checked with `git diff main...<branch> --stat` against a freshly fetched remote.

| Branch | Owner | Ahead of `main` | State |
|---|---|---|---|
| `main` | — | — | Local checkout synced with `origin/main` at `9803f12` |
| `origin/dataset-acquisition` | Aadya | — | **Arm B merged** into `main` at `9f9ebf6`. Branch retained for history |
| `origin/Mili/arm-c-ptbxl` | Mili | — | **Arm C merged** into `main`. Branch retained for history |
| `origin/Ananya` | Ananya | 0 | Tip is `0e8fd9a`, already an ancestor of `main`. Fully absorbed — nothing pending |
| `origin/you/arm-cptbxl` | — | 0 | Identical to `origin/main`. A stale mirror; safe to delete |

Both arms are on `main`. The 5.3 MB CSV blob hazard on
`origin/dataset-acquisition` was handled at merge time; check
`git log --stat` before pushing any further work from that branch.

---

## Criteria traceability

[criteria.md](docs/criteria.md) is the judge-facing map from requirement to
evidence file. Re-audited 2026-09-06 after the arm C scoring pass: **21 of 22
rows complete, 1 partial, 0 empty** — the file carries the row-by-row detail
and the note on the partial.

The one partial is the honest measure of what is left:

- **O6 · computational efficiency** — runtime and inference cost are recorded
  per model; `energy_kwh` is `null` everywhere. State the efficiency claim as
  runtime, never as energy.

## Open blockers, in the order they will bite

1. ~~**The sealed comparison has no result on arm C.**~~ **Closed 2026-09-06.**
   `quantum_svm_ptbxl.py` → `bootstrap_ci.py` → `significance.py` were run in
   sequence. `quantum_svm_trained` scores 0.8089 [0.8033, 0.8146] on arm C and
   the sealed test returns +0.0030 [0.0022, 0.0037]. `protocol.yaml` unedited,
   seal re-verified unchanged, all 19 tests pass. The new presentation risk is
   the opposite of the old one: the sealed test *fires*, and the ranking
   context must be said in the same breath — see the summary at the top.

2. **The seal is unpublished.** The hash is the project's credibility
   mechanism and it is still private. Re-verified intact (`seal.py` prints
   "hash unchanged") but `url` in `seal.json` is `""`, and the repository is
   private, so its git timestamps are not externally verifiable. The whole
   pipeline has now run against a private seal; "sealed before results" is the
   central credibility argument and it is the one thing still unevidenced.
   A timestamped public post costs minutes and gets harder to do honestly
   every day it slips.

3. ~~**Arm B has a panel but no result.**~~ **CLOSED 2026-09-06.** Arm B is
   fully scored; `metrics_parkinsons.json` holds the same model line-up as
   arms A and C. Unlike arm A it does not saturate — `random_forest` 0.8094,
   `logistic_regression` 0.8028, `rbf_svm` 0.7671, `dummy` 0.4659 — so it
   discriminates between methods on ~150 test rows per fold. **The sealed rule
   fires on arm B too** (+0.0077 [0.0041, 0.0115], quantum 4 of 8); never quote
   that without the ranking. This item stayed open in this file for a day after
   it was closed, and was caught on 2026-09-07 by the widened `arm_b_unscored`
   rule in `ml/tests/test_claims_consistency.py`.

4. **`energy_kwh` is `null` on every model.** The CodeCarbon accounting never
   ran. Objective 6 asks for computational efficiency; runtime and inference
   cost are recorded and defensible, energy is not. Either run it or drop the
   energy claim.

5. **No hardware run.** `hardware.json` records `attempted: true,
   completed: false` — no `QISKIT_IBM_TOKEN` in the environment. Reported on
   the Limitations screen rather than omitted. Optional, but if a token becomes
   available it is the difference between "would run on hardware" and "did".

6. **The limitations text is arm-A shaped.** `docs/limitations_page.md` and the
   `/limitations` screen are written around gene expression. Arm C now carries
   the primary comparison, so the wording needs a pass for the ECG arm.

7. **Statistical power is stated for arm A but not quantified for arm C.**
   Arm A is proven unable to resolve any difference — every non-dummy model
   returns a zero-width interval. Arm C's ~4,356 test recordings per fold are
   the answer to that, but the minimum detectable difference has not been
   computed. See the note in [LIMITATIONS.md](docs/LIMITATIONS.md).

8. **Cross-teaching has not happened.** Only the lead has written Qiskit and
   run the ML pipeline. Day 7 budgets time for a Q&A drill and cross-teaching;
   that assumes there is something to cross-teach *from*, and the knowledge is
   still concentrated in one person. This is now the largest people risk.

*(Resolved: baselines, QUBO and kernel scripts; confidence intervals; the
backend; both arms merged; grouped splits exercised on real data for arm B and
arm C; every fake number removed from the frontend.)*
