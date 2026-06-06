#!/usr/bin/env bash
# mapelites_daemon.sh — SELF-PERPETUATING MAP-Elites runner.
#
# PI 2026-06-05: "the queue keeps emptying out." Root cause: each generation finished and the
# pod idled until an agent manually relaunched. This loops generations back-to-back forever, so
# the pod stays busy 24/7 without any LLM in the loop — the literal "just call the pipeline and
# it keeps running" the PI asked for. Each iteration: run the current proposal batch (emit -> MD
# -> shape_fidelity), re-ingest into the archive, regenerate the next batch (mix = explore+exploit),
# repeat. do_shape is idempotent (state file skips done shapes) and run_md_runpod holds the GPU
# flock, so this never collides with a manual run.
#
# Stop cleanly:  touch mapelites_daemon.stop
# Watch:         tail -f mapelites_daemon.log
set -uo pipefail
EXP="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
STOP="$EXP/mapelites_daemon.stop"
LOG="$EXP/mapelites_daemon.log"
LOCK="$EXP/.mapelites_daemon.lock"
STEPS="${SOR_MD_STEPS:-3e6}"

# single daemon only
exec 9>"$LOCK"
if ! flock -n 9; then echo "daemon already running ($(date))"; exit 0; fi
rm -f "$STOP"

source ~/miniconda3/etc/profile.d/conda.sh 2>/dev/null || true
conda activate cn24-agentic 2>/dev/null || true

count_proposals() { python -c "import json;print(len(json.load(open('$EXP/mapelites_proposals.json'))))" 2>/dev/null || echo 0; }

echo "[$(date)] === daemon START (steps=$STEPS) ===" >> "$LOG"
empty_rounds=0
while [ ! -f "$STOP" ]; do
  echo "[$(date)] generation start ($(count_proposals) proposals queued)" >> "$LOG"
  python "$EXP/mapelites_run_generation.py" --steps "$STEPS" >> "$LOG" 2>&1
  # the re-ingest at the end of the generation regenerated the next batch; if it's empty the
  # proposer found nothing new -> SoR grammar near-exhausted (fix = grammar widening:
  # pyDAEDALUS meshes / chimera, not more spinning).
  new=$(count_proposals)
  echo "[$(date)] generation done ($new proposals queued for next round)" >> "$LOG"
  if [ "$new" -eq 0 ] 2>/dev/null; then
    empty_rounds=$((empty_rounds+1))
    echo "[$(date)] empty round $empty_rounds — SoR grammar near-exhausted; widen grammar to continue" >> "$LOG"
    [ "$empty_rounds" -ge 3 ] && { echo "[$(date)] 3 empty rounds — pausing (add a genotype family to resume)" >> "$LOG"; break; }
    sleep 300
  else
    empty_rounds=0
    sleep 20
  fi
done
echo "[$(date)] === daemon STOP ===" >> "$LOG"
