#!/usr/bin/env bash
# One-command setup for caDNAgentic. Idempotent — safe to re-run; each step skips if already done.
# Brings a fresh clone to a state where the SAME design pipeline runs for any user:
#   1) pinned external tools   2) compiled oxDNA (CPU)   3) conda env + harness install
#   4) both model backends (Claude CLI frontier + local Ollama)   5) a pipeline smoke test.
set -uo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"; cd "$ROOT"
REPO_DIR=".repos"

# GPU selection for the oxDNA (MD) build:
#   cpu    (default) — CPU-only oxDNA; portable, enough for relaxation.
#   local | cuda | gpu — build oxDNA with CUDA against the local NVIDIA GPU (auto-detects arch).
#   remote — build CPU locally; run heavy MD on a remote RunPod GPU (scripts/run_md_runpod.sh).
# Set via env (CADDNA_GPU=local bash setup.sh) or flag (bash setup.sh --gpu local).
CADDNA_GPU="${CADDNA_GPU:-cpu}"
[ "${1:-}" = "--gpu" ] && CADDNA_GPU="${2:-cpu}"

echo "=== caDNAgentic setup (GPU mode: $CADDNA_GPU) ==="

# 1) External dependencies — pinned repos (url + commit) proven to work together.
declare -A REPOS=(
  [cadnano2]="https://github.com/douglaslab/cadnano2.git 239ecc851407b64b44a8a4bdecdd5eb4848868f5"
  [oxDNA]="https://github.com/lorenzo-rovigatti/oxDNA.git 78818e7bc6853c42a9973a65772df3a9de2063c9"
  [tacoxDNA]="https://github.com/lorenzo-rovigatti/tacoxDNA.git 0723526c94fa77dd7f6d4d2a119a7b84cf18ca91"
  [autobreak]="https://github.com/douglaslab/pyOrigamiBreak.git 1924cc0da97d318c97f1818922031f1e66d3d2c4"
  [DAEDALUS]="https://github.com/lcbb/pyDAEDALUS.git 139f47bb27144a5121d8218a8fa4a61e9ae05832"
  [PERDIX]="https://github.com/lcbb/PERDIX.git 8c667cbc0b6ba3fc48b0384ef07de37eaafaca32"
  [dnaxis]="https://github.com/dfu99/dnaxis.git bb4503e74a45f4101345ea0aedf7d32dc751d68d"
  [TALOS]="https://github.com/lcbb/TALOS.git 816af443d1523263ce2e62a04535d55f55b538b0"
)
echo ""; echo "[1/5] external tools (pinned commits)"
mkdir -p "$REPO_DIR"
for name in "${!REPOS[@]}"; do
  read -r url commit <<< "${REPOS[$name]}"
  target="$REPO_DIR/$name"
  # pyDAEDALUS keeps its repo name on disk (tools import it as .repos/pyDAEDALUS).
  case "$name" in DAEDALUS) target="$REPO_DIR/pyDAEDALUS";; esac
  if [ -d "$target" ]; then
    echo "  [skip] $name"
  else
    echo "  [clone] $name @ ${commit:0:7}"
    git clone --quiet "$url" "$target" && git -C "$target" checkout --quiet "$commit" || echo "  [!!] clone failed: $name"
  fi
done

# 2) Build oxDNA. CPU by default; local CUDA if requested and a GPU is present; remote = RunPod.
echo ""; echo "[2/5] oxDNA build ($CADDNA_GPU)"
OX="$REPO_DIR/oxDNA/build/bin/oxDNA"
CMAKE_GPU_FLAGS=""       # empty => CPU build
if [ "$CADDNA_GPU" = "local" ] || [ "$CADDNA_GPU" = "cuda" ] || [ "$CADDNA_GPU" = "gpu" ]; then
  if command -v nvcc >/dev/null 2>&1 && command -v nvidia-smi >/dev/null 2>&1; then
    ARCH="$(nvidia-smi --query-gpu=compute_cap --format=csv,noheader 2>/dev/null | head -1 | tr -d '. ')"
    [ -z "$ARCH" ] && ARCH=86
    CMAKE_GPU_FLAGS="-DCUDA=1 -DCMAKE_CUDA_ARCHITECTURES=$ARCH"
    echo "  [gpu] local CUDA build for compute capability $ARCH ($(nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null | head -1))"
  else
    echo "  [!!] --gpu local requested but nvcc/nvidia-smi not found — falling back to CPU build"
  fi
