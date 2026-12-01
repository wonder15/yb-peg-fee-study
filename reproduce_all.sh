#!/bin/bash
# Full re-run from a fresh clone of this repository. macOS arm64 (Apple clang 15, Python 3.14 from python.org).
# About 5 h on a 10-core Apple M4 and ~10 GB of disk. Everything is written inside this folder (see env.sh).
set -euo pipefail
export YB_ROOT="${YB_ROOT:-$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)}"
cd "$YB_ROOT"
tools/setup/00_clone_repos.sh            # upstream repos at pinned commits
tools/setup/01_fetch_tools.sh            # uv, git-lfs, cmake/ninja, Boost/zlib sources (SHA-256 checked)
tools/setup/02_build_libs.sh             # Boost.JSON + MiniZip
tools/setup/03_fetch_data.sh             # WETH market data via Git LFS (~0.5 GB)
tools/setup/04_build_sim.sh              # simulator, evaluators, Python env, finalist inputs rebuilt + SHA-checked
tools/setup/05_build_fpcontract_off.sh   # second build for the floating-point noise floor
source env.sh
mkdir -p .tools/tmp && cp onchain_snapshots/*.json .tools/tmp/   # on-chain reads used by the tables (re-fetchable)
OPT="$YB_ROOT/curve-fx-sim/curve-fx-optimization"
(cd "$OPT" && uv run --no-sync python "$YB_ROOT/tools/make_usd_report_tape.py" \
           && uv run --no-sync python "$YB_ROOT/tools/make_nodepeg_tapes.py")
tools/rerun_excluding_hack.sh   # cases 0/1/2, controls, noise floor, episode A/B     (~10 min)
tools/reproduce_case3.sh        # round 1 (superseded; kept for the record)            (~10 min)
tools/reproduce_case3b.sh       # case 3b: discovery, validation, placebos, robustness (~75 min)
tools/reproduce_case3j.sh       # case 3J: joint YB APY x TRD search + validation      (~2.5 h)
echo ALL_DONE
