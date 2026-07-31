# caddna_harness

Installable front-end for **agentic DNA-origami generation _and_ evaluation**. Type a
natural-language shape → get a DNA structure, **with the exact token/$ cost of generating it
measured**, then run the same downstream pipeline the A/B benchmark uses: objective shape
fidelity, oxDNA relaxation, rendering, and the canonical reports.

It ships as a **standalone, `pip install`-able tool**: the default generation path is a pure-Python
**native routing engine** (a clean-room A-trail / geodesic-mesh implementation) that needs no
external binaries, no GPL code, no Rosetta, no PyQt, no MATLAB, and no repo checkout — so a fresh
`pip install` designs polyhedra and surfaces of revolution, gates them with objective shape
fidelity, and reports them, entirely offline. Heavier external backends (DNAxiS, pyDAEDALUS, PERDIX,
TALOS, cadnano) and the metered code-writing agent are **optional** and auto-detected; when their
tools aren't present the router simply uses the native engine (`cadnagentic` `:backends` shows what
is available here).

## Install

Pick your level of "no setup" — none of these need you to create or activate an environment:

```bash
# 1. Self-contained binary — NO Python, NO env, NO deps (like the `claude` native install).
bash packaging/build_standalone.sh      # build once per OS/arch -> dist/cadnagentic
bash packaging/install.sh               # -> ~/.local/bin/cadnagentic (macOS-safe: rm-first + re-sign)
cadnagentic                             # then just run it

# 2. pipx — auto-isolated, one command, `cadnagentic` on your PATH (the `npm i -g` of Python):
pipx install caddna-harness              # (or: pipx install git+https://github.com/dfu99/caDNAgentic.git)

# 3. pip into a venv — for development / hacking on the code:
python -m venv venv && . venv/bin/activate && pip install .
```

Then:
```bash
cadnagentic                      # interactive shell — try "an octahedron", "a 30 nm sphere", "letter 'A'"
cadnagentic gen "a dodecahedron" # one shape, native engine, zero external tools
cadnagentic benchmark            # the 89-point native benchmark
```

Nothing else is required for the native path. The optional `agent` backend additionally needs the
Claude CLI on PATH (subscription auth, no `ANTHROPIC_API_KEY`); `sdk` needs `pip install
caddna-harness[sdk]` + a key; the external-tool backends need their respective repos/binaries.

## The generation backends

| backend | what it is | cost | needs |
|---------|-----------|-----:|-------|
| **`native`** (default) | pure-Python **method ledger**: resolves the prompt to an intent and routes it through the native A-trail engine (+ any locally-available external backend), gated by shape fidelity. Designs polyhedra & surfaces of revolution in-process. | 0 (no model call) | nothing |
| `agent` | the **parity path**: a headless `claude -p` code-writing agent writes + runs + debugs the emitters until a valid design is on disk — the *same regime the A/B uses*. Exact cost from the CLI result JSON. | measured, **billed to the subscription** | Claude CLI + repo emitters |
| `local` | no-LLM keyword router straight to one repo emitter | 0 (no model call) | repo emitters |
| `sdk` | thin Anthropic tool-use loop (parameter-picking only) | measured via `response.usage` | `anthropic` + `ANTHROPIC_API_KEY` |

The **`native`** backend is what makes the tool distributable: it reimplements the published
wireframe methodology (Veneziano DAEDALUS 2016; Jun PERDIX/TALOS 2019) as original code, so there is
no binary to be incompatible and no copyleft to inherit. The **`agent`** backend is the metered
code-writing regime the PI asked for — it measures the cost of the model *authoring* emitter code on
the Claude **subscription with no API key** (lesson #252), and is used when the repo + CLI are present.

**Verified end-to-end** (2026-07-17): `pipeline "a sphere, 30 nm diameter" --model opus` →
agent chose DNAxiS `--full`, built a 2163 bp scaffold sphere, hull-IoU **0.834 OK**, rendered a
still — **44 s, $0.294** (Opus code-writing: 1033 output tok + 147k cache-read of the CC context).

## Use

```bash
# CHAT — talk to a DNA-origami design agent (like Claude Code, for nanostructures):
cadnagentic                                            # bare command -> conversational chat
cadnagentic chat                                       # same, explicit
#   backends, auto-detected: Anthropic SDK (ANTHROPIC_API_KEY + pip install caddna-harness[sdk]),
#   or a local Ollama model (localhost:11434 — no key, no cloud). With neither, it drops to `shell`.
cadnagentic shell                                      # deterministic command shell — NO LLM

# STANDALONE one-shot (native engine — no key, no repo, no external tools):
cadnagentic gen "an octahedron"                        # -> design.oxdna + design.top, fidelity-gated
cadnagentic gen "a 30 nm sphere" --export oxdna,pdb    # native round shape (deformed geodesic mesh)
cadnagentic fidelity <design_dir> --shape octahedron   # objective facet (EGI) / hull-IoU verdict
cadnagentic cost --model claude-fable-5 --in 1200 --out 800

# OPTIONAL metered agent (needs the Claude CLI + repo emitters):
cadnagentic gen "Make a sphere, 40 nm diameter" --backend agent --model opus
cadnagentic pipeline "a 30 nm sphere" --shape sphere --aspect 1.0 --relax --video

# the Fable-vs-Opus A/B over the formalized benchmark corpus (repo-side tooling)
cadnagentic ab --shapes sphere_30nm,poly_octahedron --models fable,opus --only-missing
cadnagentic report --experiment ab_fidelity --verdict
```

`caddna-gen` remains as a back-compat alias for `cadnagentic`.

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
