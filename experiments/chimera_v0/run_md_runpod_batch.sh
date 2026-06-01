#!/usr/bin/env bash
# run_md_runpod_batch.sh — batch oxDNA MD screen of untested chimera designs on RunPod.
#
# WHY: a large zoo of polyhedral-cap nested chimeras (Johnson solids, Archimedean/
# Catalan solids, stellated forms) was built (2026-05-20) but never MD-validated.
# This screens them on the idle RunPod GPU to evaluate which novel cap families
# form stable nested chimeras with the DNAxiS hemi — generalizing lessons #205/#207
# (cube & octa only) across the full polyhedron zoo.
#
# WHAT: auto-discovers final-stage (_v19_v16_v17) designs that have a built
# structure (chimera.top + chimera.oxdna) but no md_pi/disassoc.json, orders them
# smallest-first (by nt), and for each: runs the RunPod MD protocol (CPU-min ->
# CUDA-MD-relax DNA2) with an auto-sized cubic box, then the disassociation
# analysis, appending a verdict to batch_screen_results.jsonl.
#
# RESUMABLE: designs that already have md_pi/disassoc.json are skipped, so re-running
# continues where a previous run (or a pod disconnect) left off.
#
# Usage: run_md_runpod_batch.sh [steps]
#   steps default 3e6 (screen depth; matches the cron-explorer triage). Survivors
#   (STABLE/MARGINAL) warrant a 1e7 confirmation run afterward.
set -uo pipefail   # deliberately NOT -e: one failed design must not kill the batch
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ITER="$HERE/iterations"
STEPS="${1:-3e6}"
RESULTS="$HERE/batch_screen_results.jsonl"
LOG="$HERE/batch_screen.log"
exec > >(tee -a "$LOG") 2>&1
echo "=== BATCH START $(date -u +%FT%TZ)  steps=$STEPS ==="

# Discover + order untested final-stage designs smallest-first
mapfile -t QUEUE < <(
  for d in "$ITER"/*_v19_v16_v17; do
    [ -f "$d/chimera.top" ] && [ -f "$d/chimera.oxdna" ] || continue
    [ -f "$d/md_pi/disassoc.json" ] && continue
    nt=$(sed -n '1p' "$d/chimera.top" | awk '{print $1}')
    printf '%s\t%s\n' "$nt" "$d"
  done | sort -n | cut -f2
)
echo "queued ${#QUEUE[@]} designs (smallest-first)"

for d in "${QUEUE[@]}"; do
  name="$(basename "$d")"
  nt=$(sed -n '1p' "$d/chimera.top" | awk '{print $1}')
  # auto-size cubic box from structure spatial extent (oxDNA units) + 40 padding, floor 80
  box=$(python3 - "$d/chimera.oxdna" <<'PY'
import sys, numpy as np
ls = open(sys.argv[1]).read().splitlines()[3:]
p = np.array([[float(x) for x in l.split()[:3]] for l in ls if len(l.split()) >= 3])
print(max(80, int((p.max(0) - p.min(0)).max()) + 40))
PY
)
  echo ""
  echo "### [$(date -u +%T)] $name  (${nt} nt, box=$box, steps=$STEPS)"
  if bash "$HERE/run_md_runpod.sh" "$d" "$STEPS" "$box" >/dev/null 2>&1; then
    python3 "$HERE/analyze_disassociation.py" --dir "$d/md_pi" --json "$d/md_pi/disassoc.json" || true
  fi
  # Log a clean JSONL record (built in python so the line is always valid JSON)
  python3 - "$d/md_pi/disassoc.json" "$name" "$nt" "$STEPS" "$RESULTS" <<'PY'
import sys, json, datetime
js, name, nt, steps, results = sys.argv[1:6]
try:
    d = json.load(open(js)); v = d.get("verdict", "?"); f = d.get("final", {}).get("frac", None)
except Exception:
    v, f = "FAILED", None
rec = {"name": name, "nt": int(nt), "steps": steps, "verdict": v, "frac": f,
       "t": datetime.datetime.utcnow().isoformat() + "Z"}
open(results, "a").write(json.dumps(rec) + "\n")
print(f"    -> {v}  frac={f}")
PY
done
echo ""
echo "=== BATCH DONE $(date -u +%FT%TZ) ==="