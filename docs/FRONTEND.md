# Frontend & API

## Screens

Fourteen routes in **three modes**. The modes are what a judge arrives with —
*can I use this*, *how does it work*, *should I believe it* — not the order the
pipeline runs in, which is how the sidebar used to be ordered. Mirrors
`components/Nav.tsx`; keep the two in step, and
`test_every_screen_is_reachable_from_the_nav` fails if a route has no entry.

Orthogonal to the mode, every screen carries `<LinkBadge n={...} />` naming its
link in the five-link chain (`docs/PITCH.md`). The `L` column is that number.
`test_every_screen_declares_its_chain_link` fails if a screen has none. The
home page is the exception: it *is* the chain.

| Route | L | Contents |
|---|---|---|
| `/` | — | **The argument, in five links.** Then the dataset, the model board, the verdict and the seal, directly below and unchanged |

### Screening — *do the job*

| Route | L | Contents |
|---|---|---|
| `/screening` | 4 | **The demo.** Three views over one stored file: worklist with a capacity slider and PPV/NPV in English, a patient card with the real ECG trace, and **the Reveal** — the judge picks their own 20 and sees what those patients had, against the platform, age alone and random. Arm C only, and it says so instead of showing the arm switcher. No compute, no network |
| `/clinic` | 4 | **Screening Clinic.** One ECG in, one decision out: P(abnormal), clinical tier, answer-or-abstain, triage action, occlusion drivers, and the classical comparators on the same recording. Shows whether the warm worker answered, and offers a restart. Additive — renders `Not computed yet` until `artifacts/inference/` exists |
| `/predict` | 4 | P(disease), **clinical** tier with action, confidence state, SHAP attribution, plain-language uncertainty |
| `/threshold` | 4 | Live slider with sensitivity, specificity, PPV, NPV, confusion matrix; Screening and Confirmatory presets |

### Build — *make a panel*

| Route | L | Contents |
|---|---|---|
| `/dataset` | 1 | Upload, validation, patient and class counts, licence, data quality panel |
| `/markers` | 2 | 20,531 to 300 to 12 funnel; paired correlation heatmaps; stability table; PCA comparison |
| `/quantum` | 3 | Kernel heatmap; alignment training curve; VQC curve; concentration-vs-qubits plot; bandwidth sweep |
| `/run` | 3 | Live reduced training run, streamed over SSE, shown beside the cached full-pipeline figure |

### Evidence — *prove it*

| Route | L | Contents |
|---|---|---|
| `/early` | 2 | Both early-detection analyses at equal weight: MI staging, and the longitudinal lead-time **null**. Carries `sealed: false` and the exclusion arithmetic on screen |
| `/envelope` | 5 | Published hash with date; unseal button revealing the protocol and re-verifying |
| `/scoreboard` | 5 | All arms with CI error bars and a zero reference line; calibration curve; runtime. **No energy column** — `energy_kwh` is `null` everywhere, so there is nothing to render |
| `/robustness` | 5 | Noise retention; prevalence/PPV; marker dropout; qubit scaling; limitations. **No hardware job ID** — the run was attempted and did not complete, so there is no job to cite |
| `/limitations` | 5 | What this is not; the hardware run that was attempted and not completed; the arms that were not pre-registered |

| — | `/trial` *(optional)* | Patient flow; pre-registered primary endpoint then secondaries in committed order; verdicts |
| — | `/sensitivity` *(optional)* | Four buttons re-displaying the primary endpoint under stress conditions |

`/trial` and `/sensitivity` are additive and unbuilt.

### Screens fixed to one arm

Most screens sit under a **global arm switcher**, so a sentence true on arm A
is served over arms B and C too. Two consequences, both enforced by tests:

- A screen that is arm-specific passes `arms={false}` to `<PageHead>` and names
  its own arm in the strapline. `/screening` is arm C only.
- A screen may say "pre-registered" only where it branches on `arm === "A"`.
  Arms B and C are a post-hoc record in `commitment_addendum/`.

## API routes

| Route | Returns |
|---|---|
| `GET /api/health` | `{"status": "ok"}` |
| `GET /api/dataset` | Counts, task, seed, data quality |
| `GET /api/seal` | Published hash, date, URL |
| `GET /api/protocol` | Raw text of the sealed protocol |
| `GET /api/panel/{fold}` | Selected markers, stability, naive and selected heatmaps |
| `GET /api/quantum/{fold}` | Kernel heatmap, config, variance, alignment history, bandwidth sweep |
| `GET /api/results` | Full metrics.json |
| `GET /api/predictions` | Per-patient `{y, p}` rows for the threshold slider |
| `GET /api/robustness` | Noise, prevalence, dropout, scaling |
| `GET /api/shap/{fold}` | Attributions |
| `GET /api/train` | Server-sent events; live training on a reduced config |

