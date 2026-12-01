#!/bin/bash
# Case 3b validation: 20 hurdles never used in discovery. Flat grid (7 cells), driver arm, and the 5 selected cells x
# (real depeg + 6 placebo signals) = 860 full-window runs at gas 0.3 crvUSD/swap, 8 workers.
# Configs: tools/case3b_select.py. Log: .tools/logs/run_case3b_validation.log
set -euo pipefail
source "${YB_ROOT:?export YB_ROOT=<repo root> first}/env.sh"
cd "$YB_ROOT"
for g in c3b_val_flat c3b_val_drv c3b_val_top1 c3b_val_top2 c3b_val_top3 c3b_val_top4 c3b_val_top5; do
  echo "$(date +%T) start $g"
  tools/run_case.sh "study/configs/$g.toml"
  grep -h '^real' "study/runs/$g.log"
done
echo ALL_OK
