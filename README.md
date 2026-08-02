# caDNAgentic

[![standalone](https://img.shields.io/badge/pip_install-standalone-2fe0b8)](https://github.com/dfu99/caDNAgentic)
[![license](https://img.shields.io/badge/license-MIT-7fe081)](https://github.com/dfu99/caDNAgentic)
[![python](https://img.shields.io/badge/python-3.9%2B-6fb2ff)](https://github.com/dfu99/caDNAgentic)
[![native engine](https://img.shields.io/badge/native_engine-no_repo%2Fbinaries-ffcf6b)](https://github.com/dfu99/caDNAgentic)

<!-- Repo card: GitHub's own OpenGraph image — shows the repo URL, ⭐ stars, forks, open issues, and
     contributor avatars natively (no third-party service). The trailing /1 is a cache-buster; bump it
     to force a refresh. Populates with live counts only when the repo is PUBLIC. -->
[![caDNAgentic repo card](https://opengraph.githubassets.com/1/dfu99/caDNAgentic)](https://github.com/dfu99/caDNAgentic)

<!-- Alternative, richer/customizable card (Socialify) — uncomment to use instead of the one above:
[![caDNAgentic](https://socialify.git.ci/dfu99/caDNAgentic/image?description=1&stargazers=1&forks=1&issues=1&owner=1&language=1&theme=Dark)](https://github.com/dfu99/caDNAgentic)
-->

Repo: **https://github.com/dfu99/caDNAgentic**

An agentic front-end for DNA-origami design: a natural-language instruction is turned into a
*verified* DNA-origami structure by orchestrating a stack of pinned CAD tools (cadnano, DNAxiS,
pyDAEDALUS, PERDIX, TALOS, oxDNA, tacoxDNA, autobreak) behind one harness — and a formalized
benchmark that runs the same design task across models.

## What "reproducible" means here

A fresh clone reproduces the **pipeline**, not the exact coordinates. DNA-origami generation has two
layers, and only one is deterministic:

- **Deterministic** — the *pipeline*: which strategy a shape uses, which emitter/router runs, the
  fidelity gate, and the oxDNA relax step. Given the same instruction, **two users run the same
  pipeline** and each get a structurally-valid design. (The routers themselves are deterministic;
  the LLM only *chooses* the strategy.)
- **Not deterministic** — the exact structure: the LLM agent's token stream and per-run emitter
  tolerances mean the coordinates differ slightly run-to-run. That is expected — the goal is the
  same pipeline and a valid structure, not byte-identical output.

So: clone → `bash setup.sh` → the same design pipeline runs for you as for anyone else.

## Install (one command)

```bash
git clone <this repo> && cd caDNAgentic
bash setup.sh            # idempotent; safe to re-run
```

`setup.sh` does everything and verifies itself:

1. **Clones the 8 external tools at pinned commits** into `.repos/` (cadnano2, oxDNA, tacoxDNA,
   pyOrigamiBreak, pyDAEDALUS, PERDIX, dnaxis, TALOS).
2. **Builds oxDNA** → `.repos/oxDNA/build/bin/oxDNA`. CPU by default; pick a GPU with
   `CADDNA_GPU=local bash setup.sh` (or `bash setup.sh --gpu local`) to compile with CUDA against
   the local NVIDIA GPU (arch auto-detected). See **GPU selection** below.
3. **Creates the conda env** `cn24-agentic` from the pinned `environment.yml` and `pip install -e .`
   (puts `caddna-gen` on PATH).
4. **Wires both model backends** (see below).
5. **Runs `scripts/smoke_test.sh`** to confirm the pipeline actually runs.

Prerequisites the script will flag if missing: `git`, `cmake`/`make`, `conda`, and the model backends.

### GPU selection

`setup.sh` picks how oxDNA (the MD relaxation engine) is built/run via `CADDNA_GPU` (or `--gpu`):

| Mode | What it does |
|------|--------------|
| `cpu` *(default)* | CPU-only oxDNA. Portable, no CUDA needed, fine for relaxation of the benchmark structures. |
| `local` / `cuda` / `gpu` | Compiles oxDNA with CUDA against the local NVIDIA GPU (compute arch auto-detected from `nvidia-smi`; falls back to CPU if no GPU/nvcc). Much faster MD on large structures. |
| `remote` | Builds CPU oxDNA locally for design/format work; heavy MD is submitted to a remote **RunPod** GPU pod via `scripts/run_md_runpod.sh` (a separate execution path, not compiled by `setup.sh`). |

```bash
CADDNA_GPU=local bash setup.sh          # or: bash setup.sh --gpu local
# switching modes later: rm -rf .repos/oxDNA/build && CADDNA_GPU=local bash setup.sh
```

So: **local GPU is a build-time choice** (CUDA-compiled binary), **remote GPU is a run-time target**
(RunPod). The design + emitter pipeline is CPU either way — only the MD stage uses the GPU.

## Model backends (two today — not yet one unified harness)

The benchmark is model-agnostic *by contract* (same prompt, swappable backend — `benchmark/AB_PROTOCOL.md`),
but the two backends are currently separate implementations:

| Arm | Backend | Install | Notes |
|-----|---------|---------|-------|
| **Frontier** (opus / fable / sonnet) | Claude Code headless CLI (`claude -p`) | `npm i -g @anthropic-ai/claude-code`, then `claude` to log in | Uses **your own** Anthropic account. The `--model` axis is open across *Claude* models only. |
| **Local** (qwen3:4b) | Ollama, via `caddna_harness/ollama_agent.py` | install [Ollama](https://ollama.com), `ollama pull qwen3:4b` | Fully open/self-contained; no account needed. |

Unifying these onto one loop (an Anthropic-format proxy in front of Ollama, so every model runs the
*identical* agent) is planned — that would make Claude vs. local truly apples-to-apples.

## Run a design

```bash
conda activate cn24-agentic

# LLM agent picks the strategy, then runs the deterministic pipeline (needs a Claude login):
caddna-gen pipeline "a sphere, 30 nm diameter" --model opus

# Or drive the deterministic pipeline directly (no LLM, no account):
python scripts/benchmark.py resolve sphere_50nm        # shape -> strategy + concrete emitter command
python experiments/chimera_v0/emit_hemisphere_dnaxis.py --shape sphere --radius 15 --full --out /tmp/mysphere
```

## The benchmark

- `benchmark/corpus.json` — the shape+prompt corpus (108 shapes, versioned).
- `benchmark/strategies.json` — the 4 build strategies (`sor_dnaxis` / `mesh_daedalus` / `raster_oxdna` / `chimera_splice`).
- `benchmark/AB_PROTOCOL.md` — the repeatable eval: prompt contract + results schema + run recipe,
  for **any** model/harness (frontier via `caddna_harness`, or a local model via the Ollama backend).
- Drive it with `scripts/benchmark.py` (`resolve` / `missing` / `build-corpus`). Never hand-write shape lists.

## Verify

```bash
bash scripts/smoke_test.sh
```

Exercises the resolver, the emitter→oxDNA-design path, the full `caddna-gen` prompt→design stage, the
oxDNA loader, the compiled binary, and the pinned routing tools. Exit 0 = the same pipeline will run
for any user on the same instruction.

## Conventions, style guides & skills (also ported)

Not just the pipeline — the project's **formatting, style guides, skills, and hook behavior** travel
with the clone too. See `.claude/CONVENTIONS.md`. In short:

- **Skills** (`.claude/skills/`): `design-infographic` + `caddna-benchmark` (project-native) and
  `slack-respond` + `visualize` + `graphic-proofreader` (adapted local copies of the global skills),
  so report format, figure standards, and Slack style are all in-repo.
- **Hooks** (`.claude/settings.json`): the lesson-#100 structure validator now resolves its paths from
  `$CLAUDE_PROJECT_DIR` and `python3` (not a dev-box absolute), and the external eval tripwire no-ops
  gracefully where Mission Control isn't installed.
- **Path overrides** (all optional): `$CADDNA_REPO`, `$CADDNA_PYTHON`, `$CADDNA_CLAUDE`,
  `$CADDNA_CHROME` (the report-PDF browser — Chrome/Chromium/Edge, Linux or macOS).

## What is NOT in the repo (and why)

- **External tools** (`.repos/`) — reproduced by `setup.sh` at pinned commits (not vendored).
- **Generated outputs** (`figures/`, `results/`, design + MD data) — run artifacts, gitignored. They
  are *not needed to run the pipeline*; a fresh run regenerates its own. The large archived result
  set (built designs + MD from prior benchmark runs) lives off-repo and is only for exact-number
  archival, which — per the note at the top — re-running does not reproduce anyway.

See `CLAUDE.md` for the full architecture, tool table, and domain reference.
