#!/usr/bin/env python3
"""Generate the SHAPE-FIDELITY Fable-vs-Opus A/B workflow (PI 2026-07-15): rerun the A/B on the
CURVED (surface-of-revolution) shapes with the whole-object --full emitter fix integrated, WITHOUT
touching the original results.

- Only the 25 curved shapes (sphere/ellipsoid/tube/curved_shell/torus) — the flat & polyhedral
  shapes are unaffected by the fix and stay in the original A/B (experiments/ab_test/).
- Output goes to experiments/ab_test_fidelity/{model}/{shape}/  (NEW dir, original preserved).
- The agent prompt bakes in the fidelity fix: --full for WHOLE SoR shapes, the routing-ring limit,
  and a convex-hull silhouette self-check.
Writes scripts/ab_fidelity_workflow.js; launch with Workflow({scriptPath}).
"""
import json, os
_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
corpus = json.load(open(os.path.join(_REPO, "scripts", "ab_corpus.json")))
CURVED = {"sphere", "ellipsoid", "tube", "torus", "curved_shell", "capsule", "cone", "cylinder"}
OUTROOT = "experiments/ab_test_fidelity"

def _full_trifecta(d):
    if not os.path.isdir(d): return False
    files = os.listdir(d)
    return ("design.top" in files or "design.oxdna" in files) and \
           any(("relax" in f) or ("last" in f) or f.endswith(".conf") for f in files)

def _done_both(sid):
    return (_full_trifecta(os.path.join(_REPO, OUTROOT, "fable", sid))
            and _full_trifecta(os.path.join(_REPO, OUTROOT, "opus", sid)))

HINT = {
 'tube':         'emit_hemisphere_dnaxis.py --shape cylinder --full (constant-radius tube; --full centres it)',
 'sphere':       'emit_hemisphere_dnaxis.py --shape sphere --full  (WHOLE ball; WITHOUT --full it is only a half-dome!)',
 'ellipsoid':    'emit_hemisphere_dnaxis.py --shape ellipsoid --aspect <c/R> --full',
 'curved_shell': 'dome = --shape sphere (NO --full: a dome IS a half); cone/paraboloid = one-sided (no --full); capsule = --shape capsule --full; vase = --shape vase',
 'torus':        'DNAxiS genus-1 SoR ring (a torus is a circle revolved off-axis; --full does not apply) or a custom toroidal mesh',
}
order = {'easy': 0, 'medium': 1, 'hard': 2}
rem = [c for c in corpus if c['category'] in CURVED and not _done_both(c['id'])]
rem.sort(key=lambda c: (order.get(c['difficulty'], 3), len(c['prompt'])))
shapes = [{'id': c['id'], 'prompt': c['prompt'], 'target': json.dumps(c['target']),
           'hint': HINT.get(c['category'], 'DNAxiS surface-of-revolution'),
           'difficulty': c['difficulty'], 'category': c['category']} for c in rem]
SHAPES_JS = json.dumps(shapes, indent=0)

