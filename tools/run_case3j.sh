#!/bin/bash
# Case 3J pipeline, stage 1 (discovery): the 126-cell schedule grid x 20 discovery hurdles (2,520 runs, gas 0.3), then
# hourly TRD for every discovery run and for the existing case 3b flat grids and validation reference.
# Stage 2 (after tools/case3j_select.py): tools/run_case3j_validation.sh.  Log: .tools/logs/run_case3j.log
set -euo pipefail
source "${YB_ROOT:?export YB_ROOT=<repo root> first}/env.sh"
cd "$YB_ROOT"
/usr/bin/python3 -B -I tools/make_case3j_configs.py
echo "$(date +%T) start c3j_disc_sched"
tools/run_case.sh study/configs/c3j_disc_sched.toml
grep -h '^real' study/runs/c3j_disc_sched.log
cd "$YB_ROOT/curve-fx-sim/curve-fx-optimization"
echo "$(date +%T) start TRD"
uv run --no-sync python -B "$YB_ROOT/tools/trd_batch.py" c3b_disc_flat c3j_disc_sched c3b_val_flat --workers 9
echo "$(date +%T) STAGE1_OK"
