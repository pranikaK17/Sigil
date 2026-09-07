#!/usr/bin/env bash
# One command to put the platform on screen. Run from anywhere:
#
#     bash scripts/demo.sh
#
# Starts the API and the frontend, waits until BOTH answer, pre-warms the
# inference worker, and prints the URL to open. Ctrl-C stops both.
#
# WHY THIS EXISTS. On demo day the two-terminal dance -- uvicorn in one, npm in
# the other, in the right directories, with the venv active -- is a thing that
# can go wrong in front of judges, and it has no upside. It is also the moment
# someone clicks the clinic before the worker has loaded and watches a
# two-second spinner.
#
# The script is deliberately boring: no build step, no install, no migrations.
# Run `bash scripts/setup.sh` and `cd frontend && npm install` first, once.

set -euo pipefail
cd "$(dirname "$0")/.."
ROOT="$PWD"

API_PORT="${API_PORT:-8000}"
WEB_PORT="${WEB_PORT:-3000}"
LOGS="$ROOT/data/uploads/demo-logs"
mkdir -p "$LOGS"

if [ -x venv/bin/python ]; then VPY="$ROOT/venv/bin/python"
elif [ -x venv/Scripts/python.exe ]; then VPY="$ROOT/venv/Scripts/python.exe"
else
  echo "ERROR: no venv/. Run: bash scripts/setup.sh"
  exit 1
fi

if [ ! -d frontend/node_modules ]; then
  echo "ERROR: frontend/node_modules is missing. Run: cd frontend && npm install"
  exit 1
fi

# Everything below runs from stored artifacts. Say so, so nobody waits for a
# training run that is not going to happen.
if [ ! -f artifacts/inference/bundle.json ]; then
  echo "NOTE: artifacts/inference/ is not built, so /clinic will show its"
  echo "      'not computed yet' state. Everything else still runs."
  echo "      Build it with: $VPY ml/src/export_inference.py"
  echo
fi

# A port that is already taken is the trap this script exists to avoid. Without
# this check uvicorn fails to bind, exits, and the readiness poll below happily
# succeeds against the OLD server -- so the banner says "up" while nothing this
# script started is running, and Ctrl-C stops nothing. Caught doing exactly
# that on 2026-09-06.
port_in_use() { lsof -nP -iTCP:"$1" -sTCP:LISTEN >/dev/null 2>&1; }

for p in "$API_PORT" "$WEB_PORT"; do
  if port_in_use "$p"; then
    echo "ERROR: port $p is already in use, so this script cannot start its own"
    echo "       server there -- and would then report a stale one as ready."
    echo
    lsof -nP -iTCP:"$p" -sTCP:LISTEN
    echo
    echo "       Stop it, or re-run with a free port:"
    echo "         API_PORT=8001 WEB_PORT=3001 bash scripts/demo.sh"
    exit 1
  fi
done

PIDS=()
cleanup() {
  echo
  echo "Stopping ..."
  for pid in "${PIDS[@]:-}"; do kill "$pid" 2>/dev/null || true; done
  wait 2>/dev/null || true
}
trap cleanup EXIT INT TERM

echo "Starting API on :$API_PORT  (log: $LOGS/api.log)"
"$VPY" -m uvicorn app.main:app --port "$API_PORT" --app-dir backend \
  >"$LOGS/api.log" 2>&1 &
PIDS+=($!)

echo "Starting web on :$WEB_PORT  (log: $LOGS/web.log)"
( cd frontend && npm run dev -- --port "$WEB_PORT" ) >"$LOGS/web.log" 2>&1 &
PIDS+=($!)

wait_for() {  # url, label, tries
  local i=0
  until curl -sf "$1" >/dev/null 2>&1; do
    i=$((i + 1))
    if [ "$i" -gt "$3" ]; then
      echo "ERROR: $2 did not come up. Last lines of its log:"
      tail -20 "$LOGS/$4"
      exit 1
    fi
    sleep 1
  done
  echo "  $2 ready after ${i}s"
}

wait_for "http://127.0.0.1:$API_PORT/api/health" "API" 60 api.log
wait_for "http://127.0.0.1:$WEB_PORT/" "web" 90 web.log

# The API pre-warms the inference worker on startup, in a thread. Poll until it
# reports warm so the FIRST click of the demo is the fast one -- but never
# block on it: a cold worker only means the first prediction takes the
# fallback path, and the screen says so.
printf "  pre-warming the inference worker "
for _ in $(seq 1 90); do
  if curl -sf "http://127.0.0.1:$API_PORT/api/live/status" 2>/dev/null \
     | grep -q '"warm": *true'; then
    echo "-- warm"
    break
  fi
  printf "."
  sleep 1
done
echo

cat <<BANNER

  Egreen Quanta is up.

    Open      http://localhost:$WEB_PORT/
    Demo path /screening  ->  worklist, patient, the Reveal
    API       http://127.0.0.1:$API_PORT/api/health

  Everything on /screening reads one stored file. No network, no compute.
  Ctrl-C stops both processes.

BANNER

wait
