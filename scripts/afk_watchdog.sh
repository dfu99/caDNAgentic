#!/usr/bin/env bash
# AFK watchdog — re-trigger mc afk for caDNAgentic if queue is empty or
# project session is dead. Run from cron every 30 min.
#
# Logs to /tmp/cadnagentic-afk-watchdog.log

set -u
LOG=/tmp/cadnagentic-afk-watchdog.log
PROJ=caDNAgentic
MC=/home/dan/Documents/code/development/bin/mc
PATH=/home/dan/anaconda3/condabin:/usr/local/bin:/usr/bin:/bin
export PATH

ts() { date '+%Y-%m-%d %H:%M:%S'; }
log() { echo "[$(ts)] $*" >> "$LOG"; }

QUEUE_OUT=$("$MC" queue-list "$PROJ" 2>&1 || true)
PENDING=$(echo "$QUEUE_OUT" | grep -c '\[manual\]\|\[afk\]' || true)
STATUS_OUT=$("$MC" status "$PROJ" 2>&1 || true)
RUNNING=$(echo "$STATUS_OUT" | grep -c "$PROJ.*running" || true)

log "Pending=$PENDING Running=$RUNNING"

if [ "$PENDING" -lt 2 ] || [ "$RUNNING" -eq 0 ]; then
  log "Refilling AFK plan"
  "$MC" queue "$PROJ" "Continue chimera work: pick up where we left off. Read tasks/planning.md and tasks/lessons.md, then make tangible progress on the next priority. Commit + push + render a visualization." >> "$LOG" 2>&1
  "$MC" queue "$PROJ" "Iterate on the equator splicer: if chimera.oxdna already exists, validate it (count nt, scaffolds, bbox, render). If not, build it from splice_candidates.txt." >> "$LOG" 2>&1
  "$MC" queue "$PROJ" "Try a NEW chimera variant nobody has explored yet (different dome, different hemisphere R, different splice strategy). Document, render, commit." >> "$LOG" 2>&1
  "$MC" afk "$PROJ" "Continue chimera DNA origami work. Hemisphere + dome + equator splice is the goal. Be liberal with tokens, generate visualizations for every step, commit + push frequently." >> "$LOG" 2>&1
  log "Refilled queue with 3 tasks + new AFK seed"
else
  log "AFK healthy: $PENDING pending"
fi
