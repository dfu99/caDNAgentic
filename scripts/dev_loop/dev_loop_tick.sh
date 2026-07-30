#!/usr/bin/env bash
# dev_loop_tick.sh — ONE autonomous development tick, safe to run from cron.
#
# Each tick: refresh the benchmark context, then (if ARMED) run a headless `claude -p` inside an
# ISOLATED git worktree to close the next gap. The SHELL — not the model — is the arbiter: a tick's
# work is merged into ledger-architecture ONLY if the native benchmark coverage strictly increases
# and no previously-passing shape regresses. Otherwise the worktree is discarded. Never touches main,
# never pushes.
#
# Guardrails: single-instance lock · STOP kill switch · iteration cap · per-tick timeout ·
# stdin</dev/null (load-bearing: `claude -p` appends inherited stdin) · feature-branch-only · no push.
#
# STOP IT ANYTIME:  touch scripts/dev_loop/STOP     (halts at the next tick)
#                   crontab -e  and remove the line (removes the schedule)
set -uo pipefail

REPO="${CADDNA_DEV_REPO:-/Users/dan/code/caDNAgentic-harness}"
DEV="$REPO/scripts/dev_loop"
LOGS="$DEV/logs"; mkdir -p "$LOGS" "$DEV/worktrees"
BRANCH="ledger-architecture"
CONDA_ENV="${CADDNA_CONDA_ENV:-cn24-agentic}"
MAX_TICKS="${CADDNA_MAX_TICKS:-60}"        # hard cap on total autonomous ticks (reset by deleting tick_count)
TICK_TIMEOUT="${CADDNA_TICK_TIMEOUT:-2400}" # seconds a single claude tick may run
MODEL="${CADDNA_DEV_MODEL:-opus}"
TS="$(date '+%Y%m%d-%H%M%S')"
TLOG="$LOGS/tick-$TS.log"

# --- make cron's minimal environment usable: PATH + conda ---
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:$PATH"
for base in "$HOME/miniconda3" "$HOME/anaconda3" "$HOME/miniforge3" "$HOME/mambaforge"; do
  [ -f "$base/etc/profile.d/conda.sh" ] && . "$base/etc/profile.d/conda.sh" && break
done

log() { echo "[$(date '+%F %T')] $*" | tee -a "$TLOG"; }

# portable timeout: macOS ships neither `timeout` nor `gtimeout`; fall back to a perl alarm.
run_timeout() {  # run_timeout SECONDS cmd...
  local secs="$1"; shift
  if command -v timeout  >/dev/null 2>&1; then timeout  "$secs" "$@"
  elif command -v gtimeout >/dev/null 2>&1; then gtimeout "$secs" "$@"
  else perl -e '$s=shift; $p=fork; if(!$p){exec @ARGV or exit 127} $SIG{ALRM}=sub{kill "TERM",$p; exit 124}; alarm $s; waitpid $p,0; exit($?>>8)' "$secs" "$@"; fi
}

# --- single-instance lock (macOS has no flock; mkdir is atomic) ---
LOCK="$DEV/.tick.lock"
if ! mkdir "$LOCK" 2>/dev/null; then echo "[tick] another tick is running; skip"; exit 0; fi
trap 'rmdir "$LOCK" 2>/dev/null' EXIT

# --- kill switch + iteration cap ---
if [ -f "$DEV/STOP" ]; then log "STOP present -> halt"; exit 0; fi
CNT_FILE="$DEV/tick_count"; N="$(cat "$CNT_FILE" 2>/dev/null || echo 0)"
if [ "$N" -ge "$MAX_TICKS" ]; then log "iteration cap reached ($N/$MAX_TICKS); delete $CNT_FILE to resume"; exit 0; fi
N=$((N+1)); echo "$N" > "$CNT_FILE"
log "=== TICK #$N (cap $MAX_TICKS) ==="

# --- branch guard: only ever operate from the feature branch, never main ---
cur="$(git -C "$REPO" rev-parse --abbrev-ref HEAD 2>/dev/null || echo '?')"
if [ "$cur" != "$BRANCH" ]; then log "repo not on $BRANCH (on $cur) -> refuse"; exit 0; fi

# --- 1. refresh benchmark context (always; safe/offline) ---
if ! bash "$DEV/refresh_status.sh" >>"$TLOG" 2>&1; then log "refresh failed -> abort tick"; exit 1; fi
baseline_ok="$(python3 -c "import json;print(json.load(open('$DEV/benchmark_out/benchmark_summary.json'))['n_ok'])" 2>/dev/null || echo 0)"
log "baseline native coverage: $baseline_ok/89"

