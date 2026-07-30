#!/usr/bin/env bash
# refresh_status.sh — run the STANDALONE NATIVE 89-point benchmark on the current repo code and
# regenerate BENCHMARK_STATUS.md. Pure/offline (no LLM, no cost, no network): this is the "regularly
# updated context" that keeps the dev-loop prompt fresh. Safe to run anytime, by hand or from cron.
set -euo pipefail

REPO="${CADDNA_DEV_REPO:-/Users/dan/code/caDNAgentic-harness}"
DEV="$REPO/scripts/dev_loop"
BENCH_OUT="$DEV/benchmark_out"
STATUS_MD="$REPO/BENCHMARK_STATUS.md"
CONDA_ENV="${CADDNA_CONDA_ENV:-cn24-agentic}"
# native-only availability: point CADDNA_REPO at an EMPTY dir so external tool backends are filtered
# out and the benchmark measures the pure-Python native engine (what a stranger's install has).
EMPTY_REPO="$DEV/.empty_repo"; mkdir -p "$EMPTY_REPO"

run_py() {   # run python in the project env with the REPO code, native-only tool availability
  conda run -n "$CONDA_ENV" env \
    PYTHONPATH="$REPO" CADDNA_REPO="$EMPTY_REPO" CADDNA_CORPUS="$REPO/benchmark/corpus.json" \
    MPLBACKEND=Agg python "$@"
}

echo "[refresh] $(date '+%F %T')  benchmark (native-only) on $REPO"
run_py -m caddna_harness.cli benchmark --out "$BENCH_OUT" --budget 60 >/dev/null 2>>"$DEV/logs/benchmark.err" || {
  echo "[refresh] benchmark FAILED (see logs/benchmark.err)"; exit 1; }

run_py "$DEV/render_status.py" "$BENCH_OUT" "$STATUS_MD" "$REPO"
echo "[refresh] BENCHMARK_STATUS.md updated"
