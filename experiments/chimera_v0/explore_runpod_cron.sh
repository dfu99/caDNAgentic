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

# Widen the R_eff-match window to the splicer's own 5 nm V14 pre-flight limit: MD
# is the real arbiter of whether a marginal-radius splice holds (measure, don't
# pre-reject), and the splicer cheaply rejects anything geometrically unviable
# before MD. At 3.0 nm the queue was EXHAUSTED (0 untried pairs / 17 components);
# 5.0 nm unlocks 22 untried pairs — enough to keep the pod saturated for hours.
export EXPLORE_DR_THRESH="${EXPLORE_DR_THRESH:-5.0}"
# Wall-clock budget for one invocation's drain loop (minutes). The loop processes
# pairs back-to-back until the queue drains, the pod drops, or this elapses.
EXPLORE_MAX_MINUTES="${EXPLORE_MAX_MINUTES:-600}"

echo "===== explore_runpod_cron $(date '+%Y-%m-%d %H:%M:%S') ====="
# single-instance guard: skip if a previous run is still going
LOCK="$REPO/logs/.explore_cron.lock"
if [ -e "$LOCK" ] && kill -0 "$(cat "$LOCK" 2>/dev/null)" 2>/dev/null; then
  echo "previous run (pid $(cat "$LOCK")) still active — skipping this hour"
  exit 0
fi
echo $$ > "$LOCK"
trap 'rm -f "$LOCK"' EXIT

# Drain loop: keep the pod busy by processing pairs back-to-back instead of one
# per hour. The python exits 0 after handling a pair (loop again), 3 when the
# candidate queue is drained, 4 on pod-down / hard error. A wall-clock budget
# bounds the invocation so a wedged run can't hold the lock forever.
DEADLINE=$(( $(date +%s) + 60 * EXPLORE_MAX_MINUTES ))
n=0
while [ "$(date +%s)" -lt "$DEADLINE" ]; do
  python "$REPO/experiments/chimera_v0/explore_runpod_cron.py"
  rc=$?
  if [ "$rc" -eq 0 ]; then
    n=$((n + 1)); continue
  fi
  case "$rc" in
    3) echo "queue drained after $n pairs — stopping until next cron fire" ;;
    4) echo "pod down / hard error after $n pairs — stopping" ;;
    *) echo "python rc=$rc after $n pairs — stopping" ;;
  esac
  break
done
echo "===== done: $n pair(s) this invocation, $(date '+%H:%M:%S') ====="
