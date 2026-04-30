# Planning -- caDNAgentic

## Current Priorities

ARCHITECTURAL PIVOT 2026-04-23: cadnano substrate is wrong for 3D shapes.
Drop the cadnano-JSON detour. Build the dual-tool pipeline:
hemisphere via `dnaxis`, icosphere via `pyDAEDALUS`, custom equator splicer.

1. **Clear pyDAEDALUS integration debt** -- `np.float` deprecated in numpy
   2.0+, breaks DX_cage_design imports. Patch source across
   `gen_schlegel.py`, `constants.py`, etc. Test on a tetrahedron PLY first.
2. **Clear dnaxis integration debt** -- `app/__init__.py` reads mail config
   from `config.ini` at import; routing modules can't be imported standalone.
   Stub config OR import via importlib bypass. Test on a R=20nm hemisphere.
3. **Side-by-side comparison** -- Feed the same icosphere mesh to both
   tools where overlap exists (dnaxis freeform mode). Document each tool's
   output format and pick which to use per chimera region.
4. **Equator splicer** -- The novel cross-tool technique. Identify nearest-
   neighbor pairs of dnaxis top-ring helix endpoints to pyDAEDALUS base-
   pentagon vertex endpoints; emit a short ssDNA crossover bridge per pair
   to fuse the two scaffolds into one continuous M13 / p8064 strand.
5. **Public README** -- Still pending. Describe orchestrator vision, setup,
   usage examples, and chimera experiment.
6. **Package structure** -- Pending. Make caDNAgentic pip-installable.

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

- **Architectural pivot (2026-04-23 to -24)**: PI directive to drop cadnano
  -> tacoxDNA -> oxDNA route. Cadnano honeycomb lattice doesn't fit 3D
  shapes; tacoxDNA crashed on the chimera. Cloned `dnaxis` and
  `pyDAEDALUS` to `.repos/`, surveyed library entry points. Updated
  CLAUDE.md to reflect full scope (multi-tool integration, novel-technique
  discovery). Established dual-tool architecture plan.
- **Chimera AFK pipeline (2026-04-23)**: 4-stage autonomous run produced
  .oxdna + .top files for V14 freq-2 R=20 + p8064. Literal success criterion
  met. Design is a prototype with 5 documented caveats (see
  `experiments/chimera_v0/AFK_PROGRESS.md` Final Assessment section): broken
  scaffold connectivity, arc-segment hemisphere helices, placeholder sequence,
  placeholder orientations, dome-only staples. Pipeline tools all live in
  `experiments/chimera_v0/`: `scaffold_to_cadnano.py`, `place_staples.py`,
  `emit_oxdna.py`. PIVOT supersedes most of these as throwaway prototypes.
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