Every route returns `{"ready": false}` when its artifact is missing.

## Two modes

**Replay (default).** Loads cached artifacts. Full five-fold results. Performs no computation. Cannot fail due to a fault in any compute module. This is the demonstration mode.

**Live Train.** The single deliberate exception. Runs the full pipeline on 150 patients, 8 qubits, 1 fold, with a progress log, hard timeout, and automatic fallback to cached results. Target 60-90 seconds. Satisfies the "model training & evaluation dashboard" requirement, which replay alone does not.

A configuration panel exposes panel size, qubit count, encoding type, bandwidth, kernel type, and the classical comparator.

## How screens get their data

Mock-first development is over: `lib/mock.ts` was deleted on 2026-09-06 and there is no `USE_MOCK` flag. Every screen fetches from the backend through `lib/useApi.ts`, and a stage with no artifact renders "Not computed yet" plus the command that would produce it.

There is no fallback value anywhere in the frontend. A number on screen can always be traced to a file on disk. See [FRONTEND_WIRING.md](FRONTEND_WIRING.md) for the three states and the hooks.

## Constraints

- Runs offline; no network dependency at demo time
- No browser storage of any kind
- Every displayed figure traceable to a file
- **No fabricated placeholder values in the final build.** An empty panel is acceptable; an invented number is not.
- Loading skeletons, not blank flashes


## Live inference routes

| Route | Returns |
|---|---|
| `GET /api/live/status` | whether the inference bundle exists, its models, versions and guard results; `{ready:false, needs:...}` otherwise |
| `GET /api/live/records?fold=&limit=&q=` | held-out recordings a demo can pick, each with the fold that held it out |
| `POST /api/live/predict?ecg_id=&explain=` | the full decision payload for one recording, plus `path: "warm" \| "cold"` saying which process answered |
| `POST /api/live/reset` | drop the warm worker; the next prediction starts a fresh one |
| `GET /api/screening/cohort?traces=` | the stored screening cohort — 200 held-out patients, `traces=false` drops the waveforms (382 KB → 54 KB) |
| `GET /api/early` | both early-detection analyses, with `sealed: false` |

These cross a process boundary rather than importing `ml/src` — see
`backend/app/live.py` and `docs/ARCHITECTURE.md`.

### The warm worker

`/api/live/predict` is served by one long-lived
`ml/src/infer_ptbxl.py --worker` process that loads the fitted models once.
Measured on this machine: **~195 ms warm against ~1,785 ms cold**. Almost none
of the saving is arithmetic — a statevector simulation is milliseconds, and the
cost was starting CPython and importing qiskit.

It is started at boot by a FastAPI startup hook, in a thread, so `uvicorn` does
not look hung for two minutes on a machine about to be demoed. If the worker is
unavailable the call falls back to a fresh interpreter automatically and the
response says `path: "cold"`; **the screen shows that rather than hiding it.**
`ml/tests/test_warm_worker.py` asserts warm and cold produce the same payload
field for field, because a cache that returns a slightly different number is
worse than no cache.

## The `orientation` field

`/api/results`, `/api/predictions` and `/api/calibration` now carry an
`orientation` object:

```json
{ "positive_class": "NORM", "positive_class_is_healthy": true,
  "probability_means": "P(healthy) -- the clinical number is 1 - p",
  "orientation_declared": true }
```

**A screen must read it before labelling a probability or colouring a tier.**
A stored `p` is `P(positive_class)`, and on arm C the positive class is the
healthy one, so the sealed risk tiers run the other way round. `lib/orientation.ts`
provides `sealedTier`, `clinicalTier` and `probabilityOfDisease`; use those
rather than comparing `p` to a threshold inline.

When `positive_class_is_healthy` is `null` the backend has not declared an
orientation for that arm and the screen must show "Unknown", never a default
direction.

## Fallback contract

`/clinic` is additive. If `artifacts/inference/` has not been exported it
renders the standard `Not computed yet` empty state with the producing command,
and the other thirteen screens are untouched.

## Offline

The frontend loads nothing from the network: no CDN, no external fonts, no
remote images. The only host it talks to is the API on localhost. This is not
a convention — `test_the_frontend_loads_nothing_from_the_network` scans every
`.ts`, `.tsx`, `.css` and `.js` file under `frontend/` (comments excluded, since
a doc link fetches nothing) and fails on any other URL.

The ECG traces on `/screening` and the waveform on the patient card are inline
SVG drawn from numbers in the stored cohort file. No chart library is fetched
at runtime.

## Starting it

```bash
bash scripts/demo.sh          # API + web, waits for both, pre-warms, prints the URL
```

It refuses to start if either port is already in use, rather than reporting a
**stale** server as ready — which it was observed doing on 2026-09-06, banner
and all, while the processes it had started were dead.
