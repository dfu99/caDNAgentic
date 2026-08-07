#!/usr/bin/env bash
# selfplay_agent.sh — one hourly iteration of the staple-optimization self-play loop, for the launchd
# agent (com.cadnagentic.selfplay). Runs one round of autobreak-vs-native head-to-head with the GPU MD
# arbiter, appends to the results ledger, and logs. Pod connection is read from ~/.cadnagentic/runpod.json
# (update that file when the pod restarts — no need to touch the agent).
#
# Env overrides: CADDNA_SELFPLAY_PY (python with caddna_harness), CADDNA_AUTOBREAK_PY (cadnano2 env),
# SELFPLAY_WORK (state dir), SELFPLAY_ITERS, SELFPLAY_MD (1/0), SELFPLAY_MD_STEPS.
set -uo pipefail

PY="${CADDNA_SELFPLAY_PY:-/Users/dan/.conda/envs/cn24-agentic/bin/python}"
export CADDNA_AUTOBREAK_PY="${CADDNA_AUTOBREAK_PY:-/Users/dan/.conda/envs/cn24/bin/python}"
REPO="${CADDNA_REPO:-/Users/dan/code/caDNAgentic-harness}"
WORK="${SELFPLAY_WORK:-$HOME/.cadnagentic/selfplay}"
ITERS="${SELFPLAY_ITERS:-30}"
MD_STEPS="${SELFPLAY_MD_STEPS:-100000}"
LOG_DIR="$WORK/logs"; mkdir -p "$LOG_DIR"
STAMP="$(/bin/date -u +%Y%m%dT%H%M%SZ)"
LOG="$LOG_DIR/round_$STAMP.log"

MD_FLAG=""
[ "${SELFPLAY_MD:-1}" = "1" ] && MD_FLAG="--md"

cd "$REPO" || exit 1
export PYTHONPATH="$REPO:${PYTHONPATH:-}"
echo "=== selfplay round $STAMP (work=$WORK iters=$ITERS md=${SELFPLAY_MD:-1}) ===" >>"$LOG"
"$PY" -m caddna_harness.staple_selfplay --work "$WORK" --rounds 1 --iters "$ITERS" \
      $MD_FLAG --md-steps "$MD_STEPS" >>"$LOG" 2>&1
echo "=== done rc=$? ===" >>"$LOG"

# keep the last 200 round logs
ls -1t "$LOG_DIR"/round_*.log 2>/dev/null | tail -n +201 | xargs -I{} rm -f {} 2>/dev/null || true
