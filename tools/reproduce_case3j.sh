#!/bin/bash
# Reproduce case 3J end to end (~2.5 h on an M-series Mac): discovery grid + hourly TRD on every run, pre-registered
# selection, validation (J + placebos, A, case 1), the post-hoc knee M, tables and both figures.
# Assumes tools/reproduce_case3b.sh ran (c3b_disc_flat, c3b_val_flat, c3b_val_top4 and the signal files).
# On-chain TRD check: SSL_CERT_FILE=/etc/ssl/cert.pem uv run --no-sync python ../../tools/onchain_trd.py
set -euo pipefail
source "${YB_ROOT:?export YB_ROOT=<repo root> first}/env.sh"
cd "$YB_ROOT"
tools/run_case3j.sh
OPT="$YB_ROOT/curve-fx-sim/curve-fx-optimization"
(cd "$OPT" && uv run --no-sync python -B "$YB_ROOT/tools/case3j_select.py" > /dev/null)
tools/run_case3j_validation.sh
/usr/bin/python3 -B -I -c "import sys; sys.path.insert(0, 'tools'); from make_case3j_configs import validation; \
validation({'M': [0.00575, -4.0, 0.005]})" > /dev/null
tools/run_case.sh study/configs/c3j_val_M.toml
cd "$OPT"
uv run --no-sync python -B "$YB_ROOT/tools/trd_batch.py" c3j_val_M c3b_val_top4 case0_pre_propamm --workers 9
for a in case3j_report case3j_extra case3j_middle schedule_occupancy trd_sim_vs_chain trd_case0_vs_chain \
         plot_case3j_heatmap plot_case3j_timeseries; do
  uv run --no-sync python -B "$YB_ROOT/tools/$a.py" > /dev/null
done
echo CASE3J_OK
