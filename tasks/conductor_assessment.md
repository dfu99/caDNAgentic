# Microsoft Conductor for caDNAgentic — assessment (2026-06-05)

PI Slack: *"Would Conductor formalize/codify the mutation→constraint→MD→evaluate→iterate
cycle, so instead of an LLM orchestrator that freezes / repeats / shows limited variability,
we codify the pipeline and get better exploration + repeatability?"*

## What Microsoft Conductor actually is

`github.com/microsoft/conductor` (Microsoft OSS, MIT, announced 2026-05-14) — a **CLI for
defining/running multi-agent workflows** with the GitHub Copilot SDK and the Anthropic
Agents SDK. Workflows are **plain YAML** (source-controlled, diffable in PRs). Routing is
**deterministic** — templated conditionals + expression eval, *not* LLM-decided — and the
orchestration layer **consumes zero tokens**. Features: static/dynamic parallel groups
(fail_fast / continue_on_error / all_or_nothing), **human-in-the-loop gates**, **script
steps**, conditional routing, sub-workflow composition, per-agent model overrides, and a
**DAG dashboard** with live agent streaming + in-browser approval gates.

(Distinct from `conductor-oss/conductor`, the Netflix/Orkes JVM durable-workflow engine.)

## Verdict in one line

**The PI's diagnosis is correct, and Conductor's *thesis* is exactly the right fix — but the
orchestration engine was never our bottleneck. Two things were: (1) the LLM sat *inside* the
inner loop (so it stalled/repeated), and (2) the fitness was flat (so there was nothing to
explore toward). I fixed (2) today; (1) is a one-day architectural change Conductor would
help enforce.**

## Three honest points

**1. The cycle is already ~80% codified — which proves the thesis, and shrinks the lift.**
`explore_sor_standalone.py` already runs emit → constraint(routability) → MD(RunPod GPU) →
evaluate(disassoc) → render → commit, **idempotent via a state file**. "Just call the
pipeline and it repeats" is not aspirational — it exists. What was missing is NOT an
orchestration engine; it's (a) a *generative* mutation operator instead of a hardcoded
`GRID` list, and (b) a *discriminating* fitness. The static GRID is the literal source of
"limited variability"; the LLM-in-the-loop is the source of "freeze / repeat / dodges
'repeat'."

**2. Conductor is optimized for LLM-agent DAGs; our heavy steps are scripts + a GPU job.**
Its sweet spot is research-then-synthesize / plan-then-implement / code-review, where every
node is an LLM agent and the value is deterministic routing *between agents*. Our expensive
nodes — DNAxiS emit, oxDNA MD, disassociation/fidelity analysis — are numerical scripts.
Conductor can call them as **script steps**, but then it's a YAML-driven shell runner with a
dashboard, which our Python driver already is. So Conductor by itself does **not** make the
*science* more exploratory.

**3. Where Conductor genuinely helps — the agentic + visibility layer:**
- **Confine the LLM to generative nodes only.** Declare the topology (deterministic); drop a
  Claude agent in *one* node — "propose N *diverse* mutations as typed JSON" or "read this
  anomaly, decide whether to switch shape family." The engine fans them out. This
  *structurally* kills "the LLM dodges repeat" (the LLM never drives the loop; it's a
  stateless operator the loop calls) and "limited variability" (ask for 12 spread-out
  mutations, the engine guarantees all 12 run).
- **Version-controlled YAML topology + DAG dashboard + human gates** is real value over the
  current opaque background-task model: live progress, a gate to approve a ~1 hr GPU run
  before it spends, PR-diffable pipeline. That *is* the PI's "call the pipeline, repeatably."
- It speaks the **Anthropic Agents SDK**, so the mutation-proposer node is native.

## The real lever (today's result)

Staple-retention is **saturated**: 16/16 routable SoR shapes shed **0%** (lesson #220). A
flat fitness ⇒ *any* search — LLM, grid, or Conductor — has nothing to climb. The new
`shape_fidelity.py` metric **varies 2.4×** over the *same* 16 shapes: RMSD-from-design
33%→81% of Rg, Rg-drift +14%→+42%, Δκ² −0.14→+0.11. *That* is the gradient. With it, even a
trivial deterministic MAP-Elites loop explores far more than the LLM-driven grid ever did.
See `figures/sor_fidelity_landscape.png` — the staple panel is empty; the fidelity panels span the range.

## Recommendation / plan

1. **Adopt the architecture Conductor embodies now, tool-agnostic:** deterministic Python
   driver (have it) + LLM confined to a generative mutation node + the new discriminating
   fitness. This is the MAP-Elites pivot already in `planning.md`; it delivers the PI's
   repeatability + variability directly.
2. **Spike Conductor as the execution substrate** for that loop: port the
   `explore_sor_standalone.py` stages into a Conductor YAML, put the LLM mutation-proposer in
   one agent node, a **human gate before each GPU run**, conditional routing on the MD
   verdict. Judge whether the dashboard + gates + YAML-in-git earn their keep vs. the plain
   driver. Conductor needs Python 3.12+ and a Copilot/Anthropic provider config.
3. **Net:** Conductor (or its pattern) fixes *how* we run the loop — deterministic,
   repeatable, visible, LLM-confined. Today's fidelity metric fixes *what* the loop
   optimizes — a real gradient. We need both; the second is done, the first is a ~1-day port.

## Sketch — our cycle as a Conductor YAML (illustrative)

```yaml
# sor_search.yaml — one MAP-Elites iteration; engine loops it deterministically
inputs: { archive: archive.json }
steps:
  - id: propose                      # the ONE place the LLM adds value
    agent: { provider: anthropic, model: claude-opus-4-8 }
    prompt: "Given this archive {{archive}}, propose 12 DIVERSE SoR genotypes
             (shape,radius,aspect[,exponent]) that fill empty behavior cells."
    output_schema: genotypes.schema.json     # typed → no free-form drift
  - id: emit                          # script steps — deterministic, zero-token
    parallel: { over: "{{propose.genotypes}}", mode: continue_on_error }
    run: "python emit_hemisphere_dnaxis.py --shape {{item.shape}} ..."
  - id: gate_gpu                      # human-in-the-loop before GPU spend
    human_gate: "Approve MD for {{emit.routable | length}} routable shapes?"
  - id: md
    parallel: { over: "{{emit.routable}}" }
    run: "bash run_md_runpod.sh {{item.dir}} 3e6"
  - id: evaluate                      # the NEW discriminating fitness
    parallel: { over: "{{md.done}}" }
    run: "python shape_fidelity.py --root {{item.dir}} && analyze_disassociation.py ..."
  - id: update_archive
    run: "python mapelites_update.py --archive archive.json --results {{evaluate.all}}"
# routing: loop back to `propose` until archive coverage plateaus — engine-driven, not LLM-nagged
```
