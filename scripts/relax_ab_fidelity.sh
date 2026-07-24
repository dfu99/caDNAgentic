#!/bin/bash
# Batch oxDNA min+relax over the shape-fidelity A/B designs. DECOUPLED from the LLM agents (which
# only do schematic+design+fidelity now) so MD survives session cycles and doesn't oversubscribe
# the box. Reuses the PROVEN original-A/B input_min / input_relax protocol. Idempotent: skips any
# dir that already has relaxed.conf, so it is safe to re-run after an interruption.
#   usage: bash scripts/relax_ab_fidelity.sh [N_PARALLEL]   (default 4)
set -u
ROOT="${CADDNA_REPO:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
OXDNA="$ROOT/.repos/oxDNA/build/bin/oxDNA"
TMPL="$ROOT/experiments/ab_test/opus/block_20x20x10"     # proven min/relax inputs
LOG="$ROOT/experiments/ab_test_fidelity/relax.log"
NPAR="${1:-4}"

relax_one() {
  d="$1"
  [ -f "$d/relaxed.conf" ] && { echo "skip(done)   $d"; return; }
  { [ -f "$d/design.top" ] && [ -f "$d/design.oxdna" ]; } || { echo "skip(nodesign) $d"; return; }
  cp "$TMPL/input_min" "$TMPL/input_relax" "$d/" 2>/dev/null || return
  cd "$d" || return
  timeout 300 "$OXDNA" input_min  > min.log   2>&1
  [ -f min_last.conf ] || { echo "FAIL(min)    $d"; return; }
  # oxDNA writes lastconf on SIGTERM, so even a timed-out relax leaves a (partial) relaxed.conf
  timeout 480 "$OXDNA" input_relax > relax.log 2>&1
  if [ -f relaxed.conf ]; then cp design.top relaxed.top 2>/dev/null; echo "OK           $d"; else echo "FAIL(relax)  $d"; fi
}
export -f relax_one; export OXDNA TMPL

: > "$LOG"
echo "relax batch start ($NPAR parallel), oxDNA=$OXDNA" | tee -a "$LOG"
find "$ROOT/experiments/ab_test_fidelity" -name design.top 2>/dev/null | sed 's:/design.top$::' | sort | \
  xargs -P "$NPAR" -I{} bash -c 'relax_one "$@"' _ {} 2>&1 | tee -a "$LOG"
n_ok=$(grep -c '^OK' "$LOG"); n_tot=$(find "$ROOT/experiments/ab_test_fidelity" -name design.top 2>/dev/null | wc -l)
echo "ALL_RELAX_DONE relaxed=$n_ok/$n_tot" | tee -a "$LOG"
