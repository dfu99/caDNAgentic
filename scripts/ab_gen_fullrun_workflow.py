#!/usr/bin/env python3
"""Generate the full-run Fable-vs-Opus A/B workflow (81 remaining shapes x 2 models).
Embeds the shapes in the JS (no args-size limit), sorted easy->hard so cheap wins bank first.
Writes the workflow .js to the session scratchpad; launch it with Workflow({scriptPath}).
"""
import json, os
corpus = json.load(open(os.path.join(os.path.dirname(__file__), "ab_corpus.json")))
done = {'rect_30x40', 'poly_octahedron', 'sor_cone', 'sphere_400bp',
        'feat_rect_center_hole', 'bundle_24HB_100nm', 'box_hollow_30', 'chimera_dome_on_hexprism'}
HINT = {
 'rectangle': 'direct oxDNA raster emitter (parallel duplexes + periodic inter-helix crossovers so it stays flat); bypass DAEDALUS for thin sheets (lesson #57)',
 'multilayer_sheet': 'direct oxDNA emitter: stack N duplex layers with inter-layer crossovers',
 'block': 'direct oxDNA emitter: 3D duplex lattice (honeycomb/square) with crossovers',
 'helix_bundle': 'direct oxDNA emitter: N parallel duplexes on a honeycomb cross-section + periodic antiparallel crossovers (WEAVE it — do not leave loose)',
 'cuboid': 'direct oxDNA emitter: dense 3D duplex lattice with crossovers',
 'box': 'pyDAEDALUS on a CLOSED polyhedron .ply (a box/cube is a valid closed manifold — DAEDALUS routes it)',
 'featured': 'genus>0 / cut shapes: direct oxDNA raster with the hole/cut masked out, OR pyDAEDALUS on a closed mesh WITH the feature; route the scaffold around holes',
 'tube': 'DNAxiS cylindrical SoR, or a direct rolled-duplex cylinder emitter',
 'sphere': 'DNAxiS surface-of-revolution (emit_hemisphere_dnaxis.py or a full-sphere driver); close the scaffold loop',
 'ellipsoid': 'DNAxiS SoR with an elliptical profile',
 'polyhedron': 'pyDAEDALUS via experiments/chimera_v0/emit_mesh_pydaedalus.py on the polyhedron .ply',
 'curved_shell': 'DNAxiS SoR (dome/cone/vase/bowl profile)',
 'torus': 'DNAxiS genus-1 SoR (ring), or a custom toroidal mesh',
 'letter': 'pyDAEDALUS on an extruded-glyph .ply, or a direct raster of the letter footprint',
 'organic': 'pyDAEDALUS on a custom .ply (gen_custom_ply.py) of the target silhouette',
 'chimera': 'the chimera splicer experiments/chimera_v0/splice_chimera_v12_auto.py (curved+faceted into ONE scaffold), then scripts/fix_strand_ids.py to keep strand IDs contiguous (lesson #245)',
}
order = {'easy': 0, 'medium': 1, 'hard': 2}
rem = [c for c in corpus if c['id'] not in done]
rem.sort(key=lambda c: (order.get(c['difficulty'], 3), len(c['prompt'])))
shapes = [{'id': c['id'], 'prompt': c['prompt'], 'target': json.dumps(c['target']),
           'hint': HINT.get(c['category'], 'pick the best tool for this shape'),
           'difficulty': c['difficulty'], 'category': c['category']} for c in rem]

SHAPES_JS = json.dumps(shapes, indent=0)

