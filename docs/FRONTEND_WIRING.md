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

---

# Screens 9 and 10 — now buildable

Both were optional while their artifacts did not exist. Nothing is cut any
more, and the stages that back them are built, so here is what each reads.

## Screen 9 — `/trial`

The pre-registered-endpoint story: what we committed to before seeing results,
then what we got, in the committed order.

| Panel | Route | Field |
|---|---|---|
| The sealed protocol, verbatim | `/api/protocol` | `text` |
| Hash, date, published state | `/api/seal` | `hash`, `published` |
| Primary endpoint result | `/api/verdict?arm=` | `primary_comparison` |
| Secondary, clearly marked | `/api/verdict?arm=` | `substitute_comparison` |
| The ranking caveat | `/api/verdict?arm=` | `best_classical_context` |

The order matters and is the whole point of the screen: protocol first, result
second. If `primary_comparison.computed` is `false`, say so plainly on the
screen — that is a declared deviation, not an error state to hide.

`best_classical_context.beats_quantum` being `true` must be rendered. It is the
honest reading and a judge will ask.

## Screen 10 — `/sensitivity`

Four buttons, each re-displaying the primary endpoint under a stress condition.
All four read `/api/robustness`.

| Button | Field | What it shows |
|---|---|---|
| Shuffle the labels | `label_permutation` | AUROC must collapse to ~0.5 |
| Add noise | `noise_stress.curve` | retention at 5 / 10 / 20% |
| Change prevalence | `prevalence_sweep.sweep` | PPV falling as prevalence drops |
| Drop a marker | `marker_dropout.per_marker` | which markers carry the panel |

The permutation panel is the most valuable thing on either screen. Render
`collapsed_to_chance` as a pass/fail badge, not a number in a table.

## Two more routes now live

- `/api/calibration` — reliability curves and the sealed risk tiers, for the
  predict screen. Read `ece_before` and `ece_after` per model.
- `/api/train?arm=` — **server-sent events**, not JSON. Consume with
  `EventSource`, not `fetch`. Every event carries `demo: true`, and the final
  event carries `live_auroc` beside `cached_auroc`. Render both. A reduced demo
  run must never be presented as the reported figure.
