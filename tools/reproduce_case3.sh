#!/bin/bash
# Reproduce phase 1 (peg-aware driver, Nov 21 separation) and case 3 end to end: build the case 3 evaluator, write
# every config, run every grid (about 900 full-window runs, 6 workers, ~8 min on an M-series Mac), replay the trace
# the regime analysis needs, then tables and figure. Assumes tools/setup/01..04 and tools/rerun_excluding_hack.sh ran.
#   tools/reproduce_case3.sh -> study/runs/{case3,case3_ext,flat_control,stuck_scan}.txt, study/figures/case3_results.png
set -euo pipefail
source "${YB_ROOT:?export YB_ROOT=<repo root> first}/env.sh"
cd "$YB_ROOT"
study/policies/build_case3.sh
/usr/bin/python3 -B -I tools/make_phase_configs.py > study/runs/phase_configs.diff.txt
for c in case3_k0_identity p1_case2_driver_crvusd nov21_policy1508_yb_current nov21_policy1525_yb_prop60 \
         nov21_policy1508aware_yb_current \
         g3_peg_aware_k_x_base g3_peg_unaware_base g3_driver_crvusd_base \
         r3_peg_aware_k_x_base r3_peg_unaware_base r3_driver_crvusd_base r3_peg_aware_k_ext \
         r3_flat_base_fine r3_flat_matched r3_trade_cost \
         noise_case1_first_propamm noise_control_case1_params_oracle_tape noise_case2_repro \
         noise_nov21_policy1508_yb_current noise_nov21_policy1525_yb_prop60 noise_nov21_policy1508aware_yb_current; do
  echo "$(date +%T) $c"
  tools/run_case.sh "study/configs/$c.toml"
done
OPT="$YB_ROOT/curve-fx-sim/curve-fx-optimization"
cd "$OPT"
# Full traces for the regime analysis: case 3 best cell (ordinal 16 = base 0.60%, peg_k -2, hurdle 1.5 bp)
R="$YB_ROOT/study/runs/g3_peg_aware_k_x_base"
uv run --no-sync fxopt shiftclick "$R" --ordinal 16 --trace-interval 25 --output "$R/trace16" > "$R.replay16.log" 2>&1
# Fork example: flat 0.55% at hurdles 1.75 / 2.0 bp (ordinals 18 / 19)
R="$YB_ROOT/study/runs/r3_flat_base_fine"
for o in 18 19; do
  uv run --no-sync fxopt shiftclick "$R" --ordinal $o --trace-interval 25 --output "$R/trace$o" > "$R.replay$o.log" 2>&1
done
uv run --no-sync python "$YB_ROOT/tools/fork_point.py" "$R/trace18" "$R/trace19" > "$YB_ROOT/study/runs/fork_flat055.txt"
uv run --no-sync python "$YB_ROOT/tools/show_metrics.py" "$YB_ROOT/study/runs/case2_repro" \
  "$YB_ROOT/study/runs/case3_k0_identity" "$YB_ROOT/study/runs/p1_case2_driver_crvusd" \
  "$YB_ROOT/study/runs/case1_first_propamm" "$YB_ROOT/study/runs/nov21_policy1508_yb_current" \
  "$YB_ROOT/study/runs/nov21_policy1525_yb_prop60" > "$YB_ROOT/study/runs/phase1.metrics.txt"
for a in analyze_case3 analyze_case3_ext analyze_flat_control stuck_scan; do
  uv run --no-sync python "$YB_ROOT/tools/$a.py" > /dev/null
done
uv run --no-sync python "$YB_ROOT/tools/plot_case3.py"
echo CASE3_OK
