#!/usr/bin/env bash
# provision_pod_remote.sh — make a FRESH RunPod container ready for the MD pipeline.
#
# Lesson #219: every pod restart / new pod = a fresh container with NO oxDNA, no rsync,
# no cmake. run_md_runpod_remote.sh assumes /workspace/oxDNA/build/bin/oxDNA exists, so
# without this step the first MD silently fails. This script is IDEMPOTENT: if the oxDNA
# binary is already there it exits immediately, so it is safe to run before every campaign.
#
# Installs rsync + cmake, puts nvcc on PATH, clones oxDNA at the pinned commit
# (setup.sh: lorenzo-rovigatti/oxDNA @ 78818e7), and builds the CUDA binary.
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
export PATH=/usr/local/cuda/bin:$PATH

OXDIR=/workspace/oxDNA
PIN=78818e7bc6853c42a9973a65772df3a9de2063c9
BIN="$OXDIR/build/bin/oxDNA"

echo "=== [$(date +%H:%M:%S)] provision start ==="
if [ -x "$BIN" ]; then
  echo "oxDNA already built at $BIN — nothing to do."
  "$BIN" --version 2>&1 | head -1 || true
  exit 0
fi

echo "--- apt: rsync + cmake ---"
apt-get update -qq >/dev/null 2>&1 || true
apt-get install -y -qq rsync cmake >/dev/null 2>&1 || true
command -v cmake >/dev/null || { echo "FATAL: cmake install failed"; exit 1; }
echo "cmake $(cmake --version | head -1)"
echo "nvcc  $(nvcc --version | tail -1)"

echo "--- clone oxDNA @ ${PIN:0:7} ---"
if [ ! -d "$OXDIR/.git" ]; then
  git clone --quiet https://github.com/lorenzo-rovigatti/oxDNA.git "$OXDIR"
fi
git -C "$OXDIR" checkout --quiet "$PIN"

echo "=== [$(date +%H:%M:%S)] cmake configure (CUDA=ON) ==="
mkdir -p "$OXDIR/build"
cd "$OXDIR/build"
# apt cmake is 3.22 (no policy-min issue); -DCUDA=ON builds the GPU backend the
# PI protocol needs. Release for speed.
cmake .. -DCUDA=ON -DCMAKE_BUILD_TYPE=Release >cmake_configure.log 2>&1 || {
  echo "CMAKE_FAIL"; tail -30 cmake_configure.log; exit 1; }

echo "=== [$(date +%H:%M:%S)] make -j$(nproc) oxDNA ==="
make -j"$(nproc)" oxDNA >make.log 2>&1 || { echo "MAKE_FAIL"; tail -40 make.log; exit 1; }

[ -x "$BIN" ] || { echo "FATAL: binary missing after build"; exit 1; }
echo "=== [$(date +%H:%M:%S)] BUILD_OK $BIN ==="
"$BIN" --version 2>&1 | head -1 || true
