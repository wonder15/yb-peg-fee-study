#!/bin/bash
# Case 3J pipeline, stage 2 (validation, after tools/case3j_select.py wrote study/configs/c3j_val_*.toml):
# J with the real depeg + six placebos, A (if different), and case 1 at gas 0.3, all on the 20 validation hurdles;
# then hourly TRD for each (case 2 = c3b_val_flat at 0.60%, TRD already computed in stage 1).
# Log: .tools/logs/run_case3j_validation.log
set -euo pipefail
source "${YB_ROOT:?export YB_ROOT=<repo root> first}/env.sh"
cd "$YB_ROOT"
runs=""
for g in c3j_val_J c3j_val_A c3j_val_case1; do
  [ -f "study/configs/$g.toml" ] || continue
  runs="$runs $g"
  if grep -q RUN_OK "study/runs/$g.log" 2>/dev/null; then echo "$g already run"; continue; fi
  echo "$(date +%T) start $g"
  tools/run_case.sh "study/configs/$g.toml"
  grep -h '^real' "study/runs/$g.log"
done
cd "$YB_ROOT/curve-fx-sim/curve-fx-optimization"
echo "$(date +%T) start TRD"
uv run --no-sync python -B "$YB_ROOT/tools/trd_batch.py" $runs --workers 9
echo "$(date +%T) STAGE2_OK"
