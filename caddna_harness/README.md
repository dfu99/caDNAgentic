# caddna_harness

Installable front-end for **agentic DNA-origami generation**: type a natural-language
shape, get a DNA structure, **with the token/$ cost of generating it measured**, and
**export to oxDNA / PDB**. Includes a repeatability + prompt-robustness study runner.

## Install

```bash
pip install anthropic          # for the live (SDK) generation backend
pip install -e .               # from this repo
export ANTHROPIC_API_KEY=...   # or: ant auth login
```

## Use

```bash
# generate one structure, measure token cost, export
caddna-gen gen "Make a sphere, 40 nm diameter" --export oxdna,pdb

# repeatability: 5 trials of the same prompt
caddna-gen repeat "Make an octahedron ~50 nm" --trials 5

# repeatability + prompt-robustness over a list of shapes
caddna-gen study --prompts-file shapes.txt --trials 5 --perms 5

# price a raw token usage with the committed pricing table
caddna-gen cost --model claude-opus-4-8 --in 1200 --out 800
```

```python
from caddna_harness import generate, export, CostMeter, permute
r = generate("Make a sphere, 40 nm diameter", backend="sdk", model="claude-opus-4-8")
print(r.scaffold_nt, r.cost)          # scaffold length + {'total_tokens':..., 'cost_usd':...}
export(r.design_dir, "out", formats=["oxdna", "pdb"])
```

## What it measures

`CostMeter` accumulates every API call's `response.usage` across the tool-use loop that
turns a prompt into a design, and prices it in USD from `pricing.json` (Claude list
prices; cache reads ≈0.1×, writes ≈1.25×). `GenResult.cost` is the real cost of that
structure. `scaffold_nt` is the **single scaffold strand length** (not the 2× dsDNA count).

## Backends

- `backend="sdk"` — the shippable path: an Anthropic tool-use loop drives the project's
  verified emitters (`emit_hemisphere_dnaxis`, `emit_mesh_pydaedalus`, `bend_oxdna`).
  Requires the `anthropic` SDK + credentials. **This is the backend that measures real
  token cost.**
- `backend="local"` — a no-LLM keyword router (cost = 0). Exists so validation, export,
  and the study plumbing are runnable/testable without spending tokens.

## Export

| format | status | note |
|--------|--------|------|
| `oxdna` | native | the emitters already produce oxDNA; open in oxView |
| `pdb`   | via tacoxDNA `oxDNA_PDB.py` | atomistic; interoperable bridge |
| `cadnano` | not applicable to curved/mesh designs | cadnano is a square/honeycomb *lattice* editor; DNAxiS/wireframe geometry has no faithful lattice JSON. tacoxDNA converts cadnano→oxDNA, not the reverse. Closing this needs lattice-native emitters that write the cadnano file at design time. |

## Study

`study.run_study(prompts, n_trials, n_perms)` runs, per shape:
- **repeatability** — N identical trials → success rate + variance in scaffold length,
  nt, tokens, and dollars.
- **robustness** — K diction-permutations (same intent, different wording, via
  `permute()`) → success rate + coefficient of variation of scaffold length across
  phrasings.

Writes `study_records.jsonl` (per generation) + `study_summary.json` (per shape).
