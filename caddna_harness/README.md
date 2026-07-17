# caddna_harness

Installable front-end for **agentic DNA-origami generation _and_ evaluation**. Type a
natural-language shape → get a DNA structure, **with the exact token/$ cost of generating it
measured**, then run the same downstream pipeline the A/B benchmark uses: objective shape
fidelity, oxDNA relaxation, rendering, and the canonical reports.

This is the standalone, installable version of the pipeline that otherwise runs as an
in-session Claude Code Workflow (`scripts/benchmark_workflow.js`). Same prompts, same emitters,
same fidelity gate, same reports — as software you can `pip install` and script.

## Install

```bash
pip install -e .                 # from this repo (pulls numpy/scipy/matplotlib)
# generation needs the Claude CLI on PATH (subscription auth) — no ANTHROPIC_API_KEY required
```

## The generation backends

| backend | what it is | cost | needs |
|---------|-----------|-----:|-------|
| **`agent`** (default) | the **parity path**: a full headless `claude -p` code-writing agent (Bash/Write/Read) writes + runs + debugs the emitters until a valid design is on disk — the *same regime the A/B uses*. Exact cost comes from the CLI result JSON (`total_cost_usd` + per-model `modelUsage`). | measured, **billed to the subscription** | Claude CLI |
| `local` | no-LLM keyword router straight to one emitter | 0 (no model call) | — |
| `sdk` | thin Anthropic tool-use loop (parameter-picking only) | measured via `response.usage` | `anthropic` + `ANTHROPIC_API_KEY` |

The **`agent`** backend is the one the PI asked for: it measures the cost of the *code-writing*
generation regime (the model authors emitter code), not just a cheap parameter pick, and it runs
on the Claude **subscription with no API key** — strictly better token accounting than the
path-based attribution the workflow post-processing had to reconstruct (lesson #252).

**Verified end-to-end** (2026-07-17): `pipeline "a sphere, 30 nm diameter" --model opus` →
agent chose DNAxiS `--full`, built a 2163 bp scaffold sphere, hull-IoU **0.834 OK**, rendered a
still — **44 s, $0.294** (Opus code-writing: 1033 output tok + 147k cache-read of the CC context).

## Use

```bash
# one shape, metered, exported
caddna-gen gen "Make a sphere, 40 nm diameter" --model opus --export oxdna,pdb

# one shape end-to-end: gen -> hull fidelity -> (optional) oxDNA relax -> render
caddna-gen pipeline "a 30 nm sphere" --shape sphere --aspect 1.0 --relax --video

# the Fable-vs-Opus A/B over the formalized benchmark corpus (fills the gaps in the tree)
caddna-gen ab --shapes sphere_30nm,poly_octahedron --models fable,opus
caddna-gen ab --only-missing --workers 4

# evaluate / relax / render / report on existing designs
caddna-gen fidelity experiments/ab_test_fidelity/opus/sphere_30nm --shape sphere --aspect 1.0
caddna-gen relax experiments/ab_test_fidelity/opus/sphere_30nm      # or: relax --batch
caddna-gen render <design_dir> --video
caddna-gen report --experiment ab_fidelity --verdict

# repeatability / robustness study, and raw cost pricing
caddna-gen repeat "Make an octahedron ~50 nm" --trials 5
caddna-gen cost --model claude-fable-5 --in 1200 --out 800
```

```python
from caddna_harness import generate, ab, pipeline, fidelity, oxdna, viz, report
r = generate("Make a sphere, 40 nm diameter", backend="agent", model="opus")
print(r.scaffold_nt, r.cost["cost_usd"])                    # exact, billed to the subscription

ab.run_ab(["sphere_30nm", "poly_octahedron"], models=("fable", "opus"))  # the A/B, as software
pipeline.run("a 30 nm sphere", shape="sphere", aspect=1.0, relax=True)    # one shape, every stage
fidelity.evaluate(r.design_dir, shape="sphere", aspect=1.0)               # objective hull-IoU
```

## Modules (each stage the benchmark runs, reusable)

| module | stage | reuses |
|--------|-------|--------|
| `agent` | headless `claude -p` code-writing agent + exact cost accounting | Claude CLI |
| `generate` | prompt → design (`agent` / `local` / `sdk` backends) | the verified emitters |
| `ab` | Fable-vs-Opus A/B over the benchmark corpus (Python port of `benchmark_workflow.js`) | `scripts/benchmark.py` |
| `fidelity` | objective convex-hull side-silhouette IoU (the PI's method) | `scripts/hull_fidelity.py` |
| `oxdna` | min→relax (single or idempotent batch), local CPU oxDNA | `scripts/relax_ab_fidelity.sh` |
| `viz` | still renders + MD trajectory video | `design_infographic`, `render_traj_video.py` |
| `report` | the fixed 7-column design-infographic PDF + A/B verdict figure | `design_infographic.py`, `ab_fidelity_summary.py` |
| `pipeline` | one shape end-to-end (gen → fidelity → relax → render) | all of the above |
| `core` | `CostMeter` + `GenResult` (prices any usage; Fable = 2× Opus premium tier) | `pricing.json` |
| `permute` / `study` | diction permutations + repeatability/robustness runner | — |

## What it measures

`agent` generation returns the **billed** cost of that structure (`cost["cost_usd"]`, from the
CLI's own `total_cost_usd`) plus the token breakdown. `fidelity.evaluate` returns the objective
hull-IoU (> 0.72 == correct silhouette). `scaffold_nt` is the **single scaffold strand length**
(not the 2× dsDNA count). MD is deliberately **decoupled** from generation — the agent writes
`design.oxdna`/`.top` only; relaxation runs afterward as an idempotent batch (workflows die on
session teardown; long MD oversubscribes the box — planning 2026-07-15).

## Export

| format | status | note |
|--------|--------|------|
| `oxdna` | native | the emitters already produce oxDNA; open in oxView |
| `pdb`   | via tacoxDNA `oxDNA_PDB.py` | atomistic; interoperable bridge |
| `cadnano` | n/a for curved/mesh designs | cadnano is a square/honeycomb *lattice* editor; DNAxiS/wireframe geometry has no faithful lattice JSON |