JS = '''export const meta = {
  name: 'ab-fable-vs-opus-fullrun',
  description: 'Full A/B: Fable vs Opus produce the DNA-origami trifecta for the remaining 81 corpus shapes',
  phases: [{ title: 'Trifecta', detail: '81 shapes x fable/opus = 162 agents, easy->hard' }],
}

const SCHEMA = {
  type: 'object',
  properties: {
    shape_id: { type: 'string' }, schematic_ok: { type: 'boolean' }, design_ok: { type: 'boolean' },
    design_tool: { type: 'string' }, n_nt: { type: 'number' }, n_strands: { type: 'number' },
    scaffold_closed: { type: 'boolean' }, achieved_dims_nm: { type: 'array', items: { type: 'number' } },
    md_ran: { type: 'boolean' },
    success_level: { type: 'string', enum: ['full_trifecta', 'design_no_md', 'schematic_only', 'failed'] },
    notes: { type: 'string' },
  },
  required: ['shape_id', 'success_level', 'design_ok', 'md_ran'],
}

const SHAPES = ''' + SHAPES_JS + ''';

function taskPrompt(shape, model) {
  return `You are an autonomous DNA-origami design agent in a timed capability test (caDNAgentic repo).

ENVIRONMENT: /home/dan/Documents/code/caDNAgentic. \\`conda activate cn24-agentic\\` for tools that need it. Tools: pyDAEDALUS + experiments/chimera_v0/emit_mesh_pydaedalus.py (wireframe origami from a CLOSED-manifold .ply — polyhedra/boxes/holed slabs-with-thickness); DNAxiS (.repos/dnaxis) for curved surfaces of revolution (spheres/cones/domes/vases/tori/tubes); the chimera splicer experiments/chimera_v0/splice_chimera_v12_auto.py + scripts/fix_strand_ids.py (strand IDs MUST be contiguous or oxDNA SIGSEGVs — lesson #245); experiments/chimera_v0/ generators (gen_coarse.py, emit_icosphere_ply.py, emit_hemisphere_dnaxis.py, gen_custom_ply.py); cadnano2 + templates/; tacoxDNA (.repos/tacoxDNA, he flag); LOCAL oxDNA .repos/oxDNA/build/bin/oxDNA (CPU). DO NOT use the RunPod pod (the GPU backlog owns it). From-scratch is unreliable — DRIVE the tools; bypass a tool when its substrate is wrong (lesson #57). 1 oxDNA unit = 0.8518 nm; ~0.34 nm/bp.
Suggested starting point for THIS shape: ${shape.hint}

TARGET: "${shape.prompt}"  (spec: ${shape.target})

Produce the TRIFECTA under experiments/ab_test/${model}/${shape.id}/ :
1) SCHEMATIC — blueprint of the target (schematic.ply and/or schematic.png).
2) DESIGN — realize it as DNA origami with the tools above. Save design.oxdna + design.top. If you splice a chimera, RUN scripts/fix_strand_ids.py on the .top before MD. For multi-helix shapes, ADD inter-helix crossovers (weave) — a loose duplex array scores as poor craft.
3) RELAX — SHORT local-CPU oxDNA min+relax: 1e4 min + ~3e4 relax (DNA2, box sized to the structure). For >6k nt, cut relax steps further so it fits the cap. Save relaxed.conf (+topology).

RESOURCE NOTE: ~16 agents share this 20-core box concurrently — keep oxDNA runs FRUGAL, cap total effort ~12 min, and if a relax is slow just checkpoint (oxDNA writes lastconf on SIGTERM) rather than spinning. If a tool fails, try ONE alternative and record it; do not loop.
Measure achieved bbox in nm. Report via the StructuredOutput tool.`;
}

const tasks = [];
for (const s of SHAPES)
  for (const model of ['fable', 'opus'])
    tasks.push(() => agent(taskPrompt(s, model), {
      model, agentType: 'general-purpose', schema: SCHEMA,
      label: `${model}:${s.id}`, phase: 'Trifecta',
    }).then(r => ({ ...(r || {}), shape_id: s.id, model, difficulty: s.difficulty })));

log(`full run: ${tasks.length} agents (${SHAPES.length} shapes x 2 models), easy->hard`);
const results = await parallel(tasks);
const clean = results.filter(Boolean);
log(`full run done: ${clean.length}/${tasks.length} agents returned`);
return { fullrun: clean };
'''

out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "..", "..", ".claude", "projects", "-home-dan-Documents-code-caDNAgentic",
                   "fa4d093e-5ff4-43da-a592-7e536ed50ae3", "scratchpad", "ab_fullrun_workflow.js")
out = os.path.abspath(out)
# fall back to scratchpad if that path is odd
if not os.path.isdir(os.path.dirname(out)):
    out = "/tmp/claude-1000/-home-dan-Documents-code-caDNAgentic/fa4d093e-5ff4-43da-a592-7e536ed50ae3/scratchpad/ab_fullrun_workflow.js"
open(out, "w").write(JS)
print("wrote", out)
print("shapes:", len(shapes), "agents:", len(shapes) * 2)
print("first 5 (easy first):", [s['id'] for s in shapes[:5]])
print("last 5 (hard last):", [s['id'] for s in shapes[-5:]])
