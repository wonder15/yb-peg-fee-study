#!/bin/bash
# Noise-floor check: build a second report_lean evaluator with -ffp-contract=off (no fused multiply-add), so the same
# config can be run under two equally valid floating-point roundings. The gap between them is the trajectory noise floor.
# Log: .tools/logs/05_build_fpcontract_off.log
set -euo pipefail
source "${YB_ROOT:?export YB_ROOT=<repo root> first}/env.sh"
exec > "$YB_TOOLS/logs/05_build_fpcontract_off.log" 2>&1
SIM="$YB_ROOT/curve-fx-sim"; TC="$SIM/twocrypto-cpp"; H="$SIM/curve-fx-arb-harness"
cmake -S "$H" -B "$H/build/report-lean-nofma" -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_C_COMPILER="$CC" -DCMAKE_CXX_COMPILER="$CXX" -DCMAKE_CXX_FLAGS="-ffp-contract=off" \
  -DCMAKE_FIND_USE_PACKAGE_REGISTRY=OFF -DCMAKE_IGNORE_PREFIX_PATH="/opt/homebrew;/usr/local" \
  -DCURVE_FX_NATIVE_TUNING=OFF -DCURVE_FX_ENABLE_IPO=OFF \
  -DCMAKE_PREFIX_PATH="$TC/_install;$YB_TOOLS/boost;$YB_TOOLS/minizip" \
  -DMINIZIP_INCLUDE_DIR="$YB_TOOLS/minizip/include" -DMINIZIP_LIBRARY="$YB_TOOLS/minizip/lib/libminizip.a" \
  -DCMAKE_EXE_LINKER_FLAGS="-lz" \
  -DPOLICY_ID=report_lean -DPOLICY_HEADER_PATH="$TC/include/pools/twocrypto_fx/policies/report_lean.hpp"
cmake --build "$H/build/report-lean-nofma" --target arb_evaluator_f64 --parallel
echo BUILD5_OK
