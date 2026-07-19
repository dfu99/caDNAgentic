# caDNAgentic design benchmark

The formalized, versioned list of **shapes + prompts** the A/B tests draw from, plus the
**design-strategy catalog** that says *how* each shape can be built. Formalized 2026-07-16 so the
corpus and the "how to render it" instructions live in code/data and harness routines — not in
memory (PI: *"formalize the list of shapes and prompts as a benchmark ... formalize those kinds of
instructions not just in memory, but in harness routines"*).

## Files

| File | What |
|------|------|
| `AB_PROTOCOL.md` | **The repeatable A/B evaluation protocol** — the prompt contract, results-row schema, and model/harness/agent-agnostic run recipe. Read this to evaluate *any* model on the benchmark. |
| `corpus.json` | Canonical benchmark: **88 distinct shapes** (89 rows — `poly_truncated` appears twice; dedupe on `id`), 16 classes, each with `prompt`, `target`, `difficulty`, `primary_strategy`, `alt_strategies`, and (for the fixed cases) a `fix`. Supersedes `scripts/ab_corpus.json`. |
| `strategies.json` | The 4 design strategies (how to build), each with its tool routine, what it's best for, what it *can also* build, and its limits. |
| `../scripts/benchmark.py` | The harness routine. Resolves `(shape, strategy) → concrete command + agent hint`, diffs a run for missing shapes, (re)builds the corpus. |
| `../scripts/benchmark_gen_workflow.py` | Emits the A/B workflow JS for a run's missing shapes, strategy-driven. |

## Shape CLASS vs design STRATEGY (the key idea)

A **class** is *what* to build (an ellipsoid). A **strategy** is *how*:

| Strategy | How | Best for | Can also build |
|----------|-----|----------|----------------|
| `sor_dnaxis` | stack DNA rings along a revolution axis (smooth curved shell) | sphere, ellipsoid, tube, dome, torus | — |
| `mesh_daedalus` | scaffold-route the EDGES of any closed mesh (faceted wireframe) | polyhedra, boxes, letters, organic | **curved shapes as faceted meshes** — a sphere as an icosphere, an **ellipsoid as a scaled icosphere**, a cone with a real sharp apex |
| `raster_oxdna` | parallel duplexes on a lattice + crossovers (solid brick/sheet/bundle) | rectangles, sheets, blocks, cuboids, helix bundles | featured (holed) slabs |
| `chimera_splice` | build sub-shapes with different strategies, splice into one scaffold | chimeras (curved+faceted+straight) | — |

The same shape often has several strategies. **Choosing a non-default one is a first-class,
prompt-able move** and is exactly how the No-Design cases get fixed:

- A **sharp cone** can't route as a DNAxiS surface of revolution (sub-42-bp apex rings hang) → build it as a **faceted mesh** with a real apex.
- A **large / prolate ellipsoid** hangs in DNAxiS (> ~15 rings) → build it as a **scaled icosphere mesh** (the PI's "polyhedral ellipsoid").
- A **block** can be a square lattice or a honeycomb lattice → a within-`raster_oxdna` variation.

## Use

```bash
# (re)build corpus.json from ab_corpus.json + the strategy map
python scripts/benchmark.py build-corpus

# how would I build this shape? (defaults to its primary or no-design-fix strategy)
python scripts/benchmark.py resolve ellip_40_20_20                 # -> mesh_daedalus command + hint
python scripts/benchmark.py resolve sphere_30nm --strategy mesh_daedalus   # force the alternative

# which shapes is a run missing (both models)?
python scripts/benchmark.py missing experiments/ab_test_fidelity

# emit the A/B workflow for those missing shapes, strategy-driven
python scripts/benchmark_gen_workflow.py            # -> scripts/benchmark_workflow.js
```

Then launch `scripts/benchmark_workflow.js` as a Workflow (Fable vs Opus, MD decoupled to
`scripts/relax_ab_fidelity.sh`), and report with the `design-infographic` skill.

## Versioning

`corpus.json` and `strategies.json` carry a `version`. Bump it when shapes/prompts change so old
A/B runs stay comparable. The current benchmark is **v1.0**.
