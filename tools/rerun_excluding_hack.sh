#!/bin/bash
# Re-run every study configuration with the 2026-10-29 20:00 .. 10-30 08:00 UTC Binance-hack anomaly excluded
# (session.excluded_time_ranges in every study/configs/*.toml). The previous results, which include the anomaly, are
# kept in study/runs_incl_hack/ for comparison.
#   tools/rerun_excluding_hack.sh   (~6 min)  -> study/runs/*, *.metrics.txt, episode_ab.txt, figures/cases_0_1_2.png
set -euo pipefail
source "${YB_ROOT:?export YB_ROOT=<repo root> first}/env.sh"
R="$YB_ROOT/study/runs"
"$YB_ROOT/tools/reproduce_baselines.sh"
for c in control_case1_params_oracle_tape cf_case1_nodepeg cf_case2_nodepeg case2_repro_nofma; do
  "$YB_ROOT/tools/run_case.sh" "$YB_ROOT/study/configs/$c.toml"
done
cd "$YB_ROOT/curve-fx-sim/curve-fx-optimization"
uv run --no-sync python "$YB_ROOT/tools/show_metrics.py" "$R/case2_repro" "$R/case2_repro_nofma" > "$R/noise_floor.metrics.txt"
uv run --no-sync python "$YB_ROOT/tools/show_metrics.py" "$R/case1_first_propamm" "$R/control_case1_params_oracle_tape" \
  "$R/case2_repro" "$R/cf_case1_nodepeg" "$R/cf_case2_nodepeg" > "$R/counterfactual.metrics.txt"
uv run --no-sync python "$YB_ROOT/tools/episode_ab.py"
echo ALL_OK
