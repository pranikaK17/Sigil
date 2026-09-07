# Architecture

## Three layers

```
FRONTEND — Next.js 15, TypeScript, Tailwind  (localhost:3000)
   Knows nothing about ML. Fetches JSON.
        |  HTTP JSON
BACKEND — FastAPI  (localhost:8000)
   Reads artifacts/. Serves JSON. Does not train.
   One exception: /api/train (reduced config, hard timeout, cached fallback)
        |  reads files
ML PIPELINE — plain Python scripts
   Run from terminal. Write JSON and .npz to artifacts/.
   Never imported by the backend.
```

## Why this separation

- The frontend is built on day one against mock JSON, before any real result exists.
- ML contributors need no web development knowledge.
- A failure in any compute module cannot break the demo, because the backend only reads files already on disk.
- Six people work in parallel instead of queuing behind each other.

## Modality independence

Ingestion is the only modality-specific component. Every stage after it operates on a plain numeric matrix, so the same pipeline runs on gene expression, ECG-derived features, or clinical variables with only the ingestion adapter changed.

This is what makes "platform" an accurate word rather than an aspiration. Demonstrating the same code on a second modality is the proof.

## Backend design rules

- All disk reads go through `backend/app/loaders.py`
- A missing artifact returns `{"ready": false}` — never a crash, never a fabricated value
- Matrices are downsampled before serving; a 600x600 grid will hang a browser
- CORS allows `http://localhost:3000` exactly, no trailing slash

## Frontend design rules

- Screens are client components, because the arm switcher, fold picker and model selector all drive live refetches
- `lib/api.ts` exposes `fetchApi<T>` returning a `Loaded<T>` union — `ready`, `not-ready` or `error`. There is no fallback value: an unrun stage renders an empty state, never a number
- `lib/arm.tsx` holds the selected arm globally; `lib/types.ts` mirrors the backend payloads
- Recharts for charts, Tailwind for styling, no external CSS files
- **No browser storage.** No localStorage or sessionStorage anywhere.
- **Must run fully offline** — no CDN, no external fonts, no remote images. Not
  a convention: `test_the_frontend_loads_nothing_from_the_network` scans the
  whole tree and fails on any non-localhost URL outside a comment.
- The sidebar is **three modes** — Screening (do the job), Build (make a
  panel), Evidence (prove it) — not the pipeline's own order. Every route must
  appear in exactly one, and a test fails if one does not.
- Every screen carries `<LinkBadge n={...} />` naming its link in the five-link
  chain. `frontend/components/LinkBadge.tsx` holds the chain once, as data, and
  may not state a number that `docs/PITCH.md` does not carry. See
  `docs/FRONTEND.md` for the full map.

## Technology

| Layer | Stack |
|---|---|
| ML | Python 3.11, Qiskit, scikit-learn, D-Wave Ocean (`dimod`, `neal`), SHAP, CodeCarbon, NumPy, pandas |
| Backend | FastAPI, uvicorn, pydantic |
| Frontend | Next.js 15 App Router, TypeScript, Tailwind, Recharts, lucide-react |
| Quantum | Qiskit `Statevector` — exact, no shot noise (default). Qiskit Aer with a noise model and IBM Quantum hardware are the Day 6 additions; neither is a dependency today. |

A single config switch selects the quantum backend. Only the encoding and kernel stages read it.


## Live inference and the process boundary

Scoring a single ECG needs a 12-qubit statevector simulation. That code lives in
`ml/src/quantum_kernel.py` and `ml/src/trainable_kernel.py`, and **rule 3
forbids the backend importing `ml/src`**. `backend/app/train.py:164` already
recorded the repo's position on the alternative:

> the QUBO lives in ml/src and rule 3 forbids the backend importing it.
> Re-implementing it here would let the two copies drift, which is worse than
> not having it. NO QUANTUM KERNEL, for exactly the same reason.

Three options, two closed:

| Option | Verdict |
|---|---|
| Re-implement the simulator in `backend/app/` | **Rejected.** The exact duplication this repo has already refused, on the record. Two copies of a circuit is how the two silently diverge. |
| Import `ml/src` from the backend | **Rejected.** Violates rule 3 verbatim and contradicts `artifacts.py`'s own docstring. |
| Talk through a file, like every other boundary here | **Taken.** |

`backend/app/live.py` writes `data/uploads/live/<id>/request.json`, runs
`ml/src/infer_ptbxl.py` as a subprocess with `EGREEN_INFER_REQUEST` pointing at
that directory, and reads `response.json`. Rule 4 also holds: the backend fits
nothing. The models were fitted offline by `ml/src/export_inference.py`, and
only the `ml/src` process ever opens them.

```
browser  ->  /api/live/predict  ->  backend/app/live.py
                                         |  writes request.json
                                         v
                                   subprocess: ml/src/infer_ptbxl.py
                                         |  loads artifacts/inference/
                                         |  1 statevector simulation
                                         v
                                    response.json  ->  JSON to the browser
```

### The warm worker

A cold call cost ~1.8 s, almost all of it interpreter start plus the qiskit
import — the statevector simulation itself is milliseconds. So there is now one
long-lived `ml/src/infer_ptbxl.py --worker` process that loads the bundle once
and takes job directories on stdin:

```
backend/app/live.py  --(job dir on stdin)-->  infer_ptbxl.py --worker
                     <--("OK <dir>")-------   (bundle held in memory)
                        then reads response.json
```

**Measured: ~195 ms warm against ~1,785 ms cold**, and the payloads are
identical field for field — `ml/tests/test_warm_worker.py` asserts that, because
a cache that returns a slightly different number is worse than no cache.

Three properties matter more than the speed:

- **Still a subprocess.** Rule 3 holds exactly as before, and there is still no
  second simulator inside `backend/`.
- **stdin carries only a path.** The request and response stay in files. stdout
  is shared with anything that prints — a qiskit warning, a stray debug line —
  and a response corrupted by one of those would be a wrong number rather than
  an error. The worker points everything but the protocol at stderr.
- **The cold path was kept, not deleted.** If the worker is missing, wedged or
  killed, the call falls back to a fresh interpreter and the response says
  `path: "cold"`. The platform degrades to slow, never to broken, and the
  screen shows which one answered.

## The demo path

`/screening` is the front door for a non-specialist, and it deliberately does
**no compute at all**:

```
ml/src/export_cohort.py   (offline, once)
        |  reads the stored calibrated predictions, the fold manifest,
        |  ptbxl_database.csv and records100/
        v
artifacts/cohort/ptbxl_screening.json   (843 KB, committed)
        |  one file read, no work
        v
GET /api/screening/cohort  ->  /screening
```

The backend still reads only `artifacts/`, exactly as rules 3 and 4 require —
the cohort is an artifact like any other, produced by an `ml/src` script that
takes zero arguments. Nothing is recomputed at view time, which is why the demo
cannot fail on stage, and the worklist ranks by the ordering **stored in the
file** rather than re-sorting in the browser, so the screen and the Reveal
counts cannot disagree.

`ml/src/early_detection.py` → `artifacts/results/early_detection.json` →
`GET /api/early` → `/early` follows the same shape.

## Starting both services

```bash
bash scripts/demo.sh
```

Starts the API and the frontend, waits until both answer, polls until the
inference worker reports warm, and prints the URL. It **refuses to start when
either port is in use** rather than reporting a stale server as ready — which
it was caught doing on 2026-09-06, printing its success banner while the
processes it had launched were already dead.
