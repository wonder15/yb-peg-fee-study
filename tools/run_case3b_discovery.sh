#!/bin/bash
# Case 3b discovery: 98 cells x 20 hurdles = 1,960 full-window runs at 0.3 crvUSD gas per swap, 8 workers.
# Design: tools/make_case3b_configs.py. Log: .tools/logs/run_case3b_discovery.log
set -euo pipefail
source "${YB_ROOT:?export YB_ROOT=<repo root> first}/env.sh"
cd "$YB_ROOT"
/usr/bin/python3 -B -I tools/make_case3b_configs.py > study/runs/c3b_configs.diff.txt
for g in c3b_disc_flat c3b_disc_drv c3b_disc_lin c3b_disc_knee; do
  echo "$(date +%T) start $g"
  tools/run_case.sh "study/configs/$g.toml"
  grep -h '^real' "study/runs/$g.log"
done
echo ALL_OK
