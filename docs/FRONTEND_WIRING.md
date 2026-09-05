# Wiring the screens to real data

For whoever takes the frontend task. Written 2026-09-05, after the backend
landed.

## Start the backend first

```
cd backend && ../venv/bin/python -m uvicorn app.main:app --reload --port 8000
curl localhost:8000/api/health     # {"status":"ok"}
curl localhost:8000/api/arms       # which arms have results
```

## Flipping `USE_MOCK` is NOT enough

`lib/api.ts` has a `USE_MOCK` flag and a `get()` helper, but **the screens do
not use them**. Every page imports the mock object directly:

```tsx
import { mockMetrics } from "@/lib/mock";
const m = mockMetrics;              // <- never touches get()
```

So setting `USE_MOCK = false` changes nothing. Each screen has to be moved
onto `get()` one at a time. That is the actual task.

## The shapes already match

`/api/results` returns a strict superset of `mockMetrics` for every field the
scoreboard reads (`task`, `n_folds`, `models[].name/family/auroc/auroc_lo/
auroc_hi`, `primary_comparison`). The swap is mechanical, not a redesign.

## Two invented models must go

`lib/mock.ts` lists `quantum_svm_trained` (0.991) and `vqc` (0.958). **Neither
exists.** Both stages were cut. The mock also shows AUROCs around 0.98 where
the real arm A numbers are exactly 1.000.

Numbers that look plausible are worse than blank panels, because nobody
catches them. Delete both rows rather than leaving them to be noticed on
stage.

## Which screens have real data now

| Screen | Route | State |
|---|---|---|
| scoreboard | `/api/results?arm=A\|C` | real |
| markers | `/api/panel/{fold}?arm=A\|C` | real |
| quantum | `/api/quantum/{fold}?arm=A\|C` | real |
| dataset | `/api/dataset?arm=A\|C` | real |
| envelope | `/api/seal`, `/api/protocol` | real |
| threshold | `/api/predictions?arm=&model=` | real |
| predict | needs `calibration.json` | **empty state** |
| robustness | needs `robustness.json` | **empty state** |

Every route answers `{"ready": false, "needs": "<what to run>"}` when its
artifact is missing, so an empty state is a `ready === false` check, not a
try/catch.

## The arm switcher

`/api/arms` lists the arms that actually have results. Most routes take
`?arm=A` or `?arm=C`. Build the switcher off that list rather than hardcoding
two buttons — if an arm has not been scored it should not appear.

## One thing the seal screen must show honestly

`/api/seal` returns `published: false` while `seal.json` has an empty `url`.
The hash is real and reproducible, but it has not been posted anywhere public.
Show that state as "sealed, not yet published" — do not render it as a
published commitment until somebody fills the URL in.
