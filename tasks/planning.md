# Planning -- caDNAgentic

## Current Priorities (refreshed 2026-05-05 post-audit)

POST-PIVOT STATE: dnaxis hemisphere + pyDAEDALUS J34 dome both produce real
.oxdna. Both integration debts cleared. The chimera is one Python script
(splicer) away from existing as a single oxDNA-loadable file.

1. **SHIP — Equator splicer** (`splice_chimera.py`). Load both halves, pick a
   sub-Angstrom splice pair from `splice_candidates.txt`, break+reconnect the
   two scaffold loops into one, merge `.top`+`.conf` with renumbered strand
   IDs. Output: `iterations/chimera_spliced/chimera.{oxdna,top}`. Verify with
   single-scaffold check, total-nt budget, no-collision check.
2. **Backfill objectives.yaml** with O5+ (first real .oxdna 2026-05-02, J34,
   hemisphere, orientation+splice candidates 2026-05-05). The most important
   results of the project aren't logged.
3. **Move dead cadnano-era code** (`emit_oxdna.py`, `scaffold_to_cadnano.py`,
   `place_staples.py`) to `experiments/chimera_v0/deprecated/`.
4. **Move empty iteration dirs** (`j34_pyd`, `trunc_icosa_pyd`, `v14_*_pyd`) to
   `iterations/_attempted/`. Active list = directories with real `.oxdna`.
5. **First oxDNA simulation** on `chimera.oxdna` once spliced (1e5 steps,
   staged backbone force, John thermostat). Confirm structure holds.
6. **Tests** — `tests/` with pytest stubs for emit_hemisphere_dnaxis (R=20),
   pyDAEDALUS pipeline (tetrahedron PLY round-trip), splice integrity.
7. **Public README** — Describe orchestrator vision, setup, chimera example.
8. **Package structure** — Pip-installable.

## Active Experiment

`chimeric-sphere-dodecahedron` branch.
- 12+ R-sweep + alt-dome variants queued via `mc afk` (running now)
- Watchdog: `scripts/afk_watchdog.sh` from system crontab (*:17/*:47) +
  in-session cron (*:13/*:43) refill the queue if it empties
- Most recent milestone: R-sweep 5 hemispheres @ R={15,18,20,22,25} nm
  (commit pending). Closest hemi-vs-J34 nt match is R=25nm at 6636 nt.

## Recently Completed (2026-05)

- 2026-05-05: AUDIT (`tasks/audit-2026-05-05.md`); R-sweep 5 hemispheres;
  hemisphere flipped + 10 splice candidates <0.30 nm apart
- 2026-05-03: dnaxis hemisphere R=20nm `.oxdna` (4494 nt, 60 strands)
- 2026-05-03: J34 pentagonal orthobirotunda dome `.oxdna` (8520 nt, 121 strands)
- 2026-05-02: FIRST REAL `.oxdna`s (tetrahedron 1116 nt, icosahedron 5579 nt)
  via pyDAEDALUS+tacoxDNA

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
