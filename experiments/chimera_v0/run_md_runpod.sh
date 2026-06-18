#!/usr/bin/env bash
# run_md_runpod.sh — local launcher for the PI oxDNA MD-validation on RunPod.
#
# WHY: the local CUDA driver/runtime is mismatched (oxDNA aborts with
# "cudaGetDeviceCount FAILED"), so the PI's CUDA MD-on-DNA2 protocol cannot run
# locally -- only a slow CPU fallback. RunPod gives a working CUDA GPU.
#
# WHAT: pushes the remote protocol + a chimera design to the pod, runs
# CPU-min -> CUDA-MD-relax (DNA2), and pulls the md_pi/ results back so the
# local analyzers (analyze_disassociation.py, render_md_trajectory.py) can run.
#
# Pod connection is ephemeral -- RunPod reassigns host/port when a pod restarts.
# Override via env vars; defaults are the pod active 2026-05-27.
#
# Usage: run_md_runpod.sh <design_dir> [relax_steps] [box] [min_steps]
#   e.g. run_md_runpod.sh experiments/chimera_v0/iterations/chimera_R12_cube_v12_v16_v17
set -euo pipefail

# Serialize GPU access on the single RunPod node: only one MD job at a time, so
# the explore-cron drain loop never collides with a manual confirm/batch run.
# Wait up to 30 min for the lock, else bail (the caller treats it as a failed
# pair and moves on) rather than blocking forever.
_RUNPOD_LOCKDIR=/home/dan/Documents/code/caDNAgentic/logs
mkdir -p "$_RUNPOD_LOCKDIR"
# N-slot GPU semaphore: allow RUNPOD_SLOTS concurrent MD jobs so the GPU stays
# saturated (small oxDNA systems use ~0.5GB each; a few fit on one card).
# Default 1 = original serial behaviour. Acquire the first FREE slot non-blocking;
# if all are busy, wait up to 30 min for slot 0.
_RUNPOD_SLOTS="${RUNPOD_SLOTS:-1}"
_got=0
for _s in $(seq 0 $((_RUNPOD_SLOTS-1))); do
  exec 9>"$_RUNPOD_LOCKDIR/.runpod_md.lock.$_s"
  if flock -n 9; then _got=1; break; fi
done
if [ "$_got" = 0 ]; then
  exec 9>"$_RUNPOD_LOCKDIR/.runpod_md.lock.0"
  if ! flock -w 1800 9; then
    echo "run_md_runpod: all $_RUNPOD_SLOTS GPU slots busy — skipping" >&2
    exit 75
  fi
fi

# Resolve the pod from the Mission Control registry (mc runpod register ...),
# so this survives RunPod reassigning host/port. Env vars override; literal
# defaults are the last resort.
REG="${RUNPOD_REGISTRY:-/home/dan/Documents/code/development/status/runpod-active.json}"
if [ -f "$REG" ]; then
  RUNPOD_HOST="${RUNPOD_HOST:-$(python3 -c "import json;print(json.load(open('$REG'))['host'].split('@')[-1])" 2>/dev/null)}"
  RUNPOD_PORT="${RUNPOD_PORT:-$(python3 -c "import json;print(json.load(open('$REG'))['port'])" 2>/dev/null)}"
  RUNPOD_KEY="${RUNPOD_KEY:-$(python3 -c "import json;print(json.load(open('$REG'))['key'])" 2>/dev/null)}"
fi
RUNPOD_HOST="${RUNPOD_HOST:-213.173.102.150}"
RUNPOD_PORT="${RUNPOD_PORT:-16665}"   # PI 2026-06-02 volume-increase restart (was 22683)
RUNPOD_KEY="${RUNPOD_KEY:-$HOME/.ssh/runpod_key}"
SSH_E="ssh -o ConnectTimeout=15 -o ServerAliveInterval=30 -p $RUNPOD_PORT -i $RUNPOD_KEY"
SSH="$SSH_E root@$RUNPOD_HOST"
SCP="scp -P $RUNPOD_PORT -i $RUNPOD_KEY"
REMOTE="root@$RUNPOD_HOST"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

DIR="${1:?usage: run_md_runpod.sh <design_dir> [relax_steps] [box] [min_steps]}"
STEPS="${2:-1e7}"; BOX="${3:-80}"; MIN="${4:-1e4}"
DIR="$(cd "$DIR" && pwd)"
NAME="$(basename "$DIR")"
CONF="$DIR/chimera.oxdna"; [ -f "$CONF" ] || CONF="$DIR/chimera.conf"
[ -f "$DIR/chimera.top" ] && [ -f "$CONF" ] || { echo "ERROR: need chimera.top + chimera.oxdna/conf in $DIR"; exit 2; }

RDIR="/workspace/runs/$NAME"
echo "=== [1/4] push protocol + design -> $REMOTE:$RDIR ==="
$SSH "mkdir -p $RDIR"
# NOTE: RunPod /workspace is a networked FS that rejects chown -> scp (no attr
# preservation), not 'rsync -a' which fails with "chown ... not permitted".
$SCP "$HERE/run_md_runpod_remote.sh" "$REMOTE:/workspace/run_md.sh"
$SSH "chmod +x /workspace/run_md.sh"
$SCP "$DIR/chimera.top" "$CONF" "$REMOTE:$RDIR/"

echo "=== [2/4] run PI MD protocol on RunPod GPU (steps=$STEPS box=$BOX) ==="
$SSH "nvidia-smi --query-gpu=name --format=csv,noheader; bash /workspace/run_md.sh $RDIR $STEPS $BOX $MIN"

# Fresh RunPod containers (e.g. after a volume resize / pod restart) often ship
# WITHOUT rsync, which silently breaks the pull below with "rsync: command not
# found" on the remote -> MD runs but no results come back (PI 2026-06-02 restart
# burned an hour of GPU this way). Install it once if missing; cheap + idempotent.
$SSH 'command -v rsync >/dev/null 2>&1 || { apt-get update -qq && apt-get install -y -qq rsync; } >/dev/null 2>&1 || true'

echo "=== [3/4] pull md_pi/ results back -> $DIR/md_pi ==="
# pull TO local (local FS allows chown, so rsync -a is fine here); trailing
# slash on source copies contents; --delete clears any stale local md_pi files.
mkdir -p "$DIR/md_pi"
rsync -az --delete -e "$SSH_E" "$REMOTE:$RDIR/md_pi/" "$DIR/md_pi/"

# Free the pod /workspace volume after the pull: the trajectory is now safely
# local, but the remote copy (~400 MB) accumulates across runs and exceeds the
# volume quota, silently failing later runs with "scp: close remote: Failure"
# (recurring fill diagnosed by PI 2026-06-01). Drop the big trajectories on the
# pod; keep the tiny relax_last.conf + logs + energy as a lightweight record.
$SSH "rm -f '$RDIR/md_pi/traj_relax.dat' '$RDIR/md_pi/traj_min.dat'" 2>/dev/null || true

echo "=== [4/4] done. analyze locally: ==="
echo "  python experiments/chimera_v0/analyze_disassociation.py --dir $DIR/md_pi --json $DIR/md_pi/disassoc.json"
echo "  python experiments/chimera_v0/render_md_trajectory.py --dir $DIR/md_pi --out <fig_prefix>"
