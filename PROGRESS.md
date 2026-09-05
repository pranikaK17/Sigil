# Progress Checklist

Per-day checklists derived from [BUILD_PLAN.md](docs/BUILD_PLAN.md). One line per
task in the seven-day plan, with the file that proves it.

**How to use this.** Tick a box only when the named evidence file exists on
disk and you have looked at it. A box ticked because someone said the task was
done is worse than an empty box — it hides the gap until Day 7.

**Legend.** `[x]` done and verified · `[~]` partly done, detail in the note ·
`[ ]` not started. Colours are from the build plan: RED blocker, AMBER
dependent, GREEN independent, BLUE lead only.

**Last audited:** 2026-09-05 (Day 4), against the working tree on `main`
after pulling the frontend commit. Every tick below was checked against a file,
not a report. Test suite re-run at audit time: **10 passed.** Seal re-verified
intact.

**Nothing new has run in the ML pipeline since 2026-09-03.** `artifacts/` holds
exactly the Day 2–3 outputs; there is no `robustness.json`, no
`calibration.json`, no `vqc.json`, no `theta_trained.npz`, and no
`bootstrap_ci.py`. What changed in the last two days is the frontend landing on
`main` and two teammate arms progressing on their own branches.

---

## Status at a glance

| Day | Done | Partial | Not started | Total |
|---|---|---|---|---|
| Day 1 — Foundation | 4 | 3 | 0 | 7 |
| Day 2 — Clean data and safety net | 5 | 0 | 1 | 6 |
| Day 3 — Markers and kernel | 2 | 1 | 2 | 5 |
| Day 4 — Tuning and explanations | 0 | 0 | 5 | 5 |
| Day 5 — Decision support and verdict | 0 | 0 | 6 | 6 |
| Day 6 — Polish and proof | 0 | 0 | 5 | 5 |
| Day 7 — Rehearsal | 0 | 0 | 4 | 4 |
| **Total** | **11** | **4** | **23** | **38** |

The pipeline is five stages deep — cleaned, screened, panel-selected, encoded
and kernelled — out of roughly ten, plus the classical baselines and the
quantum SVM. Day 3's two main tasks landed on Day 2, so the ML path ran a day
ahead — but it has not moved since, and Day 4's five tasks are all untouched on
Day 4. **The ML path has gone from a day ahead to on the edge of late.**

**Two risks now, not one.** The result risk is unchanged and unsolved: Arm A
scores AUROC 1.000 and cannot resolve the comparison the seal commits us to
(blocker 1). The schedule risk is back: two days have passed with no pipeline
stage added, Day 4's five tasks are all untouched, the backend does not exist,
and three of the seven days are gone.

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
      Landed on `main` in `9803f12`, pulled locally 2026-09-05. **All eight
      screens exist** — `/` plus `dataset`, `envelope`, `markers`, `predict`,
      `quantum`, `robustness`, `scoreboard`, `threshold` — with `Card`, `Stat`
      and `Nav` components, Tailwind wired, and Next.js 15 + TypeScript
      configured. Seven of the eight read from `lib/mock.ts`.
      **This is the skeleton task and it is complete.** Wiring it to real data
      is a separate task and is not started: `lib/api.ts` sets
      `USE_MOCK = true`, and its `get()` already falls back on `ready: false`,
      so the empty-state contract is respected once the flag flips. Every
      number on screen today is invented — see Day 6 "remove every fake
      number".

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
- [ ] **M4 · T2 — Backend wired to two screens**
      → `backend/app/routers/*.py`
      Re-checked 2026-09-05, unchanged: `backend/` contains exactly
      `requirements.txt` and an empty `app/routers/.gitkeep`. **No FastAPI
      application exists — not a route, not a `main.py`.** This is now the
      single largest untouched piece of the build, and the frontend that would
      consume it is already built and waiting on mock data.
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
      Bootstrap, 2000 paired indices, per the sealed protocol. **Not started —
      `ml/src/bootstrap_ci.py` does not exist.** Confirmed 2026-09-05 by
      reading `metrics.json`: every one of the seven models has
      `auroc_ci: null`, and `primary_comparison` is `delta_auroc: null`,
      `delta_lo: null`, `delta_hi: null`, `verdict: null`. The sealed decision
      rule is an interval test, so **until this runs the project cannot state a
      verdict at all** — not "no advantage", not anything.
- [~] **GREEN — Marker selection screen · deck v1 · energy tracking**
      Marker screen exists at `frontend/app/markers/page.tsx` but renders
      `lib/mock.ts`, not the real `artifacts/panels/fold_*.json` — so the panel
      the QUBO actually chose has never been displayed. Deck v1: not started.
      Energy tracking: not started; `energy_kwh` is `null` on every model in
      `metrics.json`.

## Day 4 — Tuning and explanations · 2026-09-05 (today, nothing started)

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
      screened, panel-selected, kernelled and scored. Data card **complete**
      as of 2026-09-03 — licence and citation both verbatim, no `TBD` fields.
      (The earlier "still incomplete" note here contradicted Day 1 / M3 and was
      wrong; corrected 2026-09-05.)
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
- [~] **Arm C — PTB-XL** — acquired, verified, documented **and now feature-
      extracted** on the unmerged branch `origin/Mili/arm-c-ptbxl`. 21,799
      records, 18,869 patients, v1.0.3, CC BY 4.0 quoted verbatim from the
      shipped `LICENSE.txt`. No data committed; the branch is clean and merges
      without special handling. The raw waveforms are present locally under
      `data/raw/ptb-xl/` (gitignored).
      Mili also caught that the circulated task brief's expected counts
      (21,837 / 18,885) are wrong for v1.0.3 and reported the observed numbers
      rather than adjusting to match.
      **Moved past verification since the last audit.** `ml/src/ptbxl_features.py`
      (284 lines) turns the 100 Hz records into a **21,799 × 120 tabular
      matrix** — 10 features per lead (mean, std, min, max, ptp, rms, dominant
      frequency, and three band powers) across all 12 leads — recorded in
      `artifacts/clean/ptbxl/feature_summary.json`. Mili also audited
      `docs/criteria.md` against the working tree on that branch.
      **Still missing:** grouped folds (group key must be `patient_id`, 18,869
      of them), a label definition, and an ingestion adapter. This arm is the
      furthest along of the two candidates to replace Arm A.

