#!/usr/bin/env bash
# run_iteration.sh — one autonomous iteration of the chimera design loop.
#
# Reads current best params from sweep_results/, mutates them slightly,
# evaluates, renders, logs result, and (if improved) updates the best.
#
# Designed to be called by cron or by the schedule trigger. Each call
# advances the design by one mutation step + records progress.
set -euo pipefail
cd "$(dirname "$0")/../.."

source ~/anaconda3/etc/profile.d/conda.sh
conda activate cn24-agentic 2>/dev/null || true

mkdir -p experiments/chimera_v0/sweep_results renders logs

LOG="logs/chimera_iteration_$(date -u +%Y%m%dT%H%M%SZ).log"
echo "=== Chimera iteration @ $(date -u --iso-8601=seconds) ===" | tee "$LOG"

python experiments/chimera_v0/sweep.py 2>&1 | tee -a "$LOG"

echo "" | tee -a "$LOG"
echo "Latest renders:" | tee -a "$LOG"
ls -lt renders/ | head -5 | tee -a "$LOG"
