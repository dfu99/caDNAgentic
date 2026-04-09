# Planning -- caDNAgentic

## Current Priorities

1. **setup.sh** -- Create setup script that pulls pinned commits of cadnano2, oxDNA, tacoxDNA, autobreak, DAEDALUS, PERDIX, dnaxis, talos
2. **Public README** -- Public-facing README describing the orchestrator vision, setup instructions, usage examples
3. **Package structure** -- Set up as installable Python package if needed

## Context

caDNAgentic is the agentic front-end interface for DNA nanostructure design. It
orchestrates multiple external repos (cadnano2, oxDNA, tacoxDNA, autobreak,
DAEDALUS, PERDIX, dnaxis, talos) at pinned commit hashes, providing a single
natural-language interface for end-to-end DNA origami design.

Spun off from `cadnano2-agentic` — GUI, training infrastructure (RLVR, trajectories),
and paper work stay there. Domain knowledge (honeycomb internals, oxDNA params,
PCA analysis, template extension) was migrated here.

## Recently Completed

- **Knowledge migration (2026-04-05)**: Expanded lessons.md from 14 to 51 entries.
  Migrated: honeycomb grid internals, template extension patterns, JSON manipulation
  pitfalls, oxDNA/tacoxDNA params, PCA shape analysis, autobreak integration,
  cadnano internals. Expanded CLAUDE.md with external dependency table, oxDNA/PCA/
  autobreak reference sections.
- **Initial migration (2026-04-04)**: Migrated 10 tools, 2 templates, 9 verified
  designs from cadnano2-agentic. Reproduction test: all 6 reproducible designs
  match stored versions byte-for-byte.
