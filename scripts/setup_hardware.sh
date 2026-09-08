#!/usr/bin/env bash
# Builds venv-hw/ -- the side environment for IBM Quantum hardware runs only.
#
#   bash scripts/setup_hardware.sh
#
# WHY A SECOND VENV. qiskit-ibm-runtime needs a newer Qiskit than the pipeline
# is pinned to (1.2.4). Installing it into venv/ would silently change the
# simulator that produced every number in artifacts/. This keeps them apart:
# venv/ measures, venv-hw/ talks to hardware.
set -euo pipefail
cd "$(dirname "$0")/.."

python3 -m venv venv-hw
venv-hw/bin/pip install --quiet --upgrade pip
venv-hw/bin/pip install --quiet "qiskit-ibm-runtime==0.49.0" "numpy<2" scikit-learn

echo "OK: venv-hw ready."
venv-hw/bin/pip list | grep -i qiskit
echo
echo "Next:"
echo "  export QISKIT_IBM_TOKEN=\"your-api-key\"    # from https://quantum.cloud.ibm.com"
echo "  venv-hw/bin/python ml/src/hardware_run_ptbxl.py"