elif [ "$CADDNA_GPU" = "remote" ]; then
  echo "  [note] remote GPU = RunPod path (scripts/run_md_runpod.sh); building CPU oxDNA locally for design/format work"
fi
if [ -x "$OX" ]; then
  echo "  [skip] already built ($OX) — 'rm -rf $REPO_DIR/oxDNA/build' to rebuild for a different GPU mode"
elif command -v cmake >/dev/null 2>&1 && command -v make >/dev/null 2>&1; then
  echo "  [build] compiling oxDNA (~5-12 min) ..."
  mkdir -p "$REPO_DIR/oxDNA/build"
  ( cd "$REPO_DIR/oxDNA/build" \
      && cmake .. -DCMAKE_POLICY_VERSION_MINIMUM=3.5 $CMAKE_GPU_FLAGS >/dev/null 2>&1 \
      && make -j"$(nproc 2>/dev/null || echo 4)" oxDNA >/dev/null 2>&1 )
  [ -x "$OX" ] && echo "  [ok] built $OX" || echo "  [!!] build failed — inspect $REPO_DIR/oxDNA/build (CUDA build is finicky; retry with CADDNA_GPU=cpu)"
else
  echo "  [!!] cmake/make not found — install build tools, then re-run setup.sh to build oxDNA"
fi

# 3) Python env + harness install.
echo ""; echo "[3/5] conda env + harness"
if command -v conda >/dev/null 2>&1; then
  # shellcheck disable=SC1091
  source "$(conda info --base)/etc/profile.d/conda.sh"
  if conda env list | grep -q "cn24-agentic"; then
    echo "  [skip] env cn24-agentic exists"
  else
    echo "  [env] creating cn24-agentic from environment.yml ..."
    conda env create -f environment.yml >/dev/null 2>&1 && echo "  [ok] env created" || echo "  [!!] env create failed — see environment.yml"
  fi
  conda activate cn24-agentic 2>/dev/null \
    && pip install -e . >/dev/null 2>&1 \
    && echo "  [ok] caddna-harness installed (caddna-gen on PATH)" \
    || echo "  [!!] 'pip install -e .' failed — activate cn24-agentic and run it manually"
else
  echo "  [!!] conda not found. Install Miniconda, then:"
  echo "       conda env create -f environment.yml && conda activate cn24-agentic && pip install -e ."
fi

# 4) Model backends. The benchmark is model-agnostic by contract (same prompt, swappable backend).
echo ""; echo "[4/5] model backends"
if command -v claude >/dev/null 2>&1; then
  echo "  [ok] Claude Code CLI present (frontier arms: opus/fable/sonnet)"
else
  echo "  [!!] Claude Code CLI missing (frontier arms):"
  echo "       npm install -g @anthropic-ai/claude-code   # then run 'claude' once to log in"
fi
if command -v ollama >/dev/null 2>&1; then
  if ollama list 2>/dev/null | grep -q "qwen3:4b"; then
    echo "  [ok] Ollama + qwen3:4b present (local arm)"
  else
    echo "  [pull] ollama pull qwen3:4b ..."
    ollama pull qwen3:4b >/dev/null 2>&1 && echo "  [ok] pulled qwen3:4b" || echo "  [!!] pull failed — run: ollama pull qwen3:4b"
  fi
else
  echo "  [!!] Ollama missing (local arm): install from https://ollama.com  then: ollama pull qwen3:4b"
fi

# 5) Verify the pipeline actually runs.
echo ""; echo "[5/5] pipeline smoke test"
bash scripts/smoke_test.sh || echo "  [!!] smoke test reported failures (see above) — resolve them before running the benchmark"

echo ""
echo "=== setup complete ==="
echo "Run a single design:"
echo "  conda activate cn24-agentic"
echo "  caddna-gen pipeline \"a sphere, 30 nm diameter\" --model opus   # LLM picks the strategy (needs Claude login)"
echo "  python scripts/benchmark.py resolve sphere_50nm                # deterministic: shape -> strategy + command"
echo "Run the benchmark A/B:  see benchmark/AB_PROTOCOL.md"
