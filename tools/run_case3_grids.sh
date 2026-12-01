#!/bin/bash
# Phase 1b + case 3: the Nov 21 peg-control corner, every case 3 grid and the path-noise sweeps (about 90 full-window
# runs, 6 workers). Configs come from tools/make_phase_configs.py. Each grid goes to study/runs/<name>/;
# log: .tools/logs/run_case3_grids.log
set -euo pipefail
source "${YB_ROOT:?export YB_ROOT=<repo root> first}/env.sh"
cd "$YB_ROOT"
/usr/bin/python3 -B -I tools/make_phase_configs.py > /dev/null
tools/run_case.sh study/configs/nov21_policy1508aware_yb_current.toml
for g in g3_peg_aware_k_x_base g3_peg_unaware_base g3_driver_crvusd_base \
         noise_case1_first_propamm noise_control_case1_params_oracle_tape noise_case2_repro \
         noise_nov21_policy1508_yb_current noise_nov21_policy1525_yb_prop60 noise_nov21_policy1508aware_yb_current; do
  echo "$(date +%T) start $g"
  tools/run_case.sh "study/configs/$g.toml"
  grep -h '^real' "study/runs/$g.log"
done
echo ALL_OK
