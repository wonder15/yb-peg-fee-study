#!/bin/bash
# Step 0: clone the four upstream repositories at the exact commits the study used (LFS content is fetched by step 3).
set -euo pipefail
source "${YB_ROOT:?export YB_ROOT=<repo root> first}/env.sh"
clone() {  # url dir commit
  [ -d "$2/.git" ] || git clone --quiet "$1" "$2"
  git -C "$2" checkout --quiet "$3"
  echo "$2 @ $(git -C "$2" rev-parse --short HEAD)"
}
mkdir -p "$YB_ROOT/curve-fx-sim"
clone https://github.com/curvefi/twocrypto-cpp.git     "$YB_ROOT/curve-fx-sim/twocrypto-cpp"         9680f6235f2901b2f7d0c5257b520b81e6f25e54
clone https://github.com/curvefi/fx-arb-harness.git    "$YB_ROOT/curve-fx-sim/curve-fx-arb-harness"  cd022988c36f7a53dfde589b48a9eb04c3ba0b20
clone https://github.com/curvefi/fx-optimization.git   "$YB_ROOT/curve-fx-sim/curve-fx-optimization" e053e9923efa82ce4cd298c0948f08d538ce99a0
clone https://github.com/yield-basis/yb-research-scripts.git "$YB_ROOT/yb-research-scripts"          ba6b4c1585b28a8305206f7c3b2d3cd0e2f98274
echo STEP0_OK
