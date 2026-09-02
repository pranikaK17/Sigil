# Egreen Quanta

Hybrid quantum-classical machine learning platform for early disease detection.
Smart India Hackathon 2026 · Problem SIH26139 · MedTech/BioTech/HealthTech.

> Research prototype. Not a diagnostic device. No clinical validation has been performed.

## What it does

Takes a biomedical dataset with thousands of measurements per patient and:

1. Cleans and standardises it, fitting all parameters on training data only
2. Selects a panel of 12 markers using quantum optimisation (QUBO)
3. Classifies patients using a quantum kernel and a variational quantum classifier
4. Produces calibrated probabilities sorted into risk tiers
5. Explains each prediction at the individual-marker level
6. Abstains when evidence is insufficient, with a measured coverage guarantee
7. Benchmarks against classical baselines with confidence intervals and significance testing

The evaluation protocol is cryptographically committed before any experiment runs.

## Stack

- **ML** — Python 3.11, PennyLane, scikit-learn, D-Wave Ocean (`neal`), SHAP, CodeCarbon
- **Backend** — FastAPI, uvicorn
- **Frontend** — Next.js 15, TypeScript, Tailwind, Recharts

All free and open source. Quantum components run on simulators; one validation run uses IBM Quantum's free tier.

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
