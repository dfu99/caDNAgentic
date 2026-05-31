#!/usr/bin/env bash
# prune_pod_trajectories.sh — clean old MD trajectories on RunPod.
#
# PI Slack 2026-05-31 ("blocked on storage space on RunPod"): /workspace/runs/
# had accumulated 19 GB of traj_relax.dat files from 55 completed cron + manual
# MD runs. Trajectories are reproducible from a re-run (~25 min each on RTX
# 2000 Ada); the analysis JSON + relax_last.conf + figures are already pulled
# down locally and backed up to WD_BLACK. Pruning the pod copies is safe.
#
# This script:
#  - SSHs into the active RunPod (resolves via mc registry, same as run_md_runpod.sh)
#  - removes traj_relax.dat / traj_min.dat from any /workspace/runs/*/md_pi/
#    directory OLDER than --age-hours (default 6h — keeps anything still being
#    analyzed locally, prunes everything else)
#  - reports before/after disk usage
#
# Usage:
#   prune_pod_trajectories.sh [--age-hours N]
#   prune_pod_trajectories.sh --age-hours 0    # prune ALL trajectories regardless of age

set -euo pipefail

AGE_HOURS="${1:-6}"
[[ "$AGE_HOURS" == "--age-hours" ]] && AGE_HOURS="${2:-6}"

REG="${RUNPOD_REGISTRY:-/home/dan/Documents/code/development/status/runpod-active.json}"
if [ -f "$REG" ]; then
  RUNPOD_HOST="${RUNPOD_HOST:-$(python3 -c "import json;print(json.load(open('$REG'))['host'].split('@')[-1])" 2>/dev/null)}"
  RUNPOD_PORT="${RUNPOD_PORT:-$(python3 -c "import json;print(json.load(open('$REG'))['port'])" 2>/dev/null)}"
  RUNPOD_KEY="${RUNPOD_KEY:-$(python3 -c "import json;print(json.load(open('$REG'))['key'])" 2>/dev/null)}"
fi
RUNPOD_HOST="${RUNPOD_HOST:-213.173.102.150}"
RUNPOD_PORT="${RUNPOD_PORT:-22683}"
RUNPOD_KEY="${RUNPOD_KEY:-$HOME/.ssh/runpod_key}"
SSH="ssh -o ConnectTimeout=15 -p $RUNPOD_PORT -i $RUNPOD_KEY root@$RUNPOD_HOST"

# `find -mmin` uses minutes; convert hours
MMIN=$((AGE_HOURS * 60))

echo "=== pod trajectory prune (age > ${AGE_HOURS}h) ==="
$SSH "
  before=\$(du -sh /workspace/runs 2>/dev/null | cut -f1)
  n_before=\$(find /workspace/runs -name 'traj_relax.dat' 2>/dev/null | wc -l)
  if [ ${MMIN} -gt 0 ]; then
    n_pruned=\$(find /workspace/runs -name 'traj_relax.dat' -mmin +${MMIN} -delete -print 2>/dev/null | wc -l)
    find /workspace/runs -name 'traj_min.dat' -mmin +${MMIN} -delete 2>/dev/null
  else
    n_pruned=\$(find /workspace/runs -name 'traj_relax.dat' -delete -print 2>/dev/null | wc -l)
    find /workspace/runs -name 'traj_min.dat' -delete 2>/dev/null
  fi
  after=\$(du -sh /workspace/runs 2>/dev/null | cut -f1)
  n_after=\$(find /workspace/runs -name 'traj_relax.dat' 2>/dev/null | wc -l)
  echo \"before: \$before across \$n_before traj_relax.dat files\"
  echo \"pruned: \$n_pruned files\"
  echo \"after : \$after across \$n_after traj_relax.dat files\"
"
