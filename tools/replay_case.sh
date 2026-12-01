#!/bin/bash
# Full-trace replay of a completed single-candidate run (fxopt shiftclick: scalar cursor, whole history, active_2l x3),
# exactly as yb-llamalend/run.sh does it.
#   tools/replay_case.sh study/runs/<name> [trace_interval=25]
# Output: <run>/trace/{shiftclick.json,trace files}; log: <run>.replay.log
set -euo pipefail
source "${YB_ROOT:?export YB_ROOT=<repo root> first}/env.sh"
run=$(cd "$1" && pwd)
interval=${2:-25}
cd "$YB_ROOT/curve-fx-sim/curve-fx-optimization"
{
  echo "start $(date)  run=$run interval=$interval"
  /usr/bin/time -p uv run --no-sync fxopt shiftclick "$run" --ordinal 0 --trace-interval "$interval" --output "$run/trace"
  echo "done $(date)"
  echo REPLAY_OK
} > "$run.replay.log" 2>&1
