#!/usr/bin/env bash
# provision_pod.sh — local launcher: get a fresh RunPod ready for MD (lesson #219).
#
# Pushes provision_pod_remote.sh to the registry-resolved pod and runs it under nohup
# (so the ~10 min oxDNA build survives an SSH drop). Idempotent on the remote side.
#
# Usage:
#   provision_pod.sh            # launch build in background, print how to watch
#   provision_pod.sh --wait     # launch then stream the build log until it finishes
#   provision_pod.sh --status   # just tail the current provision log
set -euo pipefail

REG="${RUNPOD_REGISTRY:-/home/dan/Documents/code/development/status/runpod-active.json}"
if [ -f "$REG" ]; then
  RUNPOD_HOST="${RUNPOD_HOST:-$(python3 -c "import json;print(json.load(open('$REG'))['host'].split('@')[-1])" 2>/dev/null)}"
  RUNPOD_PORT="${RUNPOD_PORT:-$(python3 -c "import json;print(json.load(open('$REG'))['port'])" 2>/dev/null)}"
  RUNPOD_KEY="${RUNPOD_KEY:-$(python3 -c "import json;print(json.load(open('$REG'))['key'])" 2>/dev/null)}"
fi
RUNPOD_KEY="${RUNPOD_KEY:-$HOME/.ssh/runpod_key}"
SSH="ssh -o ConnectTimeout=15 -o ServerAliveInterval=30 -p $RUNPOD_PORT -i $RUNPOD_KEY root@$RUNPOD_HOST"
SCP="scp -P $RUNPOD_PORT -i $RUNPOD_KEY"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG=/workspace/provision.log

case "${1:-}" in
  --status)
    $SSH "tail -40 $LOG 2>/dev/null || echo 'no provision log yet'"; exit 0 ;;
  --wait)
    WAIT=1 ;;
  "") WAIT=0 ;;
  *) echo "usage: provision_pod.sh [--wait|--status]"; exit 2 ;;
esac

echo "=== push provision script -> $RUNPOD_HOST:$RUNPOD_PORT ==="
$SCP "$HERE/provision_pod_remote.sh" "root@$RUNPOD_HOST:/workspace/provision.sh"
$SSH "chmod +x /workspace/provision.sh"

echo "=== launch build (nohup; survives SSH drop) ==="
$SSH "nohup bash /workspace/provision.sh >$LOG 2>&1 </dev/null & disown; echo launched pid \$!"
sleep 2
$SSH "head -20 $LOG 2>/dev/null || true"

if [ "${WAIT:-0}" = "1" ]; then
  echo "=== waiting for build (polling) ==="
  for _ in $(seq 1 120); do   # up to ~20 min
    sleep 10
    if $SSH "grep -qE 'BUILD_OK|already built|FATAL|FAIL' $LOG 2>/dev/null"; then
      $SSH "tail -25 $LOG"; break
    fi
  done
fi
echo "watch with: bash provision_pod.sh --status"
