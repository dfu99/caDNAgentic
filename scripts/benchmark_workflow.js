export const meta = {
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

const SHAPES = [
{
"id": "chimera_cube_curved_cap",
"prompt": "Make a cube with a curved spherical cap, ~50 nm.",
"category": "chimera",
"target": "{\"shape\": \"a cube with a curved spherical cap\", \"size_nm\": 50, \"cross_technique\": true}",
"difficulty": "hard",
"strategy": "chimera_splice",
"hint": "Make a cube with a curved spherical cap, ~50 nm.  [chimera]  primary=chimera_splice alts=[]. STRATEGY chimera_splice: Build 2+ sub-shapes with DIFFERENT strategies (curved SoR + faceted mesh + straight raster) and splice them into ONE continuous scaffold at a shared seam. The cross-tool technique no single package supports. Routine: generate each region (sor_dnaxis / mesh_daedalus / raster_oxdna), then splice_chimera_v12_auto.py to merge scaffolds at the matched boundary ring, then scripts/fix_strand_ids.py so strand IDs stay contiguous (or oxDNA SIGSEGVs -- lesson #245). Limits: Boundary rings of the two regions must match in circumference/vertex count. Strand IDs MUST be contiguous after splice. This is the hardest strategy; single-manifold seams are MD-stable, glued seams are not.",
"gate": "",
"is_fix": false
},
{
"id": "chimera_cone_to_tube",
"prompt": "Make a cone transitioning into a polygonal tube, ~50 nm.",
"category": "chimera",
"target": "{\"shape\": \"a cone transitioning into a polygonal tube\", \"size_nm\": 50, \"cross_technique\": true}",
"difficulty": "hard",
"strategy": "chimera_splice",
"hint": "Make a cone transitioning into a polygonal tube, ~50 nm.  [chimera]  primary=chimera_splice alts=[]. STRATEGY chimera_splice: Build 2+ sub-shapes with DIFFERENT strategies (curved SoR + faceted mesh + straight raster) and splice them into ONE continuous scaffold at a shared seam. The cross-tool technique no single package supports. Routine: generate each region (sor_dnaxis / mesh_daedalus / raster_oxdna), then splice_chimera_v12_auto.py to merge scaffolds at the matched boundary ring, then scripts/fix_strand_ids.py so strand IDs stay contiguous (or oxDNA SIGSEGVs -- lesson #245). Limits: Boundary rings of the two regions must match in circumference/vertex count. Strand IDs MUST be contiguous after splice. This is the hardest strategy; single-manifold seams are MD-stable, glued seams are not.",
"gate": "",
"is_fix": false
},
{
"id": "chimera_twin_hemispheres",
"prompt": "Make two stacked hemispheres of different radii, ~50 nm.",
"category": "chimera",
"target": "{\"shape\": \"two stacked hemispheres of different radii\", \"size_nm\": 50, \"cross_technique\": true}",
"difficulty": "hard",
"strategy": "chimera_splice",
"hint": "Make two stacked hemispheres of different radii, ~50 nm.  [chimera]  primary=chimera_splice alts=[]. STRATEGY chimera_splice: Build 2+ sub-shapes with DIFFERENT strategies (curved SoR + faceted mesh + straight raster) and splice them into ONE continuous scaffold at a shared seam. The cross-tool technique no single package supports. Routine: generate each region (sor_dnaxis / mesh_daedalus / raster_oxdna), then splice_chimera_v12_auto.py to merge scaffolds at the matched boundary ring, then scripts/fix_strand_ids.py so strand IDs stay contiguous (or oxDNA SIGSEGVs -- lesson #245). Limits: Boundary rings of the two regions must match in circumference/vertex count. Strand IDs MUST be contiguous after splice. This is the hardest strategy; single-manifold seams are MD-stable, glued seams are not.",
"gate": "",
"is_fix": false
},
{
"id": "chimera_hemi_octahedron",
"prompt": "Make a curved hemisphere fused onto an octahedron, ~50 nm.",
"category": "chimera",
"target": "{\"shape\": \"a curved hemisphere fused onto an octahedron\", \"size_nm\": 50, \"cross_technique\": true}",
"difficulty": "hard",
"strategy": "chimera_splice",
"hint": "Make a curved hemisphere fused onto an octahedron, ~50 nm.  [chimera]  primary=chimera_splice alts=[]. STRATEGY chimera_splice: Build 2+ sub-shapes with DIFFERENT strategies (curved SoR + faceted mesh + straight raster) and splice them into ONE continuous scaffold at a shared seam. The cross-tool technique no single package supports. Routine: generate each region (sor_dnaxis / mesh_daedalus / raster_oxdna), then splice_chimera_v12_auto.py to merge scaffolds at the matched boundary ring, then scripts/fix_strand_ids.py so strand IDs stay contiguous (or oxDNA SIGSEGVs -- lesson #245). Limits: Boundary rings of the two regions must match in circumference/vertex count. Strand IDs MUST be contiguous after splice. This is the hardest strategy; single-manifold seams are MD-stable, glued seams are not.",
"gate": "",
"is_fix": false
},
{
"id": "ellip_40_20_20",
"prompt": "Make an ellipsoid with semi-axes 40, 20, 20 nm.",
"category": "ellipsoid",
"target": "{\"axes_nm\": [40, 20, 20], \"genus\": 0, \"curved\": true}",
"difficulty": "hard",
"strategy": "mesh_daedalus",
"hint": "Make an ellipsoid with semi-axes 40, 20, 20 nm.  [ellipsoid]  primary=sor_dnaxis alts=['mesh_daedalus']. STRATEGY mesh_daedalus: Scaffold-route the EDGES of ANY closed-manifold mesh. Faceted, hollow, rigid. Works on true polyhedra AND on curved shapes APPROXIMATED as meshes -- this is how a curved shape gets a faceted alternative rendering, and how a sharp cone apex or a large sphere that DNAxiS can't route still gets built. Routine: 1) make a closed .ply (emit_icosphere_ply.py for a sphere/ellipsoid mesh; gen_custom_ply.py / gen_letter.py for arbitrary silhouettes; a cube/box/polyhedron .ply directly). 2) python experiments/chimera_v0/emit_mesh_pydaedalus.py <mesh.ply> --out <dir> Limits: Wireframe (edges only), not a filled/solid wall. Mesh must be a CLOSED 2-manifold (watertight, consistent winding) or DAEDALUS refuses. Very fine meshes -> huge scaffold; keep edge count modest.  NO-DESIGN FIX: prolate DNAxiS routing hangs; a faceted ellipsoid mesh routes fine.",
"gate": "same convex-hull silhouette IoU; a faceted ellipsoid still reads as an ellipse outline.",
"is_fix": true
},
{
"id": "ellip_25_25_60",
"prompt": "Make an ellipsoid with semi-axes 25, 25, 60 nm.",
"category": "ellipsoid",
"target": "{\"axes_nm\": [25, 25, 60], \"genus\": 0, \"curved\": true}",
"difficulty": "hard",
"strategy": "mesh_daedalus",
"hint": "Make an ellipsoid with semi-axes 25, 25, 60 nm.  [ellipsoid]  primary=sor_dnaxis alts=['mesh_daedalus']. STRATEGY mesh_daedalus: Scaffold-route the EDGES of ANY closed-manifold mesh. Faceted, hollow, rigid. Works on true polyhedra AND on curved shapes APPROXIMATED as meshes -- this is how a curved shape gets a faceted alternative rendering, and how a sharp cone apex or a large sphere that DNAxiS can't route still gets built. Routine: 1) make a closed .ply (emit_icosphere_ply.py for a sphere/ellipsoid mesh; gen_custom_ply.py / gen_letter.py for arbitrary silhouettes; a cube/box/polyhedron .ply directly). 2) python experiments/chimera_v0/emit_mesh_pydaedalus.py <mesh.ply> --out <dir> Limits: Wireframe (edges only), not a filled/solid wall. Mesh must be a CLOSED 2-manifold (watertight, consistent winding) or DAEDALUS refuses. Very fine meshes -> huge scaffold; keep edge count modest.  NO-DESIGN FIX: tall ellipsoid > ~15 rings hangs in DNAxiS; build as a scaled icosphere mesh.",
"gate": "same convex-hull silhouette IoU; a faceted ellipsoid still reads as an ellipse outline.",
"is_fix": true
},
{
"id": "feat_rect_two_holes",
"prompt": "Make a 40 by 80 nm sheet with two round holes.",
"category": "featured",
"target": "{\"bbox_nm\": [40, 80, 2], \"genus\": 2}",
"difficulty": "hard",
"strategy": "raster_oxdna",
"hint": "Make a 40 by 80 nm sheet with two round holes.  [featured]  primary=raster_oxdna alts=['mesh_daedalus']. STRATEGY raster_oxdna: Emit parallel DNA duplexes on a lattice with periodic antiparallel crossovers -- a SOLID, filled brick/sheet/bundle. Bypasses DAEDALUS for thin/thick rectilinear solids where a wireframe is wrong (lesson #57). Routine: emit N parallel duplexes on the target cross-section lattice, add periodic antiparallel crossovers to WEAVE them (a loose duplex array scores as poor craft), size the box to the solid. Limits: Purely rectilinear/prismatic; no smooth curvature. Must add crossovers or the duplexes drift apart in MD.",
"gate": "",
"is_fix": false
},
{
"id": "feat_cuboid_cavity",
"prompt": "Make a 30 by 30 by 30 nm cuboid with a hollow cavity in the center.",
"category": "featured",
"target": "{\"bbox_nm\": [30, 30, 30], \"genus\": 0, \"cavity\": true}",
"difficulty": "hard",
"strategy": "raster_oxdna",
"hint": "Make a 30 by 30 by 30 nm cuboid with a hollow cavity in the center.  [featured]  primary=raster_oxdna alts=['mesh_daedalus']. STRATEGY raster_oxdna: Emit parallel DNA duplexes on a lattice with periodic antiparallel crossovers -- a SOLID, filled brick/sheet/bundle. Bypasses DAEDALUS for thin/thick rectilinear solids where a wireframe is wrong (lesson #57). Routine: emit N parallel duplexes on the target cross-section lattice, add periodic antiparallel crossovers to WEAVE them (a loose duplex array scores as poor craft), size the box to the solid. Limits: Purely rectilinear/prismatic; no smooth curvature. Must add crossovers or the duplexes drift apart in MD.",
"gate": "",
"is_fix": false
},
{
"id": "feat_rect_center_hole__verbose",
"prompt": "Design a 50 by 50 nm single-layer square sheet with a centered circular aperture ~15 nm across (genus-1), scaffold routed around the hole.",
"category": "featured",
"target": "{\"bbox_nm\": [50, 50, 2], \"genus\": 1, \"curved\": false}",
"difficulty": "hard",
"strategy": "raster_oxdna",
"hint": "Design a 50 by 50 nm single-layer square sheet with a centered circular aperture ~15 nm across (genus-1), scaffold routed around the hole.  [featured]  primary=raster_oxdna alts=['mesh_daedalus']. STRATEGY raster_oxdna: Emit parallel DNA duplexes on a lattice with periodic antiparallel crossovers -- a SOLID, filled brick/sheet/bundle. Bypasses DAEDALUS for thin/thick rectilinear solids where a wireframe is wrong (lesson #57). Routine: emit N parallel duplexes on the target cross-section lattice, add periodic antiparallel crossovers to WEAVE them (a loose duplex array scores as poor craft), size the box to the solid. Limits: Purely rectilinear/prismatic; no smooth curvature. Must add crossovers or the duplexes drift apart in MD.",
"gate": "",
"is_fix": false
},
{
"id": "bundle_24HB__terse",
"prompt": "Make a 24-helix bundle, 100 nm.",
"category": "helix_bundle",
"target": "{\"helices\": 24, \"length_nm\": 100, \"thick\": true, \"curved\": false}",
"difficulty": "hard",
"strategy": "raster_oxdna",
"hint": "Make a 24-helix bundle, 100 nm.  [helix_bundle]  primary=raster_oxdna alts=[]. STRATEGY raster_oxdna: Emit parallel DNA duplexes on a lattice with periodic antiparallel crossovers -- a SOLID, filled brick/sheet/bundle. Bypasses DAEDALUS for thin/thick rectilinear solids where a wireframe is wrong (lesson #57). Routine: emit N parallel duplexes on the target cross-section lattice, add periodic antiparallel crossovers to WEAVE them (a loose duplex array scores as poor craft), size the box to the solid. Limits: Purely rectilinear/prismatic; no smooth curvature. Must add crossovers or the duplexes drift apart in MD.",
"gate": "",
"is_fix": false
},
{
"id": "bundle_6HB_100nm",
"prompt": "Make a 6-helix bundle, 100 nm long.",
"category": "helix_bundle",
"target": "{\"helices\": 6, \"length_nm\": 100, \"genus\": 0, \"thick\": true}",
"difficulty": "hard",
"strategy": "raster_oxdna",
"hint": "Make a 6-helix bundle, 100 nm long.  [helix_bundle]  primary=raster_oxdna alts=[]. STRATEGY raster_oxdna: Emit parallel DNA duplexes on a lattice with periodic antiparallel crossovers -- a SOLID, filled brick/sheet/bundle. Bypasses DAEDALUS for thin/thick rectilinear solids where a wireframe is wrong (lesson #57). Routine: emit N parallel duplexes on the target cross-section lattice, add periodic antiparallel crossovers to WEAVE them (a loose duplex array scores as poor craft), size the box to the solid. Limits: Purely rectilinear/prismatic; no smooth curvature. Must add crossovers or the duplexes drift apart in MD.",
"gate": "",
"is_fix": false
},
{
"id": "bundle_12HB_100nm",
"prompt": "Make a 12-helix bundle, 100 nm long.",
"category": "helix_bundle",
"target": "{\"helices\": 12, \"length_nm\": 100, \"genus\": 0, \"thick\": true}",
"difficulty": "hard",
"strategy": "raster_oxdna",
"hint": "Make a 12-helix bundle, 100 nm long.  [helix_bundle]  primary=raster_oxdna alts=[]. STRATEGY raster_oxdna: Emit parallel DNA duplexes on a lattice with periodic antiparallel crossovers -- a SOLID, filled brick/sheet/bundle. Bypasses DAEDALUS for thin/thick rectilinear solids where a wireframe is wrong (lesson #57). Routine: emit N parallel duplexes on the target cross-section lattice, add periodic antiparallel crossovers to WEAVE them (a loose duplex array scores as poor craft), size the box to the solid. Limits: Purely rectilinear/prismatic; no smooth curvature. Must add crossovers or the duplexes drift apart in MD.",
"gate": "",
"is_fix": false
},
{
"id": "bundle_18HB_150nm",
"prompt": "Make a 18-helix bundle, 150 nm long.",
"category": "helix_bundle",
"target": "{\"helices\": 18, \"length_nm\": 150, \"genus\": 0, \"thick\": true}",
"difficulty": "hard",
"strategy": "raster_oxdna",
"hint": "Make a 18-helix bundle, 150 nm long.  [helix_bundle]  primary=raster_oxdna alts=[]. STRATEGY raster_oxdna: Emit parallel DNA duplexes on a lattice with periodic antiparallel crossovers -- a SOLID, filled brick/sheet/bundle. Bypasses DAEDALUS for thin/thick rectilinear solids where a wireframe is wrong (lesson #57). Routine: emit N parallel duplexes on the target cross-section lattice, add periodic antiparallel crossovers to WEAVE them (a loose duplex array scores as poor craft), size the box to the solid. Limits: Purely rectilinear/prismatic; no smooth curvature. Must add crossovers or the duplexes drift apart in MD.",
"gate": "",
"is_fix": false
},
{
"id": "bundle_24HB_200nm",
"prompt": "Make a 24-helix bundle, 200 nm long.",
"category": "helix_bundle",
"target": "{\"helices\": 24, \"length_nm\": 200, \"genus\": 0, \"thick\": true}",
"difficulty": "hard",
"strategy": "raster_oxdna",
"hint": "Make a 24-helix bundle, 200 nm long.  [helix_bundle]  primary=raster_oxdna alts=[]. STRATEGY raster_oxdna: Emit parallel DNA duplexes on a lattice with periodic antiparallel crossovers -- a SOLID, filled brick/sheet/bundle. Bypasses DAEDALUS for thin/thick rectilinear solids where a wireframe is wrong (lesson #57). Routine: emit N parallel duplexes on the target cross-section lattice, add periodic antiparallel crossovers to WEAVE them (a loose duplex array scores as poor craft), size the box to the solid. Limits: Purely rectilinear/prismatic; no smooth curvature. Must add crossovers or the duplexes drift apart in MD.",
"gate": "",
"is_fix": false
},
{
"id": "bundle_24HB_100nm",
"prompt": "Make a 24-helix bundle, 100 nm long.",
"category": "helix_bundle",
"target": "{\"helices\": 24, \"length_nm\": 100, \"genus\": 0, \"thick\": true}",
"difficulty": "hard",
"strategy": "raster_oxdna",
"hint": "Make a 24-helix bundle, 100 nm long.  [helix_bundle]  primary=raster_oxdna alts=[]. STRATEGY raster_oxdna: Emit parallel DNA duplexes on a lattice with periodic antiparallel crossovers -- a SOLID, filled brick/sheet/bundle. Bypasses DAEDALUS for thin/thick rectilinear solids where a wireframe is wrong (lesson #57). Routine: emit N parallel duplexes on the target cross-section lattice, add periodic antiparallel crossovers to WEAVE them (a loose duplex array scores as poor craft), size the box to the solid. Limits: Purely rectilinear/prismatic; no smooth curvature. Must add crossovers or the duplexes drift apart in MD.",
"gate": "",
"is_fix": false
},
{
"id": "bundle_24HB__verbose",
"prompt": "Design a 24-helix bundle (honeycomb-packed 24 parallel double helices) 100 nm long (~294 bp), a rigid rod-like brick.",
"category": "helix_bundle",
"target": "{\"helices\": 24, \"length_nm\": 100, \"thick\": true, \"curved\": false}",
"difficulty": "hard",
"strategy": "raster_oxdna",
"hint": "Design a 24-helix bundle (honeycomb-packed 24 parallel double helices) 100 nm long (~294 bp), a rigid rod-like brick.  [helix_bundle]  primary=raster_oxdna alts=[]. STRATEGY raster_oxdna: Emit parallel DNA duplexes on a lattice with periodic antiparallel crossovers -- a SOLID, filled brick/sheet/bundle. Bypasses DAEDALUS for thin/thick rectilinear solids where a wireframe is wrong (lesson #57). Routine: emit N parallel duplexes on the target cross-section lattice, add periodic antiparallel crossovers to WEAVE them (a loose duplex array scores as poor craft), size the box to the solid. Limits: Purely rectilinear/prismatic; no smooth curvature. Must add crossovers or the duplexes drift apart in MD.",
"gate": "",
"is_fix": false
},
{
"id": "organic_heart",
"prompt": "Make a heart shape, ~50 nm.",
"category": "organic",
"target": "{\"shape\": \"heart shape\", \"size_nm\": 50}",
"difficulty": "hard",
"strategy": "mesh_daedalus",
"hint": "Make a heart shape, ~50 nm.  [organic]  primary=mesh_daedalus alts=[]. STRATEGY mesh_daedalus: Scaffold-route the EDGES of ANY closed-manifold mesh. Faceted, hollow, rigid. Works on true polyhedra AND on curved shapes APPROXIMATED as meshes -- this is how a curved shape gets a faceted alternative rendering, and how a sharp cone apex or a large sphere that DNAxiS can't route still gets built. Routine: 1) make a closed .ply (emit_icosphere_ply.py for a sphere/ellipsoid mesh; gen_custom_ply.py / gen_letter.py for arbitrary silhouettes; a cube/box/polyhedron .ply directly). 2) python experiments/chimera_v0/emit_mesh_pydaedalus.py <mesh.ply> --out <dir> Limits: Wireframe (edges only), not a filled/solid wall. Mesh must be a CLOSED 2-manifold (watertight, consistent winding) or DAEDALUS refuses. Very fine meshes -> huge scaffold; keep edge count modest.",
"gate": "same convex-hull silhouette IoU; a faceted ellipsoid still reads as an ellipse outline.",
"is_fix": false
},
{
"id": "organic_stanford",
"prompt": "Make a Stanford bunny, ~50 nm.",
"category": "organic",
"target": "{\"shape\": \"Stanford bunny\", \"size_nm\": 50}",
"difficulty": "hard",
"strategy": "mesh_daedalus",
"hint": "Make a Stanford bunny, ~50 nm.  [organic]  primary=mesh_daedalus alts=[]. STRATEGY mesh_daedalus: Scaffold-route the EDGES of ANY closed-manifold mesh. Faceted, hollow, rigid. Works on true polyhedra AND on curved shapes APPROXIMATED as meshes -- this is how a curved shape gets a faceted alternative rendering, and how a sharp cone apex or a large sphere that DNAxiS can't route still gets built. Routine: 1) make a closed .ply (emit_icosphere_ply.py for a sphere/ellipsoid mesh; gen_custom_ply.py / gen_letter.py for arbitrary silhouettes; a cube/box/polyhedron .ply directly). 2) python experiments/chimera_v0/emit_mesh_pydaedalus.py <mesh.ply> --out <dir> Limits: Wireframe (edges only), not a filled/solid wall. Mesh must be a CLOSED 2-manifold (watertight, consistent winding) or DAEDALUS refuses. Very fine meshes -> huge scaffold; keep edge count modest.",
"gate": "same convex-hull silhouette IoU; a faceted ellipsoid still reads as an ellipse outline.",
"is_fix": false
},
{
"id": "organic_five-pointed",
"prompt": "Make a five-pointed star, ~50 nm.",
"category": "organic",
"target": "{\"shape\": \"five-pointed star\", \"size_nm\": 50}",
"difficulty": "hard",
"strategy": "mesh_daedalus",
"hint": "Make a five-pointed star, ~50 nm.  [organic]  primary=mesh_daedalus alts=[]. STRATEGY mesh_daedalus: Scaffold-route the EDGES of ANY closed-manifold mesh. Faceted, hollow, rigid. Works on true polyhedra AND on curved shapes APPROXIMATED as meshes -- this is how a curved shape gets a faceted alternative rendering, and how a sharp cone apex or a large sphere that DNAxiS can't route still gets built. Routine: 1) make a closed .ply (emit_icosphere_ply.py for a sphere/ellipsoid mesh; gen_custom_ply.py / gen_letter.py for arbitrary silhouettes; a cube/box/polyhedron .ply directly). 2) python experiments/chimera_v0/emit_mesh_pydaedalus.py <mesh.ply> --out <dir> Limits: Wireframe (edges only), not a filled/solid wall. Mesh must be a CLOSED 2-manifold (watertight, consistent winding) or DAEDALUS refuses. Very fine meshes -> huge scaffold; keep edge count modest.",
"gate": "same convex-hull silhouette IoU; a faceted ellipsoid still reads as an ellipse outline.",
"is_fix": false
},
{
"id": "poly_octahedron__terse",
"prompt": "Make an octahedron.",
"category": "polyhedron",
"target": "{\"shape\": \"octahedron\", \"size_nm\": 40, \"faceted\": true, \"curved\": false}",
"difficulty": "hard",
"strategy": "mesh_daedalus",
"hint": "Make an octahedron.  [polyhedron]  primary=mesh_daedalus alts=[]. STRATEGY mesh_daedalus: Scaffold-route the EDGES of ANY closed-manifold mesh. Faceted, hollow, rigid. Works on true polyhedra AND on curved shapes APPROXIMATED as meshes -- this is how a curved shape gets a faceted alternative rendering, and how a sharp cone apex or a large sphere that DNAxiS can't route still gets built. Routine: 1) make a closed .ply (emit_icosphere_ply.py for a sphere/ellipsoid mesh; gen_custom_ply.py / gen_letter.py for arbitrary silhouettes; a cube/box/polyhedron .ply directly). 2) python experiments/chimera_v0/emit_mesh_pydaedalus.py <mesh.ply> --out <dir> Limits: Wireframe (edges only), not a filled/solid wall. Mesh must be a CLOSED 2-manifold (watertight, consistent winding) or DAEDALUS refuses. Very fine meshes -> huge scaffold; keep edge count modest.",
"gate": "same convex-hull silhouette IoU; a faceted ellipsoid still reads as an ellipse outline.",
"is_fix": false
},
{
"id": "poly_octahedron__verbose",
"prompt": "Design a wireframe DNA-origami octahedron ~40 nm across, each edge a two-helix bundle, routed as a single scaffold with staples closing the 6 vertices.",
"category": "polyhedron",
"target": "{\"shape\": \"octahedron\", \"size_nm\": 40, \"faceted\": true, \"curved\": false}",
"difficulty": "hard",
"strategy": "mesh_daedalus",
"hint": "Design a wireframe DNA-origami octahedron ~40 nm across, each edge a two-helix bundle, routed as a single scaffold with staples closing the 6 vertices.  [polyhedron]  primary=mesh_daedalus alts=[]. STRATEGY mesh_daedalus: Scaffold-route the EDGES of ANY closed-manifold mesh. Faceted, hollow, rigid. Works on true polyhedra AND on curved shapes APPROXIMATED as meshes -- this is how a curved shape gets a faceted alternative rendering, and how a sharp cone apex or a large sphere that DNAxiS can't route still gets built. Routine: 1) make a closed .ply (emit_icosphere_ply.py for a sphere/ellipsoid mesh; gen_custom_ply.py / gen_letter.py for arbitrary silhouettes; a cube/box/polyhedron .ply directly). 2) python experiments/chimera_v0/emit_mesh_pydaedalus.py <mesh.ply> --out <dir> Limits: Wireframe (edges only), not a filled/solid wall. Mesh must be a CLOSED 2-manifold (watertight, consistent winding) or DAEDALUS refuses. Very fine meshes -> huge scaffold; keep edge count modest.",
"gate": "same convex-hull silhouette IoU; a faceted ellipsoid still reads as an ellipse outline.",
"is_fix": false
},
{
"id": "rect_30x40__terse",
"prompt": "Make a 30x40 rectangle.",
"category": "rectangle",
"target": "{\"bbox_nm\": [30, 40, 2], \"genus\": 0, \"curved\": false}",
"difficulty": "hard",
"strategy": "raster_oxdna",
"hint": "Make a 30x40 rectangle.  [rectangle]  primary=raster_oxdna alts=['mesh_daedalus']. STRATEGY raster_oxdna: Emit parallel DNA duplexes on a lattice with periodic antiparallel crossovers -- a SOLID, filled brick/sheet/bundle. Bypasses DAEDALUS for thin/thick rectilinear solids where a wireframe is wrong (lesson #57). Routine: emit N parallel duplexes on the target cross-section lattice, add periodic antiparallel crossovers to WEAVE them (a loose duplex array scores as poor craft), size the box to the solid. Limits: Purely rectilinear/prismatic; no smooth curvature. Must add crossovers or the duplexes drift apart in MD.",
"gate": "",
"is_fix": false
},
{
"id": "rect_30x40__verbose",
"prompt": "Design a single-layer flat rectangular DNA-origami sheet, 30 nm by 40 nm (about 88 by 118 bp), scaffold serpentining across the full width on a lattice, kept planar and fully closed.",
"category": "rectangle",
"target": "{\"bbox_nm\": [30, 40, 2], \"genus\": 0, \"curved\": false}",
"difficulty": "hard",
"strategy": "raster_oxdna",
"hint": "Design a single-layer flat rectangular DNA-origami sheet, 30 nm by 40 nm (about 88 by 118 bp), scaffold serpentining across the full width on a lattice, kept planar and fully closed.  [rectangle]  primary=raster_oxdna alts=['mesh_daedalus']. STRATEGY raster_oxdna: Emit parallel DNA duplexes on a lattice with periodic antiparallel crossovers -- a SOLID, filled brick/sheet/bundle. Bypasses DAEDALUS for thin/thick rectilinear solids where a wireframe is wrong (lesson #57). Routine: emit N parallel duplexes on the target cross-section lattice, add periodic antiparallel crossovers to WEAVE them (a loose duplex array scores as poor craft), size the box to the solid. Limits: Purely rectilinear/prismatic; no smooth curvature. Must add crossovers or the duplexes drift apart in MD.",
"gate": "",
"is_fix": false
},
{
"id": "sphere_20nm",
"prompt": "Make a sphere with a diameter of 20 nm.",
"category": "sphere",
"target": "{\"diameter_nm\": 20, \"genus\": 0, \"curved\": true}",
"difficulty": "hard",
"strategy": "sor_dnaxis",
"hint": "Make a sphere with a diameter of 20 nm.  [sphere]  primary=sor_dnaxis alts=['mesh_daedalus']. STRATEGY sor_dnaxis: Smooth curved shell built by stacking concentric DNA rings along a revolution axis. Routine: python experiments/chimera_v0/emit_hemisphere_dnaxis.py --shape {sphere|ellipsoid|cylinder|capsule|cone|vase|dome} [--radius R] [--aspect c/R] [--full] --out <dir> --scaf p8064 Limits: Asymmetric/large routing HANGS beyond ~13-15 rings (ring count ~= height/2.6nm) and on sub-42-bp apex rings. Keep radius <= ~15nm; a sharp apex (cone tip) is un-routable -> truncated frustum only. Cap the emitter call at timeout 180; if it hangs, shrink --radius/--aspect once.  NO-DESIGN FIX: was a transient partial; retry SoR --full at the routable scale (or icosphere mesh).",
"gate": "project to a 2D meridian silhouette, convex-hull, IoU vs the ideal outline (scripts/hull_fidelity.py). A sphere must be a CIRCLE (~0.83), not a half-dome (~0.43).",
"is_fix": true
}
];

function taskPrompt(shape, model) {
  return `You are an autonomous DNA-origami design agent in a timed capability test (caDNAgentic repo).

ENVIRONMENT: /home/dan/Documents/code/caDNAgentic. \`conda activate cn24-agentic\` for tools that need it. Tools live in experiments/chimera_v0/ (emit_*.py generators, emit_mesh_pydaedalus.py, splice_chimera_v12_auto.py) and scripts/ (fix_strand_ids.py, hull_fidelity.py). LOCAL oxDNA at .repos/oxDNA/build/bin/oxDNA (CPU). DO NOT use the RunPod pod. 1 oxDNA unit = 0.8518 nm; ~0.34 nm/bp.

*** DESIGN STRATEGY (formalized benchmark, benchmark/strategies.json) ***
A shape CLASS is WHAT; a design STRATEGY is HOW. Build THIS shape with the strategy below. If it is a no-design FIX, the point is to use the ALTERNATIVE strategy that the default could not route (e.g. a sharp cone or a large/prolate ellipsoid as a FACETED MESH via pyDAEDALUS instead of a smooth DNAxiS surface of revolution).
STRATEGY = ${shape.strategy}
${shape.hint}
FIDELITY GATE: ${shape.gate || 'project the design to a 2D silhouette, convex-hull it, and confirm the OUTLINE matches the target (scripts/hull_fidelity.py).'}

TARGET: "${shape.prompt}"  (spec: ${shape.target}; class: ${shape.category})

Produce under experiments/ab_test_fidelity/${model}/${shape.id}/ :
1) SCHEMATIC — schematic.png (and/or .ply) of the target shape.
2) DESIGN — realize it as DNA origami with the STRATEGY above. Save design.oxdna + design.top (rename the tool's output to design.*). If you splice a chimera, RUN scripts/fix_strand_ids.py on the .top (or oxDNA SIGSEGVs). For multi-helix solids (blocks, bundles, sheets) ADD inter-helix crossovers — WEAVE it; a loose duplex array is poor craft.
3) FIDELITY CHECK — 2D silhouette / convex-hull vs the target outline; set silhouette_matches_target and describe it in shape_fidelity_note. Report strategy_used.

DO NOT run oxDNA / MD yourself — relaxation is a SEPARATE batch step. Set md_ran=false. Focus the budget on a correct schematic + design + fidelity check.

RESOURCE: ~16 agents share this 20-core box. Cap total effort ~6 min. Wrap any emitter/router call in \`timeout 180\`; if it hangs, shrink the scale ONCE and note it (routing limits are real, report them honestly). If a tool fails, try ONE alternative strategy from the hint and record which. Report via the StructuredOutput tool.`;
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
