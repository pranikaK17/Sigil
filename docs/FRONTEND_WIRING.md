# Frontend ↔ backend wiring

**Status: done (2026-09-06).** This file described the task of moving the
screens off mock data. That work has landed, so it now describes how the wiring
actually works. There is no `USE_MOCK` flag and no `lib/mock.ts` — both were
deleted.

## Start both halves

```
cd backend && ../venv/bin/python -m uvicorn app.main:app --reload --port 8000
curl localhost:8000/api/health     # {"status":"ok"}
curl localhost:8000/api/arms       # which arms have results on disk

cd frontend && npm run dev         # http://localhost:3000
```

The frontend reads `NEXT_PUBLIC_API`, defaulting to `http://localhost:8000`.
If the API is down, every screen says so plainly and prints the uvicorn
command — it does not fall back to anything.

## The three states every screen handles

`lib/api.ts` returns a `Loaded<T>` union, and `components/State.tsx` renders
it. This is the mechanism behind CLAUDE.md rule 5:

| State | When | What the user sees |
|---|---|---|
| `ready` | route returned data | the real numbers |
| `not-ready` | route returned `{"ready": false}` | "Not computed yet" plus the command that would produce it |
| `error` | API unreachable or non-2xx | the failure and how to fix it |

There is no fourth state and no fallback value. A stage that has not run
cannot render a number, because there is no number in the process to render.

Use `<Resolve call={...}>{(data) => ...}</Resolve>` rather than unwrapping by
hand, so a new screen cannot accidentally skip the empty state.

## Fetching

`lib/useApi.ts` wraps `fetchApi` in a hook that refetches whenever its params
change and aborts the in-flight request when they do. Every screen is a client
component for this reason: the arm switcher, fold picker and model selector all
drive live refetches.

```tsx
const { arm } = useArm();                       // global arm switcher
const metrics = useApi<Metrics>("/results", { arm });
```

`lib/arm.tsx` holds the selected arm and follows the backend's `default` rather
than assuming arm A exists on disk. `lib/types.ts` mirrors the payloads in
`backend/app/main.py` — if you change a route's shape, change the type in the
same commit.

## Gotchas found while wiring it

- **Artifact keys are JSON floats.** `bandwidth.json` is keyed `"1.0"`, and
  JS `String(1.0)` produces `"1"`, so a direct lookup silently misses. Match
  numerically. This bit the bandwidth sweep and would bite any similar table.
- **Non-finite floats break serialisation.** `abstain.py` writes `-inf`;
  `artifacts.py` now maps non-finite floats to `null` at the read boundary.
  `null` renders as a dash, which is true — do not substitute a number.
- **Arm-scoped artifacts.** `robustness.json`, `abstention.json`,
  `scaling.json` and `vqc.json` store a list of arms. The routes slice out the
  requested arm and return `ready: false` if that arm was not run, rather than
  showing another arm's numbers under the wrong label.
