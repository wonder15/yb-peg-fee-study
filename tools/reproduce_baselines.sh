#!/bin/bash
# Reproduce cases 0, 1 and 2 end to end on the pinned stack: runs, full-trace replays, metrics table and the
# shared-timeline figure. Assumes tools/setup/01..04 have run. About 2 minutes on an M-series Mac.
#   tools/reproduce_baselines.sh   -> study/runs/*, study/runs/baselines.metrics.txt, study/figures/cases_0_1_2.png
set -euo pipefail
source "${YB_ROOT:?export YB_ROOT=<repo root> first}/env.sh"
cd "$YB_ROOT/study/configs"
for c in case0_pre_propamm case1_first_propamm case2_repro; do
  "$YB_ROOT/tools/run_case.sh" "$c.toml"
  "$YB_ROOT/tools/replay_case.sh" "$YB_ROOT/study/runs/$c"
done
R="$YB_ROOT/study/runs"
cd "$YB_ROOT/curve-fx-sim/curve-fx-optimization"
uv run --no-sync python "$YB_ROOT/tools/show_metrics.py" "$R/case0_pre_propamm" "$R/case1_first_propamm" "$R/case2_repro" \
  > "$R/baselines.metrics.txt"
uv run --no-sync python "$YB_ROOT/tools/plot_cases.py" "$YB_ROOT/study/figures/cases_0_1_2.png" \
  "case 0 pre-propAMM (native)=$R/case0_pre_propamm" \
  "case 1 first propAMM (vote 1508 + YB60)=$R/case1_first_propamm" \
  "case 2 current (vote 1525)=$R/case2_repro"
echo "metrics: $R/baselines.metrics.txt"
