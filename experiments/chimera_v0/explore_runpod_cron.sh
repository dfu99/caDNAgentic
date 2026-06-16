#!/usr/bin/env bash
# explore_runpod_cron.sh — cron entrypoint for the GENERALIZED explore queue (PI 2026-06-06).
#
# REWIRED (PI Slack 2026-06-06: "rewire the chimera-explore queue with the generalized strategies
# to create any structure"). This used to drain hemisphere×cap CHIMERA SPLICE PAIRS
# (explore_runpod_cron.py) — one narrow grammar that kept emptying out. It now drives the
# generator-agnostic generation (explore_generation.py over generators.py): every cron fire drains
# generations across ALL families — surfaces of revolution, the 54-mesh wireframe library
# (polyhedra/tori/free-form), and chimeric splices — until the breadth pool is exhausted, the pod
# drops, or the wall-clock budget elapses. Each structure self-delivers a trajectory video + an
# archive entry (video + input oxDNA + sequences; raw traj pruned).
#
# Crontab line (currently */15):
#   */15 * * * * /home/dan/Documents/code/caDNAgentic/experiments/chimera_v0/explore_runpod_cron.sh >> /home/dan/Documents/code/caDNAgentic/logs/explore_cron.log 2>&1
#
# Pod connection comes from the mc registry (development/status/runpod-active.json); update it with
# `mc runpod register root@<host> --port <N> --key ~/.ssh/runpod_key` whenever RunPod reassigns it.
# Stop the queue cleanly:  touch experiments/chimera_v0/explore_daemon.stop
set -uo pipefail
REPO=/home/dan/Documents/code/caDNAgentic
EXP="$REPO/experiments/chimera_v0"
cd "$REPO" || exit 0
mkdir -p "$REPO/logs"

source ~/anaconda3/etc/profile.d/conda.sh 2>/dev/null || \
  source ~/miniconda3/etc/profile.d/conda.sh 2>/dev/null || true
conda activate cn24-agentic 2>/dev/null || true

export SOR_MD_STEPS="${SOR_MD_STEPS:-3e6}"
EXPLORE_MAX_MINUTES="${EXPLORE_MAX_MINUTES:-600}"   # wall-clock budget for one cron invocation

echo "===== explore_runpod_cron (generalized) $(date '+%Y-%m-%d %H:%M:%S') ====="
# single-instance guard: skip if a previous cron invocation is still draining
LOCK="$REPO/logs/.explore_cron.lock"
if [ -e "$LOCK" ] && kill -0 "$(cat "$LOCK" 2>/dev/null)" 2>/dev/null; then
  echo "previous run (pid $(cat "$LOCK")) still active — skipping this fire"
  exit 0
fi
echo $$ > "$LOCK"
trap 'rm -f "$LOCK"' EXIT

count_proposals() { python -c "import json;print(len(json.load(open('$EXP/explore_proposals.json'))))" 2>/dev/null || echo 0; }

# cold start: make sure a proposal batch exists
[ -f "$EXP/explore_proposals.json" ] || python "$EXP/explore_queue.py"

# Drain loop: run generalized generations back-to-back. explore_generation.py evaluates the current
# batch (emit -> MD -> fidelity -> video -> archive+prune) AND re-ingests + regenerates the next
# batch, so we just loop until the next batch is empty (library exhausted) or the budget runs out.
DEADLINE=$(( $(date +%s) + 60 * EXPLORE_MAX_MINUTES ))
n=0
while [ "$(date +%s)" -lt "$DEADLINE" ]; do
  [ -f "$EXP/explore_daemon.stop" ] && { echo "stop file present — halting"; break; }
  np=$(count_proposals)
  if [ "$np" -eq 0 ] 2>/dev/null; then
    python "$EXP/explore_queue.py"            # try to regenerate (breadth may still have seeds)
    np=$(count_proposals)
  fi
  if [ "$np" -eq 0 ] 2>/dev/null; then
    echo "queue drained: every registered generator's pool is exhausted — stopping until a generator is widened"
    break
  fi
  python "$EXP/explore_generation.py"
  rc=$?
  if [ "$rc" -eq 75 ]; then
    echo "another driver holds the generation lock — yielding this fire"; break
  fi
  n=$((n + 1))
  echo "generation $n done (rc=$rc, $(count_proposals) proposals queued for next round)"
done
# Deterministic design cache (PI 2026-06-16): re-index every design from on-disk artifacts so the
# catalog never drifts and nothing is lost to context. Pure function of the iteration dirs.
python "$REPO/design_registry.py" build >/dev/null 2>&1 && echo "design registry re-indexed"
echo "===== done: $n generation(s) this invocation, $(date '+%H:%M:%S') ====="
