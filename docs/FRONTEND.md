# Frontend & API

## Screens

| # | Route | Contents |
|---|---|---|
| 1 | `/dataset` | Upload, validation, patient and class counts, licence, data quality panel |
| 2 | `/envelope` | Published hash with date; unseal button revealing the protocol and re-verifying |
| 3 | `/markers` | 20,531 to 300 to 12 funnel; paired correlation heatmaps; stability table; PCA comparison |
| 4 | `/quantum` | Kernel heatmap; alignment training curve; VQC curve; concentration-vs-qubits plot; bandwidth sweep |
| 5 | `/predict` | Probability, risk tier with action, confidence state, SHAP attribution, plain-language uncertainty |
| 6 | `/threshold` | Live slider with sensitivity, specificity, PPV, NPV, confusion matrix; Screening and Confirmatory presets |
| 7 | `/scoreboard` | All arms with CI error bars and a zero reference line; calibration curve; runtime; energy |
| 8 | `/robustness` | Noise retention; prevalence/PPV; marker dropout; qubit scaling; hardware job ID; limitations |
| 9 | `/trial` *(optional)* | Patient flow; pre-registered primary endpoint then secondaries in committed order; verdicts |
| 10 | `/sensitivity` *(optional)* | Four buttons re-displaying the primary endpoint under stress conditions |

Screens 9 and 10 are additive. Build only if 1-8 are finished. Screen 9 alone carries most of the value.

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