# --- 2. autonomous coding step (only if ARMED and claude present) ---
if [ ! -f "$DEV/ARMED" ]; then log "not ARMED (touch $DEV/ARMED to enable coding) -> context-refresh only"; exit 0; fi
if ! command -v claude >/dev/null 2>&1; then log "claude CLI not on PATH -> context-refresh only"; exit 0; fi

TB="dev-loop/tick-$N"; WT="$DEV/worktrees/tick-$N"
git -C "$REPO" worktree remove --force "$WT" 2>/dev/null || true
git -C "$REPO" branch -D "$TB" 2>/dev/null || true
if ! git -C "$REPO" worktree add -b "$TB" "$WT" "$BRANCH" >>"$TLOG" 2>&1; then
  log "worktree add failed -> abort"; exit 1; fi
log "worktree $WT on $TB"

# Run the coder INSIDE the worktree ($WT) so it edits+commits on $TB — the gate then checks the same
# tree. (Earlier bug: claude ran in $REPO and made its OWN rogue worktree; the gate saw an empty $WT.)
# CADDNA_TICK_STUB lets a tick be driven by a no-LLM script instead of claude (deterministic testing).
if [ -n "${CADDNA_TICK_STUB:-}" ] && [ -x "${CADDNA_TICK_STUB}" ]; then
  log "running STUB coder $CADDNA_TICK_STUB in $WT (no LLM)"
  ( cd "$WT" && run_timeout "$TICK_TIMEOUT" "$CADDNA_TICK_STUB" ) >>"$TLOG" 2>&1
  log "stub coder exit: $?"
else
  # headless claude in the worktree. --dangerously-skip-permissions + stdin</dev/null mirror the
  # harness's own agent invocation (caddna_harness/agent.py); the model implements + commits on $TB.
  log "running claude tick (model $MODEL, timeout ${TICK_TIMEOUT}s) in $WT ..."
  ( cd "$WT" && run_timeout "$TICK_TIMEOUT" claude -p "$(cat "$DEV/dev_prompt.md")" \
      --model "$MODEL" --output-format json --dangerously-skip-permissions </dev/null ) >>"$TLOG" 2>&1
  log "claude tick exit: $?"
fi

# --- 3. SHELL arbitrates the merge ---
# (a) the tick must have actually COMMITTED work on $TB — this guards against a phantom benchmark +1
#     landing a no-op (a tick that changed nothing can never merge, regardless of scoring noise).
commits="$(git -C "$WT" rev-list --count "$BRANCH..$TB" 2>/dev/null || echo 0)"
if [ "${commits:-0}" -eq 0 ]; then
  verdict="BLOCK"; log "tick committed nothing on $TB -> BLOCK (no work to merge)"
else
  # (b) benchmark the worktree; require strict coverage increase + zero regression vs the pre-tick baseline
  log "tick committed $commits change(s) on $TB; gating ..."
  verdict="$(conda run -n "$CONDA_ENV" env PYTHONPATH="$WT" \
      CADDNA_REPO="$DEV/.empty_repo" CADDNA_CORPUS="$WT/benchmark/corpus.json" MPLBACKEND=Agg \
      python "$DEV/gate.py" "$WT" "$DEV/benchmark_out/benchmark_results.jsonl" 2>>"$TLOG" | grep -Eo 'MERGE|BLOCK' | tail -1)"
  [ -n "$verdict" ] || verdict="BLOCK"
fi
log "gate verdict: $verdict"

if [ "$verdict" = "MERGE" ]; then
  if git -C "$REPO" merge --no-edit "$TB" >>"$TLOG" 2>&1; then
    log "MERGED $TB into $BRANCH (coverage improved, no regression). NOT pushed."
  else
    log "merge conflict -> abort merge"; git -C "$REPO" merge --abort 2>/dev/null || true
  fi
else
  echo "[$TS] tick #$N target-gate=$verdict baseline=$baseline_ok — not merged" >> "$LOGS/blocked.log"
  log "no merge (verdict $verdict). worktree discarded."
fi

# --- cleanup: drop the worktree and prune the tick branch (its commit lives on $BRANCH once merged) ---
git -C "$REPO" worktree remove --force "$WT" 2>/dev/null || true
git -C "$REPO" branch -D "$TB" 2>/dev/null || true
bash "$DEV/refresh_status.sh" >>"$TLOG" 2>&1 || true    # refresh context post-merge
log "=== TICK #$N done ==="
