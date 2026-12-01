#!/bin/bash
# Run one study config (a single-candidate fxopt TOML) locally and log it.
#   tools/run_case.sh study/configs/case2.toml [run-name]
# Output: study/runs/<name>/{run.json,results.npz}; log: study/runs/<name>.log
set -euo pipefail
source "${YB_ROOT:?export YB_ROOT=<repo root> first}/env.sh"
cfg=$(cd "$(dirname "$1")" && pwd)/$(basename "$1")
name=${2:-$(basename "$1" .toml)}
out="$YB_ROOT/study/runs/$name"
mkdir -p "$YB_ROOT/study/runs"
cd "$YB_ROOT/curve-fx-sim/curve-fx-optimization"
{
  echo "start $(date)  config=$cfg"
  /usr/bin/time -p uv run --no-sync fxopt run "$cfg" --output "$out" --overwrite
  echo "done $(date)"
  echo RUN_OK
} > "$YB_ROOT/study/runs/$name.log" 2>&1
