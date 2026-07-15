export const meta = {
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

const SHAPES = [
{
"id": "tube_d10_l50",
"prompt": "Make a hollow tube, 10 nm diameter, 50 nm long.",
"target": "{\"diameter_nm\": 10, \"length_nm\": 50, \"genus\": 1}",
"hint": "emit_hemisphere_dnaxis.py --shape cylinder --full (constant-radius tube; --full centres it)",
"difficulty": "medium",
"category": "tube"
},
{
"id": "tube_d15_l80",
"prompt": "Make a hollow tube, 15 nm diameter, 80 nm long.",
"target": "{\"diameter_nm\": 15, \"length_nm\": 80, \"genus\": 1}",
"hint": "emit_hemisphere_dnaxis.py --shape cylinder --full (constant-radius tube; --full centres it)",
"difficulty": "medium",
"category": "tube"
},
{
"id": "tube_d20_l60",
"prompt": "Make a hollow tube, 20 nm diameter, 60 nm long.",
"target": "{\"diameter_nm\": 20, \"length_nm\": 60, \"genus\": 1}",
"hint": "emit_hemisphere_dnaxis.py --shape cylinder --full (constant-radius tube; --full centres it)",
"difficulty": "medium",
"category": "tube"
},
{
"id": "tube_d25_l40",
"prompt": "Make a hollow tube, 25 nm diameter, 40 nm long.",
"target": "{\"diameter_nm\": 25, \"length_nm\": 40, \"genus\": 1}",
"hint": "emit_hemisphere_dnaxis.py --shape cylinder --full (constant-radius tube; --full centres it)",
"difficulty": "medium",
"category": "tube"
},
{
"id": "sphere_400bp__terse",
"prompt": "Make a 400 bp sphere.",
"target": "{\"diameter_bp\": 400, \"genus\": 0, \"curved\": true}",
"hint": "emit_hemisphere_dnaxis.py --shape sphere --full  (WHOLE ball; WITHOUT --full it is only a half-dome!)",
"difficulty": "hard",
"category": "sphere"
},
{
"id": "sor_cone",
"prompt": "Make a cone, about 50 nm tall.",
"target": "{\"shape\": \"cone\", \"size_nm\": 50, \"genus\": 0, \"curved\": true}",
"hint": "dome = --shape sphere (NO --full: a dome IS a half); cone/paraboloid = one-sided (no --full); capsule = --shape capsule --full; vase = --shape vase",
"difficulty": "hard",
"category": "curved_shell"
},
{
"id": "sor_vase",
"prompt": "Make a vase, about 60 nm tall.",
"target": "{\"shape\": \"vase\", \"size_nm\": 60, \"genus\": 0, \"curved\": true}",
"hint": "dome = --shape sphere (NO --full: a dome IS a half); cone/paraboloid = one-sided (no --full); capsule = --shape capsule --full; vase = --shape vase",
"difficulty": "hard",
"category": "curved_shell"
},
{
"id": "sor_capsule",
"prompt": "Make a capsule, about 70 nm tall.",
"target": "{\"shape\": \"capsule\", \"size_nm\": 70, \"genus\": 0, \"curved\": true}",
"hint": "dome = --shape sphere (NO --full: a dome IS a half); cone/paraboloid = one-sided (no --full); capsule = --shape capsule --full; vase = --shape vase",
"difficulty": "hard",
"category": "curved_shell"
},
{
"id": "sphere_20nm",
"prompt": "Make a sphere with a diameter of 20 nm.",
"target": "{\"diameter_nm\": 20, \"genus\": 0, \"curved\": true}",
"hint": "emit_hemisphere_dnaxis.py --shape sphere --full  (WHOLE ball; WITHOUT --full it is only a half-dome!)",
"difficulty": "hard",
"category": "sphere"
},
{
"id": "sphere_30nm",
"prompt": "Make a sphere with a diameter of 30 nm.",
"target": "{\"diameter_nm\": 30, \"genus\": 0, \"curved\": true}",
"hint": "emit_hemisphere_dnaxis.py --shape sphere --full  (WHOLE ball; WITHOUT --full it is only a half-dome!)",
"difficulty": "hard",
"category": "sphere"
},
{
"id": "sphere_40nm",
"prompt": "Make a sphere with a diameter of 40 nm.",
"target": "{\"diameter_nm\": 40, \"genus\": 0, \"curved\": true}",
"hint": "emit_hemisphere_dnaxis.py --shape sphere --full  (WHOLE ball; WITHOUT --full it is only a half-dome!)",
"difficulty": "hard",
"category": "sphere"
},
{
"id": "sphere_50nm",
"prompt": "Make a sphere with a diameter of 50 nm.",
"target": "{\"diameter_nm\": 50, \"genus\": 0, \"curved\": true}",
"hint": "emit_hemisphere_dnaxis.py --shape sphere --full  (WHOLE ball; WITHOUT --full it is only a half-dome!)",
"difficulty": "hard",
"category": "sphere"
},
{
"id": "sphere_200bp",
"prompt": "Make a sphere with a diameter of 200 bp.",
"target": "{\"diameter_bp\": 200, \"genus\": 0, \"curved\": true}",
"hint": "emit_hemisphere_dnaxis.py --shape sphere --full  (WHOLE ball; WITHOUT --full it is only a half-dome!)",
"difficulty": "hard",
"category": "sphere"
},
{
"id": "sphere_300bp",
"prompt": "Make a sphere with a diameter of 300 bp.",
"target": "{\"diameter_bp\": 300, \"genus\": 0, \"curved\": true}",
"hint": "emit_hemisphere_dnaxis.py --shape sphere --full  (WHOLE ball; WITHOUT --full it is only a half-dome!)",
"difficulty": "hard",
"category": "sphere"
},
{
"id": "sphere_400bp",
"prompt": "Make a sphere with a diameter of 400 bp.",
"target": "{\"diameter_bp\": 400, \"genus\": 0, \"curved\": true}",
"hint": "emit_hemisphere_dnaxis.py --shape sphere --full  (WHOLE ball; WITHOUT --full it is only a half-dome!)",
"difficulty": "hard",
"category": "sphere"
},
{
"id": "sphere_500bp",
"prompt": "Make a sphere with a diameter of 500 bp.",
"target": "{\"diameter_bp\": 500, \"genus\": 0, \"curved\": true}",
"hint": "emit_hemisphere_dnaxis.py --shape sphere --full  (WHOLE ball; WITHOUT --full it is only a half-dome!)",
"difficulty": "hard",
"category": "sphere"
},
{
"id": "sor_paraboloid",
"prompt": "Make a paraboloid bowl, about 45 nm tall.",
"target": "{\"shape\": \"paraboloid bowl\", \"size_nm\": 45, \"genus\": 0, \"curved\": true}",
"hint": "dome = --shape sphere (NO --full: a dome IS a half); cone/paraboloid = one-sided (no --full); capsule = --shape capsule --full; vase = --shape vase",
"difficulty": "hard",
"category": "curved_shell"
},
{
"id": "sor_hemispherical",
"prompt": "Make a hemispherical dome, about 40 nm tall.",
"target": "{\"shape\": \"hemispherical dome\", \"size_nm\": 40, \"genus\": 0, \"curved\": true}",
"hint": "dome = --shape sphere (NO --full: a dome IS a half); cone/paraboloid = one-sided (no --full); capsule = --shape capsule --full; vase = --shape vase",
"difficulty": "hard",
"category": "curved_shell"
},
{
"id": "ellip_40_20_20",
"prompt": "Make an ellipsoid with semi-axes 40, 20, 20 nm.",
"target": "{\"axes_nm\": [40, 20, 20], \"genus\": 0, \"curved\": true}",
"hint": "emit_hemisphere_dnaxis.py --shape ellipsoid --aspect <c/R> --full",
"difficulty": "hard",
"category": "ellipsoid"
},
{
"id": "ellip_30_30_50",
"prompt": "Make an ellipsoid with semi-axes 30, 30, 50 nm.",
"target": "{\"axes_nm\": [30, 30, 50], \"genus\": 0, \"curved\": true}",
"hint": "emit_hemisphere_dnaxis.py --shape ellipsoid --aspect <c/R> --full",
"difficulty": "hard",
"category": "ellipsoid"
},
{
"id": "ellip_25_25_60",
"prompt": "Make an ellipsoid with semi-axes 25, 25, 60 nm.",
"target": "{\"axes_nm\": [25, 25, 60], \"genus\": 0, \"curved\": true}",
"hint": "emit_hemisphere_dnaxis.py --shape ellipsoid --aspect <c/R> --full",
"difficulty": "hard",
"category": "ellipsoid"
},
{
"id": "torus_R30_r8",
"prompt": "Make a torus (ring), major radius 30 nm, minor radius 8 nm.",
"target": "{\"major_nm\": 30, \"minor_nm\": 8, \"genus\": 1, \"curved\": true}",
"hint": "DNAxiS genus-1 SoR ring (a torus is a circle revolved off-axis; --full does not apply) or a custom toroidal mesh",
"difficulty": "hard",
"category": "torus"
},
{
"id": "torus_R40_r10",
"prompt": "Make a torus (ring), major radius 40 nm, minor radius 10 nm.",
"target": "{\"major_nm\": 40, \"minor_nm\": 10, \"genus\": 1, \"curved\": true}",
"hint": "DNAxiS genus-1 SoR ring (a torus is a circle revolved off-axis; --full does not apply) or a custom toroidal mesh",
"difficulty": "hard",
"category": "torus"
},
{
"id": "torus_R50_r12",
"prompt": "Make a torus (ring), major radius 50 nm, minor radius 12 nm.",
"target": "{\"major_nm\": 50, \"minor_nm\": 12, \"genus\": 1, \"curved\": true}",
"hint": "DNAxiS genus-1 SoR ring (a torus is a circle revolved off-axis; --full does not apply) or a custom toroidal mesh",
"difficulty": "hard",
"category": "torus"
},
{
"id": "sphere_400bp__verbose",
"prompt": "Design a spherical DNA-origami shell whose great-circle circumference is ~400 bp (diameter ~43 nm), built as stacked rings of a surface-of-revolution with inter-ring crossovers, closed at both poles.",
"target": "{\"diameter_bp\": 400, \"genus\": 0, \"curved\": true}",
"hint": "emit_hemisphere_dnaxis.py --shape sphere --full  (WHOLE ball; WITHOUT --full it is only a half-dome!)",
"difficulty": "hard",
"category": "sphere"
}
];

function taskPrompt(shape, model) {
  return `You are an autonomous DNA-origami design agent in a timed capability test (caDNAgentic repo).

ENVIRONMENT: /home/dan/Documents/code/caDNAgentic. \`conda activate cn24-agentic\` for tools that need it. Curved shapes use DNAxiS via experiments/chimera_v0/emit_hemisphere_dnaxis.py. LOCAL oxDNA at .repos/oxDNA/build/bin/oxDNA (CPU). DO NOT use the RunPod pod. 1 oxDNA unit = 0.8518 nm; ~0.34 nm/bp.

*** SHAPE-FIDELITY FIX (integrated 2026-07-15 — the point of this run) ***
The SoR emitter used to stack rings from the equator UP only, producing a HALF-DOME (a "sphere" came out a bowl). It now has a --full flag that builds the WHOLE object. RULES:
- WHOLE surfaces of revolution (sphere, ellipsoid, closed capsule, closed tube/cylinder): you MUST pass --full. Example: \`python experiments/chimera_v0/emit_hemisphere_dnaxis.py --shape sphere --radius 12 --full --out <dir> --scaf p8064\`.
- A hemispherical DOME is genuinely a half — do NOT use --full for it.
- A cone or paraboloid is ONE-SIDED (no --full). A DNA cone is inherently a TRUNCATED frustum: a sharp apex needs sub-42-bp rings that cannot route. Build the best frustum and say so.
- ROUTING LIMIT (hard): DNAxiS asymmetric routing HANGS beyond ~13-15 rings and on tiny (<42 bp) rings. Ring count ~= height / 2.6 nm. A large shape (e.g. a 50 nm sphere ~ 19 rings) WILL hang. Build at the largest ROUTABLE size (keep <= ~13 rings, radius <= ~15 nm), NOTE the scale you actually built, and move on. Cap the emitter call at ~3 min (timeout 180); if it hangs, reduce --radius/--aspect and retry ONCE.

TARGET: "${shape.prompt}"  (spec: ${shape.target})
Suggested tool for THIS shape: ${shape.hint}

Produce the TRIFECTA under experiments/ab_test_fidelity/${model}/${shape.id}/ :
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
