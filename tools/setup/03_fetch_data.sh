#!/bin/bash
# Step 3: fetch only the WETH Git-LFS inputs (+ the 35 MB published clean-live grid) and rebuild the finalist inputs.
# git-lfs is configured in the repository's own .git/config only (no `git lfs install` globally).
# Log: .tools/logs/03_fetch_data.log
set -euo pipefail
source "${YB_ROOT:?export YB_ROOT=<repo root> first}/env.sh"
exec > "$YB_TOOLS/logs/03_fetch_data.log" 2>&1
echo "start $(date)"
OPT="$YB_ROOT/curve-fx-sim/curve-fx-optimization"
cd "$OPT"
git lfs install --local --skip-smudge          # writes filter config to .git/config of this repo only
git config --local lfs.storage "$OPT/.git/lfs"
INCLUDE="data/market/pyth/ethusd/reports-20250324-20261001.npz"
INCLUDE+=",data/market/pyth/ethusd-20261109/tail-20261001-20261109.npz"
INCLUDE+=",data/market/primitives-d25-20250324-20261109/eth-usdc.npz"
INCLUDE+=",data/market/primitives-d25-20250324-20261109/crvusd.npz"
INCLUDE+=",runs/clean-live-2x2-ema-relax-128x128-65536-20261019/results.npz"
INCLUDE+=",runs/clean-live-2x2-ema-relax-128x128-65536-20261019/heatmap.png"
git lfs pull --include="$INCLUDE"
echo "--- pulled:"; git lfs ls-files --size | grep -E 'ethusd|eth-usdc|crvusd|clean-live' || true
du -sh .git/lfs
echo "done $(date)"
echo STEP3_OK
