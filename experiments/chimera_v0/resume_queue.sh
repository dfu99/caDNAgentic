#!/usr/bin/env bash
# resume_queue.sh — resume the generalized explore queue after a pod outage (PI 2026-06-09).
#
# When the RunPod registry pod is unreachable, every shape the queue attempts gets marked `md_fail`
# in explore_state.json — and the proposer treats `md_fail` as "already tried" and never re-queues
# it. So a pod outage silently and permanently drops whatever the queue touched while the pod was
# down (the 2026-06-09 outage burned all 4 chimera splice seeds + ~30 others). This script makes
# recovery one safe command: clear the FALSE failures (md_fail / attempting) so they re-queue, then
# lift the pause. STABLE/MARGINAL/UNSTABLE verdicts (real MD results) are KEPT.
#
# Run this ONLY when no generation is active (the queue is paused) — it edits explore_state.json.
# Usage: resume_queue.sh           (clears md_fail+attempting, removes explore_daemon.stop)
#        resume_queue.sh --dry     (show what would be cleared)
set -uo pipefail
EXP="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
STATE="$EXP/explore_state.json"

if pgrep -f "[e]xplore_generation.py" >/dev/null 2>&1; then
  echo "a generation is still running — wait for it to finish (or stop the cron) before resuming"; exit 1
fi

DRY=""; [ "${1:-}" = "--dry" ] && DRY=1
python3 - "$STATE" "${DRY:-}" <<'PY'
import json, sys
state_path, dry = sys.argv[1], sys.argv[2]
st = json.load(open(state_path))
done = st.get("done", {})
clear = [k for k, v in done.items() if v.get("status") in ("md_fail", "attempting")]
keep_verdicts = sum(1 for v in done.values() if v.get("status") == "done")
print(f"will clear {len(clear)} false-failure entries (md_fail/attempting); keep {keep_verdicts} real verdicts")
for k in clear:
    print("   clear:", k)
if not dry:
    for k in clear:
        done.pop(k, None)
    st["done"] = done
    json.dump(st, open(state_path, "w"), indent=2)
    print("cleared.")
PY

if [ -z "$DRY" ]; then
  rm -f "$EXP/explore_daemon.stop"
  echo "removed explore_daemon.stop — the */15 cron will resume the queue on its next fire."
  echo "(verify the registry points to a LIVE pod first: cat /home/dan/Documents/code/development/status/runpod-active.json)"
fi
