#!/bin/bash
# Build the case 3b evaluator (study/policies/report_lean_peg2.hpp) with the same toolchain and flags as
# tools/setup/04_build_sim.sh. The team repos' sources are untouched; the build directory sits under the harness'
# build/ alongside report-lean and native. Log: .tools/logs/build_case3b.log
set -euo pipefail
source "${YB_ROOT:?export YB_ROOT=<repo root> first}/env.sh"
exec > "$YB_TOOLS/logs/build_case3b.log" 2>&1
echo "start $(date)"
SIM="$YB_ROOT/curve-fx-sim"; TC="$SIM/twocrypto-cpp"; H="$SIM/curve-fx-arb-harness"
cmake -S "$H" -B "$H/build/report-lean-peg2" -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_C_COMPILER="$CC" -DCMAKE_CXX_COMPILER="$CXX" \
  -DCMAKE_FIND_USE_PACKAGE_REGISTRY=OFF -DCMAKE_EXPORT_NO_PACKAGE_REGISTRY=ON \
  -DCMAKE_IGNORE_PREFIX_PATH="/opt/homebrew;/usr/local" \
  -DBoost_ROOT="$YB_TOOLS/boost" -DBoost_DIR="$YB_TOOLS/boost/lib/cmake/Boost-1.92.0" \
  -DCURVE_FX_NATIVE_TUNING=OFF -DCURVE_FX_ENABLE_IPO=OFF \
  -DCMAKE_PREFIX_PATH="$TC/_install;$YB_TOOLS/boost;$YB_TOOLS/minizip" \
  -DMINIZIP_INCLUDE_DIR="$YB_TOOLS/minizip/include" -DMINIZIP_LIBRARY="$YB_TOOLS/minizip/lib/libminizip.a" \
  -DCMAKE_EXE_LINKER_FLAGS="-lz" \
  -DPOLICY_ID=report_lean_peg2 -DPOLICY_HEADER_PATH="$YB_ROOT/study/policies/report_lean_peg2.hpp"
cmake --build "$H/build/report-lean-peg2" --target arb_evaluator_f64 --parallel
echo "built $H/build/report-lean-peg2/arb_evaluator_f64"
echo "done $(date)"
echo BUILD_OK
