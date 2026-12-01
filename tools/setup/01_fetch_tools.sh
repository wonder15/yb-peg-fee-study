#!/bin/bash
# Step 1: download the scoped toolchain sources/binaries into .tools/src and verify checksums.
# Writes only under $YB_ROOT. Log: .tools/logs/01_fetch_tools.log
set -euo pipefail
source "${YB_ROOT:?export YB_ROOT=<repo root> first}/env.sh"
mkdir -p "$YB_TOOLS/logs" "$YB_TOOLS/src"
exec > "$YB_TOOLS/logs/01_fetch_tools.log" 2>&1
cd "$YB_TOOLS/src"
echo "start $(date)"

fetch() {  # url file
  if [ ! -s "$2" ]; then curl -fsSL --retry 3 -o "$2.part" "$1" && mv "$2.part" "$2"; fi
  printf '%-34s %12s bytes\n' "$2" "$(stat -f %z "$2")"
}
fetch https://github.com/astral-sh/uv/releases/download/0.13.10/uv-aarch64-apple-darwin.tar.gz uv-aarch64-apple-darwin.tar.gz
fetch https://github.com/astral-sh/uv/releases/download/0.13.10/uv-aarch64-apple-darwin.tar.gz.sha256 uv.sha256
fetch https://github.com/git-lfs/git-lfs/releases/download/v3.8.1/git-lfs-darwin-arm64-v3.8.1.zip git-lfs-darwin-arm64-v3.8.1.zip
fetch https://github.com/git-lfs/git-lfs/releases/download/v3.8.1/sha256sums.asc git-lfs.sha256sums.asc
fetch https://github.com/madler/zlib/releases/download/v1.3.1/zlib-1.3.1.tar.gz zlib-1.3.1.tar.gz
fetch https://archives.boost.io/release/1.92.0/source/boost_1_92_0.tar.bz2 boost_1_92_0.tar.bz2
fetch https://archives.boost.io/release/1.92.0/source/boost_1_92_0.tar.bz2.json boost.json

check() {  # file expected
  local got; got=$(shasum -a 256 "$1" | cut -d' ' -f1)
  if [ "$got" = "$2" ]; then echo "SHA256 OK   $1"; else echo "SHA256 FAIL $1 got=$got expected=$2"; exit 1; fi
}
check uv-aarch64-apple-darwin.tar.gz "$(cut -d' ' -f1 uv.sha256)"
check git-lfs-darwin-arm64-v3.8.1.zip "$(grep -E '[ *]git-lfs-darwin-arm64-v3\.8\.1\.zip$' git-lfs.sha256sums.asc | cut -d' ' -f1)"
check zlib-1.3.1.tar.gz 9a93b2b7dfdac77ceba5a558a580e74667dd6fede4585b91eefb60f03b72df23
check boost_1_92_0.tar.bz2 "$(/usr/bin/python3 -B -I -c 'import json;print(json.load(open("boost.json"))["sha256"])')"

# Unpack the two prebuilt binaries into .tools/bin
tar -xzf uv-aarch64-apple-darwin.tar.gz
install -m 755 uv-aarch64-apple-darwin/uv uv-aarch64-apple-darwin/uvx "$YB_TOOLS/bin/"
rm -rf git-lfs-3.8.1 && /usr/bin/unzip -q -o git-lfs-darwin-arm64-v3.8.1.zip
install -m 755 git-lfs-3.8.1/git-lfs "$YB_TOOLS/bin/"
echo "uv:      $("$YB_TOOLS/bin/uv" --version)"
echo "git-lfs: $("$YB_TOOLS/bin/git-lfs" --version)"

# cmake + ninja from PyPI into an isolated tools venv (on the machine's Python 3.14, which stays read-only)
"$YB_TOOLS/bin/uv" venv --quiet --python "$YB_PYTHON" "$YB_TOOLS/venv"
"$YB_TOOLS/bin/uv" pip install --quiet --python "$YB_TOOLS/venv/bin/python" "cmake==4.4.5" "ninja==1.13.2"
echo "cmake:   $("$YB_TOOLS/venv/bin/cmake" --version | head -1)"
echo "ninja:   $("$YB_TOOLS/venv/bin/ninja" --version)"
echo "done $(date)"
echo STEP1_OK
