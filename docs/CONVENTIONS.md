# Conventions

## Python

- Scripts take **zero arguments** and run as `python ml/src/name.py`
- Every script prints a clear success line so a member can distinguish success from silent failure
- Fail loudly on missing inputs; never silently substitute a default
- `random_state=42` everywhere
- Write outputs to `artifacts/`, never to the repo root
- Type hints where they clarify; not required everywhere
- Comment the non-obvious, assuming a second-year undergraduate reader

Print style:

```
fold 0: 450 train, 20119 features kept
...
Imputed 1204 · clipped 8331 · dropped 412 constant columns
```

## FastAPI

- One router per domain in `backend/app/routers/`
- All disk access through `loaders.py`
- Missing artifact returns `{"ready": false}` with HTTP 200 — the frontend handles it
- Downsample matrices before serving
- No training logic except `/api/train`

## Next.js

- App Router. Server components by default; `"use client"` only for interactivity
- All fetching through `lib/api.ts` `get<T>(path, fallback)`
- Tailwind only; no CSS modules, no styled-components
- Recharts for all charts, wrapped in `ResponsiveContainer`
- **No localStorage or sessionStorage** — unsupported in this environment
- Every screen must render something when the backend is down

## Git

- Commit messages describe what changed: `bandwidth sweep done, best c=0.2`
- Never `--force` push
- Never commit `venv/`, `node_modules/`, or raw data
- `git pull` before every push
- Say in the group chat before editing a shared file outside your task

## Naming

| Thing | Convention | Example |
|---|---|---|
| Python files | snake_case | `qubo_select.py` |
| Artifacts | snake_case with fold suffix | `fold_0.json` |
| React components | PascalCase | `ScoreChart.tsx` |
| Routes | lowercase | `/api/panel/0` |
| Model names in JSON | snake_case | `quantum_svm_trained` |

Model names in `metrics.json` must exactly match the names in `commitment/protocol.yaml`. The trial-results screen renders endpoints in the committed order and will silently mismatch otherwise.

## Writing for users

- Never claim quantum advantage without a significance test
- Never state a biological cause; SHAP shows model influence only
- Every screen carries the research-prototype disclaimer
- Prefer an empty state over a placeholder number
