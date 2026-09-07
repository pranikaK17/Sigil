# Egreen Quanta

Hybrid quantum-classical machine learning platform for early disease detection.
Smart India Hackathon 2026 · Problem SIH26139 · MedTech/BioTech/HealthTech.

> Research prototype. Not a diagnostic device. No clinical validation has been performed.

## The problem we are actually solving

Early detection means **screening** — looking at people who seem fine, most of
whom are fine. Screening fails for two reasons, and neither is "the model isn't
accurate enough":

- **The test costs too much to give everybody.**
- **The markers you pick fail on the *same* patients**, so you systematically
  miss the same kind of person — and you never find out, because those people
  don't come back until they're late.

In late-stage disease that barely matters: the signal is loud and everything
fires. In early disease the signal is weak and heterogeneous, so you depend on
whichever marker happens to catch *this* patient's presentation. Panel diversity
is not a nicety. It is the whole game.

## What it does — five links, one chain

| # | | |
|---|---|---|
| 1 | Screening needs a **cheap** test | **12 markers, not 20,531** — a panel a district hospital can run |
| 2 | A panel must not **fail together** | Quantum optimisation picks 12 whose errors are uncorrelated. ~10²⁰ combinations, and the objective is over pairs, so greedy search cannot do it. **Shared failure drops 3.4x** against a naive top-12 |
| 3 | Quantum similarity must be **affordable** | **One circuit evaluation per patient, not per pair** — 480x fewer than the textbook kernel |
| 4 | A screening tool must **know when to shut up** | Calibrated probabilities, and an explicit refusal to answer when the patient resembles nothing in training |
| 5 | None of it counts unless it is **trustworthy** | A protocol sealed before the results — which returned a **null**, reported as a null — leakage controls on every arm, and a demo provably identical to the measured pipeline |

Link 2 is the contribution: we pick medical markers the way you would build an
investment portfolio, so they do not all fail on the same patient.

**What we do not claim.** Quantum is not more accurate here — on the arm
carrying our comparison it ranks 3rd of 9, and we say so first. We have not run
on quantum hardware. And we do not claim to detect disease earlier than a
clinician: we ran that experiment, and on our data the signal was age. We report
it as a negative.

Full claims registry, with the evidence file behind every number:
**[docs/PITCH.md](docs/PITCH.md)**.

## Stack

- **ML** — Python 3.11, Qiskit, scikit-learn, D-Wave Ocean (`neal`), SHAP, CodeCarbon
- **Backend** — FastAPI, uvicorn
- **Frontend** — Next.js 15, TypeScript, Tailwind, Recharts

All free and open source. **Every quantum component runs in exact statevector
simulation.** A run on real quantum hardware was attempted and did not complete —
there was no IBM Quantum access token available — and
`artifacts/results/hardware.json` records that. The circuit object is
hardware-ready and unmodified, but we report no hardware figures.

## Quick start

```bash
python -m venv venv
venv\Scripts\activate            # Mac/Linux: source venv/bin/activate
pip install -r ml/requirements.txt -r backend/requirements.txt

# Terminal 1
uvicorn backend.app.main:app --reload --port 8000

# Terminal 2
cd frontend && npm install && npm run dev
```

Open http://localhost:3000

## Pipeline

```bash
python ml/src/make_folds.py       # must run first — everything depends on it
python ml/src/clean.py
python ml/src/screen.py
python ml/src/baselines.py
python ml/src/qubo_select.py
python ml/src/quantum_kernel.py
python ml/src/calibrate.py
python ml/src/significance.py
pytest ml/tests/ -v
```

## Documentation

See `CLAUDE.md` for the context index, and `docs/` for detail.

## Honest position

The published literature does not support a claim that quantum machine learning
outperforms classical machine learning on clinical data. We measure the difference
rather than assume it, and report the result whichever way it falls.
