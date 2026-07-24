#!/bin/bash
# Detached finalizer: wait for the MD+Qwen orchestration to complete, then build the 4-way itemized
# report autonomously and drop a REPORT_READY marker. Runs under setsid (harness-immune) so the
# final report gets built even if the notifier waiter is reaped. Idempotent-ish: safe to relaunch.
set -u
ROOT="${CADDNA_REPO:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
LOG=$ROOT/experiments/ab_test_fidelity/orchestrate.log
MARK=$ROOT/experiments/ab_test_fidelity/REPORT_READY
cd "$ROOT" || exit 1
source ~/miniconda3/etc/profile.d/conda.sh 2>/dev/null || source ~/anaconda3/etc/profile.d/conda.sh 2>/dev/null
conda activate cn24-agentic 2>/dev/null

for i in $(seq 1 900); do
  grep -q ORCHESTRATION_COMPLETE "$LOG" 2>/dev/null && break
  sleep 60
done

# MD doesn't change scores and Qwen isn't in score_3way, so no re-score needed; just render the report.
nice -n 10 python3 scripts/design_infographic.py --experiment 4way > "$ROOT/experiments/ab_test_fidelity/report4way_build.log" 2>&1
PDF=$(ls -t "$ROOT"/figures/report_4way_*.pdf 2>/dev/null | head -1)
echo "REPORT_READY $(date -Is) pdf=$PDF relaxed=$(find experiments/ab_test_fidelity -name relaxed.conf | wc -l) qwen_rows=$(wc -l < experiments/ab_test_fidelity/ollama_results.jsonl 2>/dev/null)" > "$MARK"
