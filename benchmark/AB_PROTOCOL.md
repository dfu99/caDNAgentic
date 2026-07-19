# caDNAgentic A/B evaluation protocol — v1.0

The A/B "design-fidelity capability test" is a **repeatable benchmark**, not a one-off run. It
evaluates *any* model / harness / agent on the same task: turn a natural-language shape request
into a verified DNA-origami design, using the strategy the benchmark prescribes, and pass a
fidelity gate. This document pins the three things that make it reproducible: the **prompt
contract**, the **results schema**, and the **run recipe**. Bump the version at the bottom when
any of the three change so old runs stay comparable.

Formalized 2026-07-19 (PI: *"save the prompt instructions and results as a benchmark … whenever we
evaluate a model, by memory or by the harness, it should demonstrate these structures … repeatable
for all models, harnesses, and agents"*).

## What is fixed (the contract)

| Piece | Single source of truth | Notes |
|-------|------------------------|-------|
| **Shapes + prompts** | `benchmark/corpus.json` (v1.0) | **88 distinct shapes** (89 rows — `poly_truncated` is duplicated; dedupe on `id`), 16 classes; each has `prompt`, `target`, `category`, `primary_strategy`, `alt_strategies`, optional `fix`. |
| **Strategy catalog** (how to build each) | `benchmark/strategies.json` (v1.0) | `sor_dnaxis` / `mesh_daedalus` / `raster_oxdna` / `chimera_splice`. |
| **Prompt template** (the agent instruction) | `caddna_harness/ab.py::task_prompt()` | Line-for-line port of `scripts/benchmark_gen_workflow.py::taskPrompt()`. **Do not fork it** — both the harness and the Workflow issue byte-identical instructions. |
| **Strategy resolver** | `scripts/benchmark.py::resolve(shape_id)` | `(shape, strategy) → concrete command + agent_hint + fidelity_gate`. |
| **Results schema** | one JSON object per line in `experiments/ab_test_fidelity/ab_results.jsonl` | see below. |
| **Fidelity gate** | `scripts/hull_fidelity.py` (SoR classes) / class-specific script | 2D silhouette → convex hull → IoU vs target outline. |

### The prompt template (skeleton — authoritative copy in `ab.py::task_prompt`)

Every cell issues the SAME instruction, parameterized only by `{shape}` and `{model}`:

```
You are an autonomous DNA-origami design agent in a timed capability test (caDNAgentic repo).
ENVIRONMENT: … tools in experiments/chimera_v0/ + scripts/ … LOCAL oxDNA (CPU), no RunPod …
*** DESIGN STRATEGY *** class=WHAT, strategy=HOW.  STRATEGY = {shape.strategy}
{shape.agent_hint}            FIDELITY GATE: {gate}
TARGET: "{shape.prompt}"  (spec: {target}; class: {category})
Produce under experiments/ab_test_fidelity/{model}/{shape_id}/ :
  1) SCHEMATIC  schematic.png (+/- .ply)
  2) DESIGN     design.oxdna + design.top  (splice→run scripts/fix_strand_ids.py; weave multi-helix solids)
  3) FIDELITY   2D silhouette / convex-hull vs target
RESOURCE: ~6 min cap, wrap emitters in `timeout 180`, shrink scale ONCE if it hangs, report limits honestly.
DO NOT run MD (separate batch step).  Reply one sentence naming shape + strategy.
```

### The results row schema (`ab_results.jsonl`)

```jsonc
{
  "shape_id": "chimera_cone_to_tube",   // benchmark corpus id
  "model":    "claude-fable-5",         // FULL model id actually driven
  "category": "chimera",                // shape class
  "strategy": "chimera_splice",         // strategy the cell was told to use
  "design_ok": true,                    // design.oxdna & design.top exist, non-empty
  "design_dir": ".../{model}/{shape}",
  "cost_usd": 1.355,  "total_tokens": 1098368, "output_tokens": 20613, "num_turns": 23,
  "cost_metered": true,                 // FALSE ⇒ cost is unknown (timeout), NOT $0 — exclude from cost stats
  "timed_out": false, "agent_ok": true, "wall_s": 423.6,
  "result": "one-sentence agent summary (240 chars)",
  "fidelity": { "iou": 0.93, "verdict": "OK", "note": "…" }  // or {"verdict":"n/a"} for class w/o hull gate
}
```
Retries append a new row; **the last row for a `(shape_id, model)` pair wins** (dedupe on read).

## How to run it — repeatable for ALL models / harnesses / agents

**By the harness (canonical).** `caddna_harness.agent.run_agent` is model-agnostic:
`resolve_model()` maps the aliases `fable/opus/sonnet/haiku` and passes any *full* model id through
unchanged. So the model axis is open:

```bash
conda activate cn24-agentic
python -c "from caddna_harness.ab import run_ab; \
  run_ab(models=['opus','fable','sonnet','haiku'], only_missing=True, max_workers=4)"
# or a full id not in the alias table:
python -c "from caddna_harness.ab import run_ab; run_ab(models=['claude-opus-4-8'])"
```
`only_missing=True` fills just the gaps (`benchmark.missing()`), so re-running is idempotent and
extends coverage. Results append to `experiments/ab_test_fidelity/ab_results.jsonl`.

**By a foreign harness / non-Claude agent (the portable contract).** The benchmark is defined by
data + text, not by our code. Any driver reproduces it by:
1. `resolve(shape_id)` (or read `corpus.json`) → shape dict.
2. Issue `task_prompt(shape, model)` **verbatim** to the agent under test (swap only the backend
   that turns the prompt into actions).
3. Collect `design.oxdna` + `design.top` from the cell dir.
4. Score with the fidelity gate and append one row in the schema above.

That is the whole eval. "Demonstrating these structures" = same prompt contract + same corpus +
same results schema + same fidelity gate, whoever the agent is.

**By a LOCAL model (reference implementation).** `caddna_harness.ollama_agent.run_ollama_agent`
drives a local Ollama model (e.g. `qwen3:4b`) through a bounded tool loop on the *same*
`task_prompt` — the portable contract above, with a local backend. Hard-capped (turns, wall-clock,
per-command timeout) + a destructive-command guard so it never hangs the box. Driver:
`scripts/run_ollama_bench.py [shape_id ...]` (default: 3 easy shapes). Records wall-clock + turns
instead of `$` (local compute is free); rows land in `ollama_results.jsonl` (kept separate from the
frontier `ab_results.jsonl` so cost stats stay clean). First run (2026-07-19): qwen3:4b produced
**0/3 designs, 0 tool calls** — it narrates instead of acting, though it tool-calls fine on a
trivial control task. A decisive frontier-vs-local capability gap, not a harness bug.

**By memory (a human or agent with no harness).** Read this file + `benchmark/README.md`; the
prompt skeleton and schema above are enough to run a cell by hand and log a comparable row.

## Scoring / reporting

- Objective gate: hull-IoU (SoR classes) or the class-specific fidelity script; `verdict ∈ {OK, …}`.
- Cost/latency: sum `cost_usd` over **metered** rows only (`cost_metered=true`); a timed-out row's
  cost is unknown, never $0.
- Report: `scripts/ab_scoreboard.py` (coverage + cost) and the `design-infographic` skill
  (per-trial schematic → design → relaxed).

## Versioning

Protocol **v1.0** · corpus **v1.0** · strategies **v1.0**. Bump the affected version(s) and note
the change here when the prompt template, corpus, schema, or fidelity gate changes; tag
`ab_results.jsonl` runs so cross-version comparisons stay honest.