---

## Branch inventory · audited 2026-09-05

Work that exists but is not on `main` is work the team cannot build against.
Checked with `git diff main...<branch> --stat` against a freshly fetched remote.

| Branch | Owner | Ahead of `main` | State |
|---|---|---|---|
| `main` | — | — | Local checkout synced with `origin/main` at `9803f12` |
| `origin/dataset-acquisition` | Aadya | ~1,021 lines, 10 files | **Arm B complete, unmerged.** Fetch/process/verify scripts, data card, `test_process_parkinsons.py` |
| `origin/Mili/arm-c-ptbxl` | Mili | ~700 lines of ML + docs | **Arm C complete, unmerged.** Feature extraction, data card, criteria audit. Already contains a merge of `main`, so it carries the frontend too |
| `origin/Ananya` | Ananya | 0 | Tip is `0e8fd9a`, already an ancestor of `main`. Fully absorbed — nothing pending |
| `origin/you/arm-cptbxl` | — | 0 | Identical to `origin/main`. A stale mirror; safe to delete |

**Merge hazard, unchanged and still live.** `origin/dataset-acquisition` fixed
its committed-CSV problem in `f942cd0`, but the 5.3 MB blob is still reachable
in that branch's history at `50bf173`. **Merge it with `--squash`, never a plain
merge**, or the blob enters `main`'s history permanently.
`origin/Mili/arm-c-ptbxl` has no such problem and merges normally.

**Nothing has been merged as part of this audit.** Both arms are still sitting
on their branches exactly as their owners left them.

---

## Criteria traceability

[criteria.md](docs/criteria.md) is the judge-facing map from requirement to evidence
file. Re-read on 2026-09-05: **6 of 22 rows complete, 2 partial, 14 empty** —
the file itself carries the row-by-row detail and the notes on the partials.
(An earlier version of this section claimed "0 of 19 rows are ticked"; that was
wrong on both numbers and is corrected here.)

Ticked: data cleaning, dimensionality reduction, feature selection,
QPU/simulator, data encoding, quantum SVM. Partial: missing/noisy handling
(noise half pending `robustness.json`), sensitivity/specificity vs baselines
(pending intervals), computational efficiency (pending `energy_kwh`).

**The 14 empty rows are the honest measure of what is left**, and they cluster
hard: four are the frontend/backend rows that need a live API, and the rest are
Day 4–5 ML stages. The build plan calls an empty row on Day 5 an alarm. It is
now Day 4.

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

2. **No confidence intervals anywhere.** `bootstrap_ci.py` does not exist and
   every `auroc_ci` in `metrics.json` is `null`. The sealed decision rule is an
   interval test, so this blocks the verdict *mechanically*, independently of
   blocker 1 — even a non-saturated arm cannot be reported without it. It was
   due on Day 3 and it is Day 4.

3. **The seal is unpublished.** The hash is the project's credibility
   mechanism and it is currently private. Re-verified intact on 2026-09-05
   (`seal.py` prints "hash unchanged") but `url` in `seal.json` is still `""`.
   A timestamped public post costs minutes and gets harder to backdate honestly
   every day it slips. **Six pipeline stages have now run against a private
   seal**; the "sealed before results" claim is the whole credibility argument
   and it is the one thing still unevidenced.

4. **No backend at all.** `backend/` holds `requirements.txt` and an empty
   router directory — no FastAPI app exists. This is now asymmetric with the
   frontend, which is built: eight screens are rendering invented numbers from
   `lib/mock.ts` with `USE_MOCK = true`, and every one of them stays fake until
   a route serves the artifacts that already exist on disk. The artifacts are
   there; the wire is not.

5. **Two finished arms are stranded on unmerged branches.** Arm B and Arm C are
   both done to the point their owners could take them, and neither is on
   `main`, so no integration work can start against either. Blocker 1 makes one
   of them the likely headline. See the branch inventory above.

6. **No grouped-split support has been exercised** for arm B or arm C. The code
   exists — `make_folds.py` writes a grouped manifest and was verified against a
   synthetic fixture with 0 subject overlaps — but it has never run on real
   data, because the data is on the unmerged branch. Arm B's group key is `id`
   (252 subjects); Arm C's is `patient_id` (18,869). A row-level split puts the
   same subject in train and test and invalidates every number for that arm.

7. **Statistical power is unmeasured** for both arms. Arm A is confirmed
   saturated at 1.000 (blocker 1) and arm B has 252 subjects; neither has been
   shown able to resolve the AUROC difference the sealed decision rule turns
   on. Arm C's 18,869 patients make it the only arm with obvious power, which
   is a further argument for it carrying the comparison. Compute the minimum
   detectable difference and report it — see the note in
   [LIMITATIONS.md](docs/LIMITATIONS.md).

8. **Cross-teaching has not happened.** Only the lead has written Qiskit, only
   the lead has run the ML pipeline, and 5 of 6 members have no environment
   sign-off. Day 7 budgets time for a Q&A drill and cross-teaching; that
   assumes there is something to cross-teach *from*, and currently the
   knowledge is concentrated in one person.

*(Resolved: baselines, QUBO and kernel scripts — all three ran on Day 2.)*
