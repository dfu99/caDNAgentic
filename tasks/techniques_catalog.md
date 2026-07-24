# Cross-Tool Techniques Catalog — vHelix / PERDIX / TALOS / MagicDNA

PI 2026-06-06: "extract algorithms and design techniques and structural inspiration" from these
four CAD tools, then reproduce structures through our pipeline. This is the extraction; the
application column says how each maps onto what we can already build (DNAxiS SoR, chimera splice,
pyDAEDALUS mesh) so it drives concrete structures to queue.

The unifying insight: vHelix, PERDIX, TALOS, and DAEDALUS are all **wireframe** methods — a mesh's
*edges* become DNA helix bundles and its *vertices* become multi-arm junctions, with ONE scaffold
routed through the whole edge graph. pyDAEDALUS (already on disk, `.repos/pyDAEDALUS`) is the
open-source realization of this family, so it is our handle on all of it. MagicDNA is the odd one
out — *multi-component / hierarchical*, which maps to our chimera-splice track.

---

## vHelix (gardell/vHelix; Benson, Högberg et al., Nature 2015)

- **Algorithm:** route the scaffold on an arbitrary polyhedral mesh as an **A-trail** — a closed
  Eulerian-type circuit that, at every vertex, turns "smoothly" (no self-crossing), so a single
  scaffold renders the whole edge graph. A **spanning tree** decides which edges carry a scaffold
  crossover vs. are bridged by staples. Implemented in OCaml (the `bscor` routing toolchain).
- **Design technique:** after routing, **physical relaxation** inside Autodesk Maya resolves strain
  in non-ideal / free-form geometries (helices are pushed to mechanically consistent positions).
- **Structural inspiration:** truly free-form — any closed mesh (ball, bunny, sphere, organic
  shapes), not just Platonic solids. `.rpoly`/`.ply` formats.
- **→ Our pipeline:** the A-trail/spanning-tree routing is what pyDAEDALUS does internally; the
  "physical relaxation" step is exactly our **oxDNA MD relax** (we already relax every structure).
  So our render-the-trajectory pipeline *is* a vHelix-style relaxation, just coarse-grained MD
  instead of Maya. Reproduce: free-form meshes (bunny, ball) via pyDAEDALUS → MD → fidelity.

## PERDIX (lcbb/PERDIX; Jun et al., Sci. Adv. 2019)

- **Algorithm:** **P**rogrammed **E**ulerian **R**outing for **D**NA us**i**ng cross-overs (**X**).
  2D wireframe on arbitrary lattices: **DX edges** (2 antiparallel helices / edge), B-form, scaffold
  routed by an **Euler circuit** with spanning-tree crossover doubling; exact edge-lengths allow
  highly asymmetric/irregular outlines. Fortran core + Python/MATLAB meshing.
- **Design technique:** arbitrary **2D** outlines → DNA — this is the route to **letters, stars,
  logos, polygon meshes** (any planar graph with specified edge lengths).
- **Structural inspiration:** 2D wireframe polygons, stars, letters, asymmetric tiles.
- **→ Our pipeline:** stars/letters = author a planar PLY (extruded thin) → pyDAEDALUS (same DX
  family) → MD. PERDIX's "exact edge length" idea = our genotype edge-length knob.

## TALOS (hmjeon/TALOS; Jun et al., ACS Nano 2019)

- **Algorithm:** **3D** wireframe with **6-helix-bundle (6HB) honeycomb edges** (vs. DAEDALUS's 2HB
  DX edges) for much higher edge **rigidity**; automatic scaffold routing through the 3D edge
  network; 2 vertex designs; PLY input. Library = **240 structures** (40 geometries × 2 vertices ×
  3 edge lengths).
- **Design technique:** trade helices-per-edge for stiffness — a *rigidity knob*. Bigger/heavier
  but holds shape far better (directly relevant to our **shape-fidelity** metric: 6HB edges should
  show much lower RMSD-drift than 2HB).
- **Structural inspiration:** rigid 3D polyhedral wireframes (the whole Platonic/Archimedean/Catalan
  zoo) meant to survive in solution.
- **→ Our pipeline:** pyDAEDALUS gives us the 2HB version now; the *hypothesis to test* is 2HB-DX
  (floppier) vs the 6HB idea — measure fidelity drift, predict which polyhedra need stiffer edges.

## MagicDNA (cmhuang2011/MagicDNA; Huang, Castro, Arya, Nat. Mater. 2021)

- **Algorithm:** **hierarchical, multi-component** design. Top-down (lay out a target shape, fill
  with multi-helix **bundles**) + bottom-up (assemble bundles/single strands into compound objects),
  scaffold shared/routed across components; supports **jointed / compliant mechanisms** (hinges,
  sliders). MATLAB GUI.
- **Design technique:** *composition* — build complex objects from simpler validated parts joined at
  compatible interfaces. Articulated/free-form assemblies beyond a single closed mesh.
- **Structural inspiration:** **bacteriophage** (capsid bundle + tail tube), tubes transitioning
  between cross-sections, multi-arm machines, curved+polygonal hybrids.
- **→ Our pipeline:** this is our **chimera-splice** track (`splice_chimera_v19`): glue components
  at R_eff-compatible seams. Phage = DNAxiS-curved capsid + bundle/prism tail; curved→polygonal tube
  = SoR cylinder spliced to a TALOS/pyDAEDALUS prism. The MagicDNA edge-gradient vertex-angle law
  ([[reference_magicdna]]) is the seam-compatibility rule.

---

## Structures to reproduce/queue (extraction → action)

| # | Structure | Inspired by | Emitter (ours) | Status |
|---|-----------|-------------|----------------|--------|
| 1 | Wireframe polyhedra zoo (tetra→icosa→trunc-icosa→Catalan) | PERDIX/TALOS/DAEDALUS | pyDAEDALUS (53 PLYs on disk; tetra+icosa pre-routed) | tetra+icosa queue now; rest after py2.7 env |
| 2 | Tori (genus-1 / genus-2) | vHelix free-form | pyDAEDALUS (44/45_torus.ply) | queue |
| 3 | Stars / letters | PERDIX 2D | custom planar PLY → pyDAEDALUS | author PLY |
| 4 | Free-form (bunny, stickman) | vHelix / MagicDNA | pyDAEDALUS (53_bunny, 51_stickman) | queue |
| 5 | Bacteriophage (capsid + tail) | MagicDNA / chimera | DNAxiS capsid + bundle tail via splice | design seam |
| 6 | Curved→polygonal tube | MagicDNA / TALOS | SoR cylinder ⊕ prism via splice | design seam |
| 7 | 6HB vs 2HB rigidity test | TALOS | pyDAEDALUS 2HB + measure fidelity | analysis |

Every queued structure → our pipeline (emit → oxDNA MD → ChimeraX trajectory video) → an
**archive entry** (`archive/<name>/`: trajectory.mp4 + input .top/.oxdna + sequences.csv +
metadata; raw >100MB trajectory PRUNED) via `archive_structure.py`. Only the video is sent to the PI.

Date: 2026-06-06.
