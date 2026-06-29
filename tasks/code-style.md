# Code Style — Stub

**Canonical source:** `/home/dan/Documents/code/development/global/code-style.md`

All code-style rules live there. This file is a pointer; do not edit it. Edit the canonical and the change propagates on next read.

For **caDNAgentic**, apply:

- All Core Rules from the canonical file.
- the **research-gpu** overlay (CPU-only by default, greppable training output, `mc runpod` for RunPod GPU node discovery). NOTE: PACE/SLURM access was removed 2026-06; RunPod is the GPU compute path now (the canonical overlay's "PACE SLURM rules" no longer apply).
