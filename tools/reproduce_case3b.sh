#!/bin/bash
# Reproduce case 3b end to end (~75 min on an M-series Mac, 8 workers): build, signals, discovery, selection,
# validation, gas/settle/late-start checks, tables and figure. Assumes tools/setup/01..04 and
# tools/rerun_excluding_hack.sh ran. On-chain inputs: tools/onchain_gas.py, onchain_basefee.py, onchain_reality_check.py.
set -euo pipefail
source "${YB_ROOT:?export YB_ROOT=<repo root> first}/env.sh"
cd "$YB_ROOT"
study/policies/build_case3b.sh
OPT="$YB_ROOT/curve-fx-sim/curve-fx-optimization"
(cd "$OPT" && uv run --no-sync python "$YB_ROOT/tools/make_signals.py" && uv run --no-sync python "$YB_ROOT/tools/make_signals_late.py")
tools/run_case3b_discovery.sh
(cd "$OPT" && uv run --no-sync python "$YB_ROOT/tools/case3b_select.py" > /dev/null)
tools/run_case3b_validation.sh
/usr/bin/python3 -B -I tools/case3b_gas.py write
/usr/bin/python3 -B -I tools/case3b_settle.py write
/usr/bin/python3 -B -I tools/case3b_late.py write
for c in c3b_identity c3b_identity_sig c3b_gas_ref c3b_gas_cell1 c3b_gas_cell4 c3b_settle_ref c3b_settle_cell1 \
         c3b_settle_cell4 c3b_late_cell4 c3b_late_cell1; do
  tools/run_case.sh "study/configs/$c.toml"
done
cd "$OPT"
for a in case3b_validate case3b_decomp case3b_extra case3b_pairs volume_vs_depeg; do
  uv run --no-sync python "$YB_ROOT/tools/$a.py" > /dev/null
done
uv run --no-sync python "$YB_ROOT/tools/case3b_gas.py" report > /dev/null
uv run --no-sync python "$YB_ROOT/tools/case3b_settle.py" report > /dev/null
uv run --no-sync python "$YB_ROOT/tools/case3b_late.py" report > /dev/null
uv run --no-sync python "$YB_ROOT/tools/plot_case3b.py"
echo CASE3B_OK
