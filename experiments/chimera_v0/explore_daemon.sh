#!/usr/bin/env bash
# explore_daemon.sh — SELF-PERPETUATING GENERALIZED explore queue (PI 2026-06-06).
#
# Successor to mapelites_daemon.sh. Same "just call it and it never stops" loop, but it now runs the
# GENERALIZED generation (explore_generation.py -> any generator in generators.py), so the pod keeps
# minting NEW structure families — surfaces of revolution, the 54-mesh wireframe library
# (polyhedra/tori/free-form), and chimeric splices — instead of grinding the exhausted SoR grammar.
# That is the fix for "the queue keeps emptying out": the breadth pool alone is 60+ untried
# structures, and re-ingest regenerates the next batch each round.
#
# Each iteration: run the current proposal batch (emit -> MD -> fidelity -> archive+prune), re-ingest
# into the unified archive, regenerate the next batch (mix = breadth+exploit+explore), repeat. State
# (explore_state.json) skips done/failed shapes and run_md_runpod holds the GPU flock, so this never
# collides with a manual run or retries a dead shape forever.
#
# Stop cleanly:  touch explore_daemon.stop
# Watch:         tail -f explore_daemon.log
set -uo pipefail
EXP="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
STOP="$EXP/explore_daemon.stop"
LOG="$EXP/explore_daemon.log"
LOCK="$EXP/.explore_daemon.lock"
STEPS="${SOR_MD_STEPS:-3e6}"

exec 9>"$LOCK"
if ! flock -n 9; then echo "explore daemon already running ($(date))"; exit 0; fi
rm -f "$STOP"

source ~/miniconda3/etc/profile.d/conda.sh 2>/dev/null || true
conda activate cn24-agentic 2>/dev/null || true

count_proposals() { python -c "import json;print(len(json.load(open('$EXP/explore_proposals.json'))))" 2>/dev/null || echo 0; }

# cold start: if there's no proposal batch yet, generate one
[ -f "$EXP/explore_proposals.json" ] || python "$EXP/explore_queue.py" >> "$LOG" 2>&1

echo "[$(date)] === GENERALIZED explore daemon START (steps=$STEPS) ===" >> "$LOG"
empty_rounds=0
while [ ! -f "$STOP" ]; do
  echo "[$(date)] generation start ($(count_proposals) proposals queued)" >> "$LOG"
  SOR_MD_STEPS="$STEPS" python "$EXP/explore_generation.py" --steps "$STEPS" >> "$LOG" 2>&1
  [ "$?" -eq 75 ] && { echo "[$(date)] another driver holds the generation lock — sleeping 120s" >> "$LOG"; sleep 120; continue; }
  new=$(count_proposals)
  echo "[$(date)] generation done ($new proposals queued for next round)" >> "$LOG"
  if [ "$new" -eq 0 ] 2>/dev/null; then
    empty_rounds=$((empty_rounds+1))
    echo "[$(date)] empty round $empty_rounds — every registered generator's pool is exhausted; add a custom PLY (stars/letters/phage) or harden the chimera arm to continue" >> "$LOG"
    [ "$empty_rounds" -ge 3 ] && { echo "[$(date)] 3 empty rounds — pausing (whole library explored; widen a generator to resume)" >> "$LOG"; break; }
    sleep 300
  else
    empty_rounds=0
    sleep 20
  fi
done
echo "[$(date)] === explore daemon STOP ===" >> "$LOG"
