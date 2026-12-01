#!/bin/bash
# Step 4: build twocrypto-cpp (install into its local _install), the report_lean evaluator, the fxopt Python env,
# and rebuild/verify the WETH finalist inputs. Writes only under $YB_ROOT. Log: .tools/logs/04_build_sim.log
set -euo pipefail
source "${YB_ROOT:?export YB_ROOT=<repo root> first}/env.sh"
exec > "$YB_TOOLS/logs/04_build_sim.log" 2>&1
echo "start $(date)"
SIM="$YB_ROOT/curve-fx-sim"; TC="$SIM/twocrypto-cpp"; H="$SIM/curve-fx-arb-harness"; OPT="$SIM/curve-fx-optimization"
COMMON=(-G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_COMPILER="$CC" -DCMAKE_CXX_COMPILER="$CXX"
        -DCMAKE_FIND_USE_PACKAGE_REGISTRY=OFF -DCMAKE_EXPORT_NO_PACKAGE_REGISTRY=ON
        -DCMAKE_IGNORE_PREFIX_PATH="/opt/homebrew;/usr/local"
        -DBoost_ROOT="$YB_TOOLS/boost" -DBoost_DIR="$YB_TOOLS/boost/lib/cmake/Boost-1.92.0")

cmake -S "$TC" -B "$TC/build/release" "${COMMON[@]}" -DCMAKE_INSTALL_PREFIX="$TC/_install" \
  -DTWOCRYPTO_POOL_BUILD_TESTS=OFF -DTWOCRYPTO_POOL_BUILD_BENCHMARKS=OFF
cmake --build "$TC/build/release" --target install

build_eval() {  # build-dir-name policy-id header
  cmake -S "$H" -B "$H/build/$1" "${COMMON[@]}" -DCURVE_FX_NATIVE_TUNING=OFF -DCURVE_FX_ENABLE_IPO=OFF \
    -DCMAKE_PREFIX_PATH="$TC/_install;$YB_TOOLS/boost;$YB_TOOLS/minizip" \
    -DMINIZIP_INCLUDE_DIR="$YB_TOOLS/minizip/include" -DMINIZIP_LIBRARY="$YB_TOOLS/minizip/lib/libminizip.a" \
    -DCMAKE_EXE_LINKER_FLAGS="-lz" \
    -DPOLICY_ID="$2" -DPOLICY_HEADER_PATH="$3"
  cmake --build "$H/build/$1" --target arb_evaluator_f64 --parallel
  echo "built $H/build/$1/arb_evaluator_f64"; /usr/bin/otool -L "$H/build/$1/arb_evaluator_f64"
}
build_eval report-lean report_lean "$TC/include/pools/twocrypto_fx/policies/report_lean.hpp"
build_eval native "" ""   # native/no-policy pool (the pre-propAMM case-0 reference)

cd "$OPT"
uv sync --frozen --group dev
uv run --no-sync python -c "import sys,numpy,scipy,matplotlib; print(sys.version); print('numpy',numpy.__version__,'scipy',scipy.__version__,'mpl',matplotlib.__version__)"
uv run --no-sync python scripts/data/rebuild_finalist_inputs.py 2>&1 | tail -3 || true
# WETH-only rebuild (the full script needs BTC sources we did not fetch)
cd "$YB_ROOT/yb-research-scripts/yb-llamalend"
ln -sfn "$SIM" curve-fx-sim
uv run --project "$OPT" --no-sync python build_weth_inputs.py
du -sh "$OPT/.venv" "$OPT/data/market" "$TC/build" "$TC/_install" "$H/build"
echo "done $(date)"
echo STEP4_OK
