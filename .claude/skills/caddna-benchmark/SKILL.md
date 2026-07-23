---
name: caddna-benchmark
description: The formalized caDNAgentic design benchmark — the versioned shape+prompt corpus AND the design-strategy catalog (how to build each shape, including non-default renderings like an ellipsoid as a polyhedral mesh). Use whenever adding/running/extending an A/B or capability test, fixing No-Design cases, or when the PI asks to build a shape a specific way (SoR vs mesh vs raster vs chimera). Drive it with scripts/benchmark.py — never re-derive shape lists or tool routines from memory.
---

# caddna-benchmark

The single source of truth for **what** to build (the shape corpus) and **how** to build it (the
design-strategy catalog). Codified in data + harness routines so neither the shape list nor the
"render it this way" instructions live only in memory (PI 2026-07-16).

## The two layers

- **Shape CLASS** — *what*: `benchmark/corpus.json` (89 shapes, 16 classes; `prompt`, `target`, `difficulty`, `primary_strategy`, `alt_strategies`, `fix`). Versioned; supersedes `scripts/ab_corpus.json`.
- **Design STRATEGY** — *how*: `benchmark/strategies.json` (4 strategies). The same class can be built several ways; picking a non-default strategy is a first-class move.

| Strategy | Build method | Best for | Also builds |
|----------|-------------|----------|-------------|
| `sor_dnaxis` | DNA rings on a revolution axis | sphere, ellipsoid, tube, dome, torus | — |
| `mesh_daedalus` | route the edges of a closed mesh | polyhedra, boxes, letters, organic | **curved shapes as facets** — icosphere sphere, **scaled-icosphere ellipsoid**, sharp-apex cone |
| `raster_oxdna` | duplex lattice + crossovers (solid) | rectangles, sheets, blocks, cuboids, bundles | holed slabs; square-vs-honeycomb lattice is a within-strategy knob |
| `chimera_splice` | splice sub-shapes into one scaffold | chimeras | — |

## Always drive it through the routine (do NOT hand-write shape lists)

```bash
python scripts/benchmark.py build-corpus                    # rebuild corpus.json after editing the strategy map
python scripts/benchmark.py resolve <id>                    # -> the shape's default strategy: concrete command + agent hint
python scripts/benchmark.py resolve <id> --strategy mesh_daedalus   # FORCE an alternative rendering (e.g. polyhedral ellipsoid)
python scripts/benchmark.py strategies <id>                 # primary + alternatives for a shape
python scripts/benchmark.py missing <run_root>              # shapes a run hasn't built for both models
python scripts/benchmark_gen_workflow.py                    # -> scripts/benchmark_workflow.js for the missing shapes
```

## Running / extending an A/B (the standard loop)

1. `python scripts/benchmark.py missing experiments/ab_test_fidelity` — see the gap.
2. `python scripts/benchmark_gen_workflow.py` — emit the strategy-driven workflow (Fable vs Opus, MD **decoupled**, `md_ran=false`). Output goes into the SAME current A/B dir; never overwrite an old run — new experiments get a new dir.
3. Launch `scripts/benchmark_workflow.js` with the Workflow tool.
4. When agents finish, `bash scripts/relax_ab_fidelity.sh 8` to fill the relaxed column (idempotent; re-run for stragglers).
5. Report with the **design-infographic** skill (7 fixed columns + objective hull-IoU).

## Fixing No-Design cases = switch strategy

When the default strategy can't route a shape, the fix is almost always the **alternative
strategy**, not a smaller default. `corpus.json` records these in each shape's `fix`:

- `sor_cone` → `mesh_daedalus` (a faceted cone has a real apex; DNAxiS can't route a sharp tip).
- `ellip_40_20_20`, `ellip_25_25_60` → `mesh_daedalus` (prolate/tall ellipsoids hang in DNAxiS; a scaled-icosphere mesh routes fine).

## Rules

- Shape lists and tool routines come from `benchmark.py`, never from memory or a hand-typed list.
- Bump `version` in `corpus.json` / `strategies.json` when shapes or prompts change (keeps old runs comparable).
- A shape's `target`, `difficulty`, and prompt are fixed by the benchmark — don't paraphrase them into an agent prompt; pass them verbatim via `resolve`.
- New strategy? Add it to `strategies.json` + `STRATEGY_MAP` in `benchmark.py`, then `build-corpus`.
