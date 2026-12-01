#!/bin/bash
# Step 2: build Boost (headers + Boost.JSON only) and MiniZip from source with the machine's Apple clang,
# installing into .tools/boost and .tools/minizip. Writes only under $YB_ROOT. Log: .tools/logs/02_build_libs.log
set -euo pipefail
source "${YB_ROOT:?export YB_ROOT=<repo root> first}/env.sh"
exec > "$YB_TOOLS/logs/02_build_libs.log" 2>&1
echo "start $(date)"; echo "clang: $($CXX --version | head -1)"
JOBS=$(/usr/sbin/sysctl -n hw.ncpu)
BUILD="$YB_TOOLS/build"; mkdir -p "$BUILD"

# ---------------- Boost 1.92.0 (b2, clang toolset, static Boost.JSON, release, no ICU/zstd/python)
if [ ! -f "$YB_TOOLS/boost/include/boost/json.hpp" ]; then
  cd "$BUILD"; rm -rf boost_1_92_0
  echo "extracting boost..."; tar -xjf "$YB_TOOLS/src/boost_1_92_0.tar.bz2"
  cd boost_1_92_0
  ./bootstrap.sh --with-toolset=clang --with-libraries=json --prefix="$YB_TOOLS/boost"
  # Explicit user-config so b2 never reads ~/user-config.jam or site-config from elsewhere.
  echo "using clang : : $CXX ;" > "$BUILD/boost-user-config.jam"
  ./b2 -j"$JOBS" --user-config="$BUILD/boost-user-config.jam" --ignore-site-config \
       toolset=clang variant=release link=static threading=multi runtime-link=shared \
       cxxstd=17 --with-json --layout=system --prefix="$YB_TOOLS/boost" --build-dir="$BUILD/boost-b2" install
  cd "$BUILD"; rm -rf boost_1_92_0 boost-b2   # free ~1 GB of source/objects
fi
ls "$YB_TOOLS/boost/lib"; ls "$YB_TOOLS/boost/lib/cmake" | head
echo "boost version: $(grep 'define BOOST_LIB_VERSION' "$YB_TOOLS/boost/include/boost/version.hpp")"

# ---------------- MiniZip from zlib 1.3.1 contrib (unzip/ioapi only; links the macOS SDK libz)
if [ ! -f "$YB_TOOLS/minizip/lib/libminizip.a" ]; then
  cd "$BUILD"; rm -rf zlib-1.3.1; tar -xzf "$YB_TOOLS/src/zlib-1.3.1.tar.gz"
  MZ="$BUILD/zlib-1.3.1/contrib/minizip"
  mkdir -p "$YB_TOOLS/minizip/include/minizip" "$YB_TOOLS/minizip/lib" "$BUILD/minizip-obj"
  for f in unzip ioapi zip mztools; do
    $CC -O2 -fPIC -DNOCRYPT=0 -I"$MZ" -c "$MZ/$f.c" -o "$BUILD/minizip-obj/$f.o"
  done
  /usr/bin/ar rcs "$YB_TOOLS/minizip/lib/libminizip.a" "$BUILD"/minizip-obj/*.o
  cp "$MZ"/{unzip.h,ioapi.h,zip.h,mztools.h,crypt.h} "$YB_TOOLS/minizip/include/minizip/"
  rm -rf "$BUILD/zlib-1.3.1" "$BUILD/minizip-obj"
fi
ls -l "$YB_TOOLS/minizip/lib" "$YB_TOOLS/minizip/include/minizip"
du -sh "$YB_TOOLS/boost" "$YB_TOOLS/minizip"
echo "done $(date)"
echo STEP2_OK