JS = '''export const meta = {
  name: 'ab-fidelity-fable-vs-opus',
  description: 'Shape-fidelity A/B: Fable vs Opus rebuild the CURVED corpus with the whole-object --full emitter fix',
  phases: [{ title: 'Trifecta', detail: 'curved shapes x fable/opus (2 agents/shape), easy->hard' }],
}

const SCHEMA = {
  type: 'object',
  properties: {
    shape_id: { type: 'string' }, schematic_ok: { type: 'boolean' }, design_ok: { type: 'boolean' },
    design_tool: { type: 'string' }, used_full_flag: { type: 'boolean' },
    n_nt: { type: 'number' }, n_strands: { type: 'number' }, scaffold_closed: { type: 'boolean' },
    achieved_dims_nm: { type: 'array', items: { type: 'number' } },
    silhouette_matches_target: { type: 'boolean' }, shape_fidelity_note: { type: 'string' },
    md_ran: { type: 'boolean' },
    success_level: { type: 'string', enum: ['full_trifecta', 'design_no_md', 'schematic_only', 'failed'] },
    notes: { type: 'string' },
  },
  required: ['shape_id', 'success_level', 'design_ok', 'md_ran', 'used_full_flag'],
}

const SHAPES = ''' + SHAPES_JS + ''';

function taskPrompt(shape, model) {
  return `You are an autonomous DNA-origami design agent in a timed capability test (caDNAgentic repo).

ENVIRONMENT: /home/dan/Documents/code/caDNAgentic. \\`conda activate cn24-agentic\\` for tools that need it. Curved shapes use DNAxiS via experiments/chimera_v0/emit_hemisphere_dnaxis.py. LOCAL oxDNA at .repos/oxDNA/build/bin/oxDNA (CPU). DO NOT use the RunPod pod. 1 oxDNA unit = 0.8518 nm; ~0.34 nm/bp.

*** SHAPE-FIDELITY FIX (integrated 2026-07-15 — the point of this run) ***
The SoR emitter used to stack rings from the equator UP only, producing a HALF-DOME (a "sphere" came out a bowl). It now has a --full flag that builds the WHOLE object. RULES:
- WHOLE surfaces of revolution (sphere, ellipsoid, closed capsule, closed tube/cylinder): you MUST pass --full. Example: \\`python experiments/chimera_v0/emit_hemisphere_dnaxis.py --shape sphere --radius 12 --full --out <dir> --scaf p8064\\`.
- A hemispherical DOME is genuinely a half — do NOT use --full for it.
- A cone or paraboloid is ONE-SIDED (no --full). A DNA cone is inherently a TRUNCATED frustum: a sharp apex needs sub-42-bp rings that cannot route. Build the best frustum and say so.
- ROUTING LIMIT (hard): DNAxiS asymmetric routing HANGS beyond ~13-15 rings and on tiny (<42 bp) rings. Ring count ~= height / 2.6 nm. A large shape (e.g. a 50 nm sphere ~ 19 rings) WILL hang. Build at the largest ROUTABLE size (keep <= ~13 rings, radius <= ~15 nm), NOTE the scale you actually built, and move on. Cap the emitter call at ~3 min (timeout 180); if it hangs, reduce --radius/--aspect and retry ONCE.

TARGET: "${shape.prompt}"  (spec: ${shape.target})
Suggested tool for THIS shape: ${shape.hint}

Produce the TRIFECTA under __OUTROOT__/${model}/${shape.id}/ :
1) SCHEMATIC — schematic.png (and/or .ply) of the target shape.
2) DESIGN — realize it as DNA origami with the fix above. Save design.oxdna + design.top (rename the emitter's hemisphere.* / prova.* to design.*).
3) FIDELITY CHECK — project the design's coordinates to a 2D side silhouette and confirm it matches the target OUTLINE (a sphere is a CIRCLE, not a dome). The method is scripts/hull_fidelity.py (side_silhouette + convex hull). Set silhouette_matches_target and describe the achieved outline in shape_fidelity_note.
4) RELAX — SHORT local-CPU oxDNA min+relax (1e4 min + ~3e4 relax, DNA2, box sized to the structure); for >6k nt cut further. Save relaxed.conf (+ topology). oxDNA writes last conf on SIGTERM, so checkpoint rather than spin.

RESOURCE: ~16 agents share this 20-core box — keep oxDNA FRUGAL, cap total effort ~12 min. If a tool fails, try ONE alternative and record it; do not loop. Report via the StructuredOutput tool (set used_full_flag to whether you passed --full).`;
}

const tasks = [];
for (const s of SHAPES)
  for (const model of ['fable', 'opus'])
    tasks.push(() => agent(taskPrompt(s, model), {
      model, agentType: 'general-purpose', schema: SCHEMA,
      label: `${model}:${s.id}`, phase: 'Trifecta',
    }).then(r => ({ ...(r || {}), shape_id: s.id, model, difficulty: s.difficulty, category: s.category })));

log(`fidelity A/B: ${tasks.length} agents (${SHAPES.length} curved shapes x 2 models), easy->hard`);
const results = await parallel(tasks);
const clean = results.filter(Boolean);
log(`fidelity A/B done: ${clean.length}/${tasks.length} agents returned`);
return { fidelity_ab: clean };
'''.replace("__OUTROOT__", OUTROOT)

out = os.path.join(_REPO, "scripts", "ab_fidelity_workflow.js")
open(out, "w").write(JS)
print("wrote", out)
print("curved shapes:", len(shapes), "agents:", len(shapes) * 2)
print("ids:", [s['id'] for s in shapes])
