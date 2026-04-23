# Planning -- caDNAgentic

## Current Priorities

1. **Chimera scaffold routing** (branch: `chimeric-sphere-dodecahedron`) --
   Geometric scoring has plateaued at 1.000 (open dome) and 0.94 (V3-V8
   variants). Next step: graduate from pure-geometry mocks to real scaffold
   routing. Implement Hierholzer Eulerian-circuit construction on the
   combined hemisphere+dome graph and emit a scaffold path. This is the
   approach #1 from the original three-pronged plan.
2. **setup.sh** -- DONE 2026-04-19. Pulls pinned commits of all 8 deps.
3. **Public README** -- Still pending. Describe orchestrator vision, setup,
   usage examples, and chimera experiment.
4. **Package structure** -- Pending. Make caDNAgentic pip-installable.

## Active Experiment

`chimeric-sphere-dodecahedron` branch -- autonomous cron loop iterating every
3 hours. 23 iterations completed, 8 top-cap variants explored. Best score 1.000
on R=25nm open dome (iter 9), but score has plateaued -- geometric metric is
saturated. Cron continues to run.

## Context

caDNAgentic is the agentic front-end interface for DNA nanostructure design. It
orchestrates multiple external repos (cadnano2, oxDNA, tacoxDNA, autobreak,
DAEDALUS, PERDIX, dnaxis, talos) at pinned commit hashes, providing a single
natural-language interface for end-to-end DNA origami design.

Spun off from `cadnano2-agentic` -- GUI, training infrastructure (RLVR, trajectories),
and paper work stay there. Domain knowledge (honeycomb internals, oxDNA params,
PCA analysis, template extension) was migrated here.

## Recently Completed

- **Chimera autonomous loop (2026-04-22)**: 23 cron-driven iterations on
  chimera branch. Score plateau hit at 1.000 (open dome) and 0.94 (V3-V8
  variants). Need to move from geometric scoring to scaffold routing.
- **setup.sh + cron infrastructure (2026-04-20)**: setup.sh pulls 8 pinned
  external repos. Remote cron trigger (trig_0189tFwDDu4CdeVv3mAMn7Fp) iterates
  chimera design every 3 hours, commits to branch, pushes to GitHub.
- **GitHub repo + sync (2026-04-19)**: Initial repo published at dfu99/caDNAgentic.
- **Knowledge migration (2026-04-05)**: Expanded lessons.md from 14 to 51 entries.
  Migrated: honeycomb grid internals, template extension patterns, JSON manipulation
  pitfalls, oxDNA/tacoxDNA params, PCA shape analysis, autobreak integration,
  cadnano internals. Expanded CLAUDE.md with external dependency table, oxDNA/PCA/
  autobreak reference sections.
- **Initial migration (2026-04-04)**: Migrated 10 tools, 2 templates, 9 verified
  designs from cadnano2-agentic. Reproduction test: all 6 reproducible designs
  match stored versions byte-for-byte.
