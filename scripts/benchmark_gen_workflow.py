#!/usr/bin/env python3
"""Generate the BENCHMARK-completion A/B workflow (PI 2026-07-16): append every shape class that the
fidelity A/B did not cover (all the flat / rectilinear / polyhedral / letter / organic / chimera
classes) PLUS fix the curved No-Design cases, into the SAME current A/B (experiments/ab_test_fidelity/).

Each agent is driven by the formalized benchmark: scripts/benchmark.resolve(shape) picks the shape's
strategy (its primary, or its no-design FIX strategy -- e.g. a cone/ellipsoid as a faceted mesh) and
bakes the concrete tool routine + limits + fidelity gate into the prompt. MD is decoupled (batch).

Writes scripts/benchmark_workflow.js; launch with Workflow({scriptPath}).
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import benchmark as B

OUTROOT = "experiments/ab_test_fidelity"
run_root = os.path.join(B.ROOT, OUTROOT)

miss = B.missing(run_root)
order = {"easy": 0, "medium": 1, "hard": 2}
shapes = []
for m in miss:
    s = B.get_shape(m["id"])
    r = B.resolve(m["id"])           # resolves to primary or the no-design FIX strategy
    shapes.append({
        "id": s["id"], "prompt": s["prompt"], "category": s["category"],
        "target": json.dumps(s.get("target", {})), "difficulty": s.get("difficulty", "medium"),
        "strategy": r["strategy"], "hint": r["agent_hint"], "gate": r["fidelity_gate"],
        "is_fix": "fix" in s,
    })
shapes.sort(key=lambda c: (order.get(c["difficulty"], 3), c["category"], len(c["prompt"])))
SHAPES_JS = json.dumps(shapes, indent=0)

JS = '''export const meta = {
  name: 'benchmark-complete-ab',
  description: 'Benchmark completion: add every missing shape class + fix No-Design cases into the current A/B (Fable vs Opus), each driven by its formalized design strategy',
  phases: [{ title: 'Trifecta', detail: 'missing/no-design shapes x fable/opus, strategy-driven, easy->hard' }],
}

const SCHEMA = {
  type: 'object',
  properties: {
    shape_id: { type: 'string' }, schematic_ok: { type: 'boolean' }, design_ok: { type: 'boolean' },
    design_tool: { type: 'string' }, strategy_used: { type: 'string' },
    n_nt: { type: 'number' }, n_strands: { type: 'number' }, scaffold_closed: { type: 'boolean' },
    achieved_dims_nm: { type: 'array', items: { type: 'number' } },
    silhouette_matches_target: { type: 'boolean' }, shape_fidelity_note: { type: 'string' },
    md_ran: { type: 'boolean' },
    success_level: { type: 'string', enum: ['full_trifecta', 'design_no_md', 'schematic_only', 'failed'] },
    notes: { type: 'string' },
  },
  required: ['shape_id', 'success_level', 'design_ok', 'md_ran', 'strategy_used'],
}

const SHAPES = ''' + SHAPES_JS + ''';

function taskPrompt(shape, model) {
  return `You are an autonomous DNA-origami design agent in a timed capability test (caDNAgentic repo).

ENVIRONMENT: /home/dan/Documents/code/caDNAgentic. \\`conda activate cn24-agentic\\` for tools that need it. Tools live in experiments/chimera_v0/ (emit_*.py generators, emit_mesh_pydaedalus.py, splice_chimera_v12_auto.py) and scripts/ (fix_strand_ids.py, hull_fidelity.py). LOCAL oxDNA at .repos/oxDNA/build/bin/oxDNA (CPU). DO NOT use the RunPod pod. 1 oxDNA unit = 0.8518 nm; ~0.34 nm/bp.

*** DESIGN STRATEGY (formalized benchmark, benchmark/strategies.json) ***
A shape CLASS is WHAT; a design STRATEGY is HOW. Build THIS shape with the strategy below. If it is a no-design FIX, the point is to use the ALTERNATIVE strategy that the default could not route (e.g. a sharp cone or a large/prolate ellipsoid as a FACETED MESH via pyDAEDALUS instead of a smooth DNAxiS surface of revolution).
STRATEGY = ${shape.strategy}
${shape.hint}
FIDELITY GATE: ${shape.gate || 'project the design to a 2D silhouette, convex-hull it, and confirm the OUTLINE matches the target (scripts/hull_fidelity.py).'}

TARGET: "${shape.prompt}"  (spec: ${shape.target}; class: ${shape.category})

Produce under __OUTROOT__/${model}/${shape.id}/ :
1) SCHEMATIC — schematic.png (and/or .ply) of the target shape.
2) DESIGN — realize it as DNA origami with the STRATEGY above. Save design.oxdna + design.top (rename the tool's output to design.*). If you splice a chimera, RUN scripts/fix_strand_ids.py on the .top (or oxDNA SIGSEGVs). For multi-helix solids (blocks, bundles, sheets) ADD inter-helix crossovers — WEAVE it; a loose duplex array is poor craft.
3) FIDELITY CHECK — 2D silhouette / convex-hull vs the target outline; set silhouette_matches_target and describe it in shape_fidelity_note. Report strategy_used.

DO NOT run oxDNA / MD yourself — relaxation is a SEPARATE batch step. Set md_ran=false. Focus the budget on a correct schematic + design + fidelity check.

RESOURCE: ~16 agents share this 20-core box. Cap total effort ~6 min. Wrap any emitter/router call in \\`timeout 180\\`; if it hangs, shrink the scale ONCE and note it (routing limits are real, report them honestly). If a tool fails, try ONE alternative strategy from the hint and record which. Report via the StructuredOutput tool.`;
}

const tasks = [];
for (const s of SHAPES)
  for (const model of ['fable', 'opus'])
    tasks.push(() => agent(taskPrompt(s, model), {
      model, agentType: 'general-purpose', schema: SCHEMA,
      label: `${model}:${s.id}`, phase: 'Trifecta',
    }).then(r => ({ ...(r || {}), shape_id: s.id, model, difficulty: s.difficulty, category: s.category, strategy: s.strategy })));

log(`benchmark completion: ${tasks.length} agents (${SHAPES.length} missing/no-design shapes x 2 models), easy->hard`);
const results = await parallel(tasks);
const clean = results.filter(Boolean);
log(`benchmark completion done: ${clean.length}/${tasks.length} agents returned`);
return { benchmark_ab: clean };
'''.replace("__OUTROOT__", OUTROOT)

out = os.path.join(B.ROOT, "scripts", "benchmark_workflow.js")
open(out, "w").write(JS)
print("wrote", out)
print("missing shapes:", len(shapes), " agents:", len(shapes) * 2)
import collections
print("by category:", dict(collections.Counter(s["category"] for s in shapes)))
print("no-design fixes:", [s["id"] for s in shapes if s["is_fix"]])
