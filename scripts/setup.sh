#!/usr/bin/env bash
# One-command setup for Egreen Quanta. Run from the repo root:
#
#     bash scripts/setup.sh
#
# Creates venv/, installs the ML and backend dependencies, and runs the
# import check. Safe to run twice.

set -euo pipefail
cd "$(dirname "$0")/.."

PY=""
for candidate in python3.12 python3.11; do
  if command -v "$candidate" >/dev/null 2>&1; then PY="$candidate"; break; fi
done
if [ -z "$PY" ]; then
  echo "ERROR: need Python 3.11 or 3.12 (3.13+ has no wheels for our pinned versions)."
  echo "       macOS:   brew install python@3.12"
  echo "       Windows: install 3.12 from python.org, tick 'Add Python to PATH'"
  exit 1
fi
echo "Using $PY ($($PY -V))"

if [ ! -d venv ]; then
  echo "Creating venv/ ..."
  "$PY" -m venv venv
fi

if [ -x venv/bin/python ]; then VPY=venv/bin/python; else VPY=venv/Scripts/python.exe; fi

echo "Installing dependencies (a few minutes the first time) ..."
"$VPY" -m pip install --quiet --upgrade pip
"$VPY" -m pip install --quiet -r ml/requirements.txt
"$VPY" -m pip install --quiet -r backend/requirements.txt

echo
"$VPY" scripts/check_env.py
