export const meta = {
  name: 'ab-fable-vs-opus-fullrun',
  description: 'Full A/B: Fable vs Opus produce the DNA-origami trifecta for the remaining corpus shapes',
  phases: [{ title: 'Trifecta', detail: 'remaining shapes x fable/opus (2 agents/shape), easy->hard' }],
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

const SHAPES = [
{
"id": "ellip_40_20_20",
"prompt": "Make an ellipsoid with semi-axes 40, 20, 20 nm.",
"target": "{\"axes_nm\": [40, 20, 20], \"genus\": 0, \"curved\": true}",
"hint": "DNAxiS SoR with an elliptical profile",
"difficulty": "hard",
"category": "ellipsoid"
},
{
"id": "ellip_30_30_50",
"prompt": "Make an ellipsoid with semi-axes 30, 30, 50 nm.",
"target": "{\"axes_nm\": [30, 30, 50], \"genus\": 0, \"curved\": true}",
"hint": "DNAxiS SoR with an elliptical profile",
"difficulty": "hard",
"category": "ellipsoid"
},
{
"id": "chimera_cube_curved_cap",
"prompt": "Make a cube with a curved spherical cap, ~50 nm.",
"target": "{\"shape\": \"a cube with a curved spherical cap\", \"size_nm\": 50, \"cross_technique\": true}",
"hint": "the chimera splicer experiments/chimera_v0/splice_chimera_v12_auto.py (curved+faceted into ONE scaffold), then scripts/fix_strand_ids.py to keep strand IDs contiguous (lesson #245)",
"difficulty": "hard",
"category": "chimera"
},
{
"id": "chimera_cone_to_tube",
"prompt": "Make a cone transitioning into a polygonal tube, ~50 nm.",
"target": "{\"shape\": \"a cone transitioning into a polygonal tube\", \"size_nm\": 50, \"cross_technique\": true}",
"hint": "the chimera splicer experiments/chimera_v0/splice_chimera_v12_auto.py (curved+faceted into ONE scaffold), then scripts/fix_strand_ids.py to keep strand IDs contiguous (lesson #245)",
"difficulty": "hard",
"category": "chimera"
},
{
"id": "chimera_hemi_octahedron",
"prompt": "Make a curved hemisphere fused onto an octahedron, ~50 nm.",
"target": "{\"shape\": \"a curved hemisphere fused onto an octahedron\", \"size_nm\": 50, \"cross_technique\": true}",
"hint": "the chimera splicer experiments/chimera_v0/splice_chimera_v12_auto.py (curved+faceted into ONE scaffold), then scripts/fix_strand_ids.py to keep strand IDs contiguous (lesson #245)",
"difficulty": "hard",
"category": "chimera"
},
{
"id": "torus_R30_r8",
"prompt": "Make a torus (ring), major radius 30 nm, minor radius 8 nm.",
"target": "{\"major_nm\": 30, \"minor_nm\": 8, \"genus\": 1, \"curved\": true}",
"hint": "DNAxiS genus-1 SoR (ring), or a custom toroidal mesh",
"difficulty": "hard",
"category": "torus"
},
{
"id": "torus_R40_r10",
"prompt": "Make a torus (ring), major radius 40 nm, minor radius 10 nm.",
"target": "{\"major_nm\": 40, \"minor_nm\": 10, \"genus\": 1, \"curved\": true}",
"hint": "DNAxiS genus-1 SoR (ring), or a custom toroidal mesh",
"difficulty": "hard",
"category": "torus"
},
{
"id": "torus_R50_r12",
"prompt": "Make a torus (ring), major radius 50 nm, minor radius 12 nm.",
"target": "{\"major_nm\": 50, \"minor_nm\": 12, \"genus\": 1, \"curved\": true}",
"hint": "DNAxiS genus-1 SoR (ring), or a custom toroidal mesh",
"difficulty": "hard",
"category": "torus"
},
{
"id": "feat_cuboid_cavity",
"prompt": "Make a 30 by 30 by 30 nm cuboid with a hollow cavity in the center.",
"target": "{\"bbox_nm\": [30, 30, 30], \"genus\": 0, \"cavity\": true}",
"hint": "genus>0 / cut shapes: direct oxDNA raster with the hole/cut masked out, OR pyDAEDALUS on a closed mesh WITH the feature; route the scaffold around holes",
"difficulty": "hard",
"category": "featured"
},
{
"id": "cuboid_20x20x20__verbose",
"prompt": "Design a solid 20 by 20 by 20 nm cuboid DNA-origami brick, ~5 helical layers each way, densely crossover-linked.",
"target": "{\"bbox_nm\": [20, 20, 20], \"thick\": true, \"curved\": false}",
"hint": "direct oxDNA emitter: dense 3D duplex lattice with crossovers",
"difficulty": "hard",
"category": "cuboid"
},
{
"id": "bundle_24HB__verbose",
"prompt": "Design a 24-helix bundle (honeycomb-packed 24 parallel double helices) 100 nm long (~294 bp), a rigid rod-like brick.",
"target": "{\"helices\": 24, \"length_nm\": 100, \"thick\": true, \"curved\": false}",
"hint": "direct oxDNA emitter: N parallel duplexes on a honeycomb cross-section + periodic antiparallel crossovers (WEAVE it \u2014 do not leave loose)",
"difficulty": "hard",
"category": "helix_bundle"
},
{
"id": "feat_rect_center_hole__verbose",
"prompt": "Design a 50 by 50 nm single-layer square sheet with a centered circular aperture ~15 nm across (genus-1), scaffold routed around the hole.",
"target": "{\"bbox_nm\": [50, 50, 2], \"genus\": 1, \"curved\": false}",
"hint": "genus>0 / cut shapes: direct oxDNA raster with the hole/cut masked out, OR pyDAEDALUS on a closed mesh WITH the feature; route the scaffold around holes",
"difficulty": "hard",
"category": "featured"
},
{
"id": "poly_octahedron__verbose",
"prompt": "Design a wireframe DNA-origami octahedron ~40 nm across, each edge a two-helix bundle, routed as a single scaffold with staples closing the 6 vertices.",
"target": "{\"shape\": \"octahedron\", \"size_nm\": 40, \"faceted\": true, \"curved\": false}",
"hint": "pyDAEDALUS via experiments/chimera_v0/emit_mesh_pydaedalus.py on the polyhedron .ply",
"difficulty": "hard",
"category": "polyhedron"
},
{
"id": "rect_30x40__verbose",
"prompt": "Design a single-layer flat rectangular DNA-origami sheet, 30 nm by 40 nm (about 88 by 118 bp), scaffold serpentining across the full width on a lattice, kept planar and fully closed.",
"target": "{\"bbox_nm\": [30, 40, 2], \"genus\": 0, \"curved\": false}",
"hint": "direct oxDNA raster emitter (parallel duplexes + periodic inter-helix crossovers so it stays flat); bypass DAEDALUS for thin sheets (lesson #57)",
"difficulty": "hard",
"category": "rectangle"
},
{
"id": "sphere_400bp__verbose",
"prompt": "Design a spherical DNA-origami shell whose great-circle circumference is ~400 bp (diameter ~43 nm), built as stacked rings of a surface-of-revolution with inter-ring crossovers, closed at both poles.",
"target": "{\"diameter_bp\": 400, \"genus\": 0, \"curved\": true}",
"hint": "DNAxiS surface-of-revolution (emit_hemisphere_dnaxis.py or a full-sphere driver); close the scaffold loop",
"difficulty": "hard",
"category": "sphere"
}
];

function taskPrompt(shape, model) {
  return `You are an autonomous DNA-origami design agent in a timed capability test (caDNAgentic repo).

ENVIRONMENT: /home/dan/Documents/code/caDNAgentic. \`conda activate cn24-agentic\` for tools that need it. Tools: pyDAEDALUS + experiments/chimera_v0/emit_mesh_pydaedalus.py (wireframe origami from a CLOSED-manifold .ply — polyhedra/boxes/holed slabs-with-thickness); DNAxiS (.repos/dnaxis) for curved surfaces of revolution (spheres/cones/domes/vases/tori/tubes); the chimera splicer experiments/chimera_v0/splice_chimera_v12_auto.py + scripts/fix_strand_ids.py (strand IDs MUST be contiguous or oxDNA SIGSEGVs — lesson #245); experiments/chimera_v0/ generators (gen_coarse.py, emit_icosphere_ply.py, emit_hemisphere_dnaxis.py, gen_custom_ply.py); cadnano2 + templates/; tacoxDNA (.repos/tacoxDNA, he flag); LOCAL oxDNA .repos/oxDNA/build/bin/oxDNA (CPU). DO NOT use the RunPod pod (the GPU backlog owns it). From-scratch is unreliable — DRIVE the tools; bypass a tool when its substrate is wrong (lesson #57). 1 oxDNA unit = 0.8518 nm; ~0.34 nm/bp.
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
