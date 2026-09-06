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
- Must run fully offline

## Technology

| Layer | Stack |
|---|---|
| ML | Python 3.11, Qiskit, scikit-learn, D-Wave Ocean (`dimod`, `neal`), SHAP, CodeCarbon, NumPy, pandas |
| Backend | FastAPI, uvicorn, pydantic |
| Frontend | Next.js 15 App Router, TypeScript, Tailwind, Recharts, lucide-react |
| Quantum | Qiskit `Statevector` — exact, no shot noise (default). Qiskit Aer with a noise model and IBM Quantum hardware are the Day 6 additions; neither is a dependency today. |

A single config switch selects the quantum backend. Only the encoding and kernel stages read it.
