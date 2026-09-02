"""
The import check. Run this after setup and any time something looks wrong.

    venv/bin/python scripts/check_env.py        (macOS / Linux)
    venv\\Scripts\\python scripts\\check_env.py   (Windows)

Prints one line per dependency and tells you what is missing. It does not
train anything and takes a couple of seconds.
"""

import importlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

PACKAGES = [
    ("numpy", "arrays"),
    ("pandas", "reading the CSVs"),
    ("sklearn", "classical models and folds"),
    ("scipy", "statistics"),
    ("matplotlib", "plots"),
    ("pennylane", "quantum circuits"),
    ("neal", "the QUBO solver (comes with dwave-ocean-sdk)"),
    ("shap", "explanations"),
    ("yaml", "reading the sealed protocol"),
    ("pytest", "the leakage test"),
    ("fastapi", "the backend"),
]

OPTIONAL = [("codecarbon", "energy accounting")]

FILES = [
    ("data/raw/data.csv", "python ml/src/fetch_data.py"),
    ("data/raw/labels.csv", "python ml/src/fetch_data.py"),
    ("artifacts/folds/fold_manifest.json", "python ml/src/make_folds.py"),
    ("commitment/protocol.yaml", "already in the repo"),
]


def main() -> None:
    print(f"Python {sys.version.split()[0]}")
    if sys.version_info[:2] not in {(3, 11), (3, 12)}:
        print("  WARNING: we pin versions for Python 3.11/3.12. Others may not install.")

    missing = []
    print("\nPackages")
    for name, why in PACKAGES:
        try:
            module = importlib.import_module(name)
            version = getattr(module, "__version__", "")
            print(f"  ok    {name:<12} {version:<10} {why}")
        except Exception as exc:
            missing.append(name)
            print(f"  MISS  {name:<12} {'':<10} {why}  ({type(exc).__name__})")

    for name, why in OPTIONAL:
        try:
            importlib.import_module(name)
            print(f"  ok    {name:<12} {'':<10} {why} (optional)")
        except Exception:
            print(f"  --    {name:<12} {'':<10} {why} (optional, fine to skip)")

    print("\nFiles")
    absent = []
    for rel_path, how in FILES:
        if (ROOT / rel_path).exists():
            print(f"  ok    {rel_path}")
        else:
            absent.append(rel_path)
            print(f"  MISS  {rel_path}   -> get it with: {how}")

    print()
    if missing:
        print("NOT READY: install the missing packages:")
        print("  venv/bin/python -m pip install -r ml/requirements.txt -r backend/requirements.txt")
        raise SystemExit(1)
    if absent:
        print("Packages fine. Some files are not generated yet (see above) -- that is")
        print("expected before Day 1 finishes.")
        raise SystemExit(0)
    print("OK: environment ready. Everything installed, every Day 1 file present.")


if __name__ == "__main__":
    main()
