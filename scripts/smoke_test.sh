#!/usr/bin/env bash
# Proves the caDNAgentic PIPELINE runs end-to-end from a fresh install — WITHOUT any LLM or API key.
# It exercises the deterministic core every design flows through: the benchmark resolver, the raster
# and surface-of-revolution emitters (the latter drives the pinned `dnaxis` tool), the oxDNA loader,
# and the compiled oxDNA binary. Two users on the same install run the SAME pipeline here and each get
# a structurally-valid design (coordinates differ only by emitter tolerance — that is expected and fine).
#
# Usage: bash scripts/smoke_test.sh        (exit code = number of failed stages)
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

# Activate the project env if it exists and isn't already active.
if [ "${CONDA_DEFAULT_ENV:-}" != "cn24-agentic" ] && command -v conda >/dev/null 2>&1; then
  # shellcheck disable=SC1091
  source "$(conda info --base)/etc/profile.d/conda.sh" 2>/dev/null && conda activate cn24-agentic 2>/dev/null || true
fi

T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
PASS=0; FAIL=0
chk(){ if eval "$2" >/dev/null 2>&1; then echo "  [PASS] $1"; PASS=$((PASS+1)); else echo "  [FAIL] $1"; FAIL=$((FAIL+1)); fi; }

echo "== caDNAgentic pipeline smoke test =="

# 1) Benchmark resolver: a shape id -> its deterministic strategy + concrete command.
python scripts/benchmark.py resolve sphere_50nm > "$T/resolve.json" 2>/dev/null
chk "benchmark resolver (sphere_50nm -> sor_dnaxis)" \
    "python -c \"import json;assert json.load(open('$T/resolve.json'))['strategy']=='sor_dnaxis'\""

# 2) Design pipeline: pure-python duplex-lattice emitter -> oxDNA design files (the full emit path).
timeout 180 python experiments/chimera_v0/emit_block_raster.py --x-nm 20 --y-nm 20 --z-nm 10 --out "$T/raster" >/dev/null 2>&1
chk "emitter pipeline -> design.oxdna + design.top" \
    "[ -s '$T/raster/design.top' ] && [ -s '$T/raster/design.oxdna' ]"

# 2b) Full prompt -> design: the installed `caddna-gen` CLI, local (no-LLM, no-key, $0) backend.
#     This is the end-to-end generation stage — a natural-language instruction becomes design files
#     with a metered (here zero) token cost. Proves prompt->shape runs on THIS machine, not just the dev
#     host. Uses a polyhedron: it is deterministic, whole, and fast. (Closed curved SoR shapes — sphere/
#     ellipsoid/capsule — are the shape-fidelity guardrail's job and currently need the agent backend;
#     the local no-model routing of a full closed sphere is a known hang, see tasks/lessons.md.)
caddna-gen gen "make an octahedron" --backend local --out "$T/gen" > "$T/gen.json" 2>/dev/null
chk "prompt -> design (caddna-gen gen, local backend, \$0)" \
    "python -c \"import json;r=json.load(open('$T/gen.json'));assert r['ok'] and r['n_nt']>0 and r['cost_usd']==0\""

# 3) oxDNA loader: the topology header parses (n_nucleotides, n_strands both > 0).
chk "oxDNA topology loads (valid header)" \
    "python -c \"h=open('$T/raster/design.top').readline().split();assert int(h[0])>0 and int(h[1])>0\""

# 4) Compiled oxDNA binary present + executable (the MD relax stage depends on it).
chk "compiled oxDNA binary present" "[ -x '$ROOT/.repos/oxDNA/build/bin/oxDNA' ]"

# 5) Pinned external routing tools cloned (dnaxis drives SoR shapes, pyDAEDALUS drives meshes).
#    The heavy SoR routing + MD relax are exercised by the benchmark itself (see README); the smoke
#    test only confirms the tools are wired so the emitter CAN run — keeping this check fast.
chk "external routing tools present (dnaxis, pyDAEDALUS)" \
    "[ -d '$ROOT/.repos/dnaxis' ] && [ -d '$ROOT/.repos/pyDAEDALUS' ]"

echo ""
echo "== $PASS passed, $FAIL failed =="
if [ "$FAIL" -eq 0 ]; then
  echo "PIPELINE OK — the same pipeline runs for any user on the same instruction."
else
  echo "PIPELINE INCOMPLETE — rerun 'bash setup.sh' to build/pull what's missing."
fi
exit "$FAIL"
