#!/usr/bin/env bash
# Batch 2: 39 clean-geometry heterogeneous designs (pre-screened for 0 coincident
# beads to dodge the oxDNA min crash). Backlog is paused, so this gets all 4 GPU slots.
set -u
cd "${CADDNA_REPO:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
export RUNPOD_SLOTS=4
exec python3 scripts/md_notrun_campaign.py --gpu \
  --selection experiments/chimera_v0/figures/mol/sel_hetero2.json \
  --steps 1e6 --workers 4 \
  >> experiments/chimera_v0/md_hetero2_gpu.log 2>&1
