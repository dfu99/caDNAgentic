#!/usr/bin/env bash
# run_md_runpod_confirm.sh — full 1e7 confirmation runs for screen survivors on RunPod.
#
# The 3e6 batch screen (run_md_runpod_batch.sh) triages; this confirms the promising
# NOVEL caps at the publication-depth 1e7 used by the lesson #207 leaderboard. Reads a
# queue of design basenames (confirm_1e7_queue.txt), runs each at 1e7 DNA2 MD, logs the
# verdict to confirm_1e7_results.jsonl. Resumable: basenames already logged are skipped.
# Writes md_pi/disassoc_1e7.json (the 3e6 verdict is already in batch_screen_results.jsonl).
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ITER="$HERE/iterations"
STEPS="${1:-1e7}"
QUEUE_F="${2:-$HERE/confirm_1e7_queue.txt}"
RESULTS="$HERE/confirm_1e7_results.jsonl"
LOG="$HERE/confirm_1e7.log"
exec > >(tee -a "$LOG") 2>&1
echo "=== CONFIRM START $(date -u +%FT%TZ)  steps=$STEPS ==="
touch "$RESULTS"
done_set="$(python3 -c "print(' '.join(__import__('json').loads(l)['name'] for l in open('$RESULTS')))" 2>/dev/null || echo "")"

mapfile -t QUEUE < <(
  while read -r name; do
    [ -z "$name" ] && continue
    case "$name" in \#*) continue;; esac
    d="$ITER/$name"
    [ -f "$d/chimera.top" ] && [ -f "$d/chimera.oxdna" ] || { echo "MISSING $name" >&2; continue; }
    case " $done_set " in *" $name "*) continue;; esac
    nt=$(sed -n '1p' "$d/chimera.top" | awk '{print $1}')
    printf '%s\t%s\n' "$nt" "$name"
  done < "$QUEUE_F" | sort -n | cut -f2
)
echo "queued ${#QUEUE[@]} confirmation runs (smallest-first)"

for name in "${QUEUE[@]}"; do
  d="$ITER/$name"
  nt=$(sed -n '1p' "$d/chimera.top" | awk '{print $1}')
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
    python3 "$HERE/analyze_disassociation.py" --dir "$d/md_pi" --json "$d/md_pi/disassoc_1e7.json" || true
  fi
  python3 - "$d/md_pi/disassoc_1e7.json" "$name" "$nt" "$STEPS" "$RESULTS" <<'PY'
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
echo "=== CONFIRM DONE $(date -u +%FT%TZ) ==="