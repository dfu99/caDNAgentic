#!/usr/bin/env bash
# explore_runpod_cron.sh — cron entrypoint for hourly chimera exploration.
#
# Installed in crontab (see below). One build+MD-validation step per hour,
# exploring R_eff-matched (hemisphere x cap) splices and validating viable ones
# on the RunPod GPU. The driver never throws and skips cleanly if the pod is down.
#
# Crontab line (minute 30 to avoid the top-of-hour finance job):
#   30 * * * * /home/dan/Documents/code/caDNAgentic/experiments/chimera_v0/explore_runpod_cron.sh >> /home/dan/Documents/code/caDNAgentic/logs/explore_cron.log 2>&1
#
# Pod connection comes from the mc registry (development/status/runpod-active.json);
# update it with `mc runpod register root@<host> --port <N> --key ~/.ssh/runpod_key`
# whenever RunPod reassigns the pod.
set -uo pipefail
REPO=/home/dan/Documents/code/caDNAgentic
cd "$REPO" || exit 0
mkdir -p "$REPO/logs"

# conda env (oxDNA helpers need numpy/scipy/matplotlib)
source ~/anaconda3/etc/profile.d/conda.sh 2>/dev/null || \
  source ~/miniconda3/etc/profile.d/conda.sh 2>/dev/null || true
conda activate cn24-agentic 2>/dev/null || true

# Widen the R_eff-match window past the ~2 nm routability guideline: the splicer
# still enforces its own 5 nm V14 pre-flight, and MD is the real arbiter of
# whether a marginal-radius splice holds (measure, don't pre-reject). This turns
# 2 hemi-pairs into 5, keeping the hourly sweep productive instead of exhausted.
export EXPLORE_DR_THRESH="${EXPLORE_DR_THRESH:-3.0}"

echo "===== explore_runpod_cron $(date '+%Y-%m-%d %H:%M:%S') ====="
# single-instance guard: skip if a previous run is still going
LOCK="$REPO/logs/.explore_cron.lock"
if [ -e "$LOCK" ] && kill -0 "$(cat "$LOCK" 2>/dev/null)" 2>/dev/null; then
  echo "previous run (pid $(cat "$LOCK")) still active — skipping this hour"
  exit 0
fi
echo $$ > "$LOCK"
trap 'rm -f "$LOCK"' EXIT

python "$REPO/experiments/chimera_v0/explore_runpod_cron.py"
echo "===== done $(date '+%H:%M:%S') ====="
