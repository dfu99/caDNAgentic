#!/bin/bash
# Long unattended orchestration for the PI's 2026-07-20 directives:
#   1) MD-relax EVERY design (fill the itemized report's Relaxed column) -- idempotent.
#   2) Thorough 1:1 Qwen (qwen3:4b) run over the full 88-shape benchmark.
#   3) Second MD pass to relax any designs Qwen produced.
# Phases run SEQUENTIALLY (not concurrently) to avoid CPU contention / hangs (lesson #253, PI
# hang-sensitivity). Progress markers land in orchestrate.log; a watcher regenerates the 4-way
# report on ORCHESTRATION_COMPLETE.
set -u
ROOT="${CADDNA_REPO:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
LOG=$ROOT/experiments/ab_test_fidelity/orchestrate.log
cd "$ROOT" || exit 1
source ~/miniconda3/etc/profile.d/conda.sh 2>/dev/null || source ~/anaconda3/etc/profile.d/conda.sh 2>/dev/null
conda activate cn24-agentic 2>/dev/null

echo "ORCH_START $(date -Is)" | tee "$LOG"

echo "PHASE1_MD_START $(date -Is)" | tee -a "$LOG"
bash scripts/relax_ab_fidelity.sh 10 >> "$LOG" 2>&1
echo "PHASE1_MD_DONE $(date -Is) relaxed=$(find experiments/ab_test_fidelity -name relaxed.conf | wc -l)" | tee -a "$LOG"

echo "PHASE2_QWEN_START $(date -Is)" | tee -a "$LOG"
python3 scripts/run_ollama_bench.py all >> "$LOG" 2>&1
echo "PHASE2_QWEN_DONE $(date -Is)" | tee -a "$LOG"

echo "PHASE3_MD2_START $(date -Is)" | tee -a "$LOG"
bash scripts/relax_ab_fidelity.sh 10 >> "$LOG" 2>&1
echo "PHASE3_MD2_DONE $(date -Is) relaxed=$(find experiments/ab_test_fidelity -name relaxed.conf | wc -l)" | tee -a "$LOG"

echo "ORCHESTRATION_COMPLETE $(date -Is)" | tee -a "$LOG"
