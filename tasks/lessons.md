# Lessons -- caDNAgentic

## Design Generation

1. **From-scratch generation fails** -- NEVER generate DNA origami from scratch. Only template-based JSON manipulation produces verified designs. The parametric_origami_pipeline serpentine routing is fundamentally wrong (1 crossover per pair vs dense).

2. **Template-based JSON is the only reliable method** -- Pure JSON manipulation of verified templates (cavity_variant_sweep.py, gen_cavity_sweep.py) reliably produces designs with scaffold_starts=0. The cadnano API's createXover() splits strands.

3. **1 scaffold oligo is the invariant** -- If a tool produces >1 scaffold oligo, something broke. Check immediately with cadnano_verifier.py.

4. **Helix parity is (row+col)%2, NOT num%2** -- This determines scaffold direction, crossover positions, everything. In the 2×12 template, num%2 happens to match (row+col)%2, but when adding helices with higher numbers, they diverge. H24 at (12,21) has num%2=0 but (12+21)%2=1. ALL parity-dependent logic must use row/col fields.

5. **Standard DNA origami uses DENSE scaffold crossovers** -- Multiple crossovers per helix pair (every 21bp at valid positions). Serpentine routing (1 crossover per pair) is wrong.

6. **Shapes = strand trimming on flat rectangle** -- DNA origami shapes (cross, taper, etc.) are created by moving edge crossovers inward/outward on a flat 2-layer rectangle. The helix arrangement stays flat. Shape emerges from strand length profile. `strand.resize()` automatically moves edge half-crossovers to new endpoints.

## Honeycomb Grid Internals

7. **Neighbor directions p0, p1, p2 have different crossover offsets** -- In a 4-helix linear chain, H0-H1 (p0) has edges at low_idx 1/116, while H2-H3 (p2) has edges at 4/120. Different directions use different crossover tables from honeycombpart.py.

8. **Half-crossover handedness: Low=left, High=right** -- A full double crossover has a LEFT half (at Low index from `honeycombScafLow`) and RIGHT half (at High index from `honeycombScafHigh`). At the LEFT side of the structure (scaffold turn), use a RIGHT half crossover. At the RIGHT side, use a LEFT half. Use `createHalfCrossover` directly -- the double-then-remove approach does NOT produce correct results.

9. **Scaffold crossover edge detection and routing turns** -- Each helix pair needs at most ONE half-crossover (the routing turn), determined by parity: even parity exits at HIGH (rightmost), odd exits at LOW (leftmost). The routing turn must be force-included in recommended positions because the 21bp spacing filter can exclude it.

10. **Honeycomb grid default size is 30 rows × 32 columns** -- Helix positions must stay within (0-29, 0-31). A 24-helix row starting at column 20 reaches column 43 (crash). Start at column 4 instead.

11. **Rectangular origami scaffold uses ~91% of helix length** -- Crossover positions at helix edges are at offset 1-4 (not 0), so the scaffold doesn't reach the very ends. For m13mp18 (7249 nt) on 24×294bp helices, routed scaffold is ~6762 bp -- remaining nt consumed by single-base insertions (twist correction).

12. **Honeycomb cavity routing requires ≥4 rows** -- On honeycomb, cross-row connections (p1 direction) exist only at alternating columns. A 2-row grid cannot route around a cavity. Minimum 4 rows. Parity constraints: N_ROWS even, N_COLS odd, start_row%2 ≠ start_col%2.

13. **2 grid rows = 1 honeycomb row = "2-layer" = "2xN"** -- PI confirmed definitively. The staggered even/odd parity positions within one grid row are sub-structure, not separate layers.

## Cavity Design

14. **Cavity helix gaps must stay EMPTY** -- Never place scaffold bases in the cavity gap region. Cavity is defined by absence of scaffold/staple.

15. **Cavity width changes: move boundary crossovers in JSON** -- Don't use cadnano API. Move boundary crossovers, clear/fill gap.

16. **Cavity height expansion requires dangling-ref cleanup** -- When converting non-cavity pairs to cavity by replacing midseam crossovers, must clean up dangling inter-pair crossover references at positions that now fall inside the gap. Use ORIG cavity set in steps 2-3 (extend/midseam), then step 4 converts new pairs.

17. **31nm height expansion produces fragmented scaffolds** -- Only 26nm-height (10 column) cavity designs from the 2x22 template are verified. The 31nm (12 column) expansion breaks scaffold connectivity.

18. **Centering the cavity requires moving BOTH boundary crossovers** -- The original 4-step process only moved the right boundary. Both left and right must move symmetrically from center.

19. **Find right boundary BEFORE moving left boundary** -- After placing the left boundary crossover, searching for the right boundary may find the new left one instead. Search for all intra-pair crossovers before moving anything.

## Template Extension

20. **Extension pattern: clone same-parity, wire inter-pair, move last pair** -- To add columns: (1) create new helices at adjacent columns, (2) clone scaffold data from same-parity helix in same row, (3) add inter-pair crossovers using existing positions as template, (4) add midseam to old last pair, (5) new outermost R13 pair becomes last pair with edges only.

21. **Clone must use EXPLICIT partner, not auto-detect** -- Auto-detect picks helix with MOST crossovers as "partner." For the last pair (H22-H23), H22 has 4 crossovers to H21 but only 2 to H23 — auto-detect picks wrong one.

22. **Clone must remove ALL non-self, non-partner helix refs** -- Stale inter-pair crossover refs in cloned data create one-directional crossovers that fragment the scaffold.

23. **Inter-pair crossovers go on the INNER helix of the new pair** -- The outermost helix keeps its original structure. Adding inter-pair crossovers to it creates unreachable segments. The inner helix (adjacent to existing structure) gets the connections.

24. **Inter-pair crossover direction: Low=IN, High=OUT** -- At a double crossover between H_a and H_b: H_a[low] has 5' FROM H_b (entry), H_a[high] has 3' TO H_b (exit). Inverting creates mini-loops instead of zigzag.

25. **Renumber after all wiring is complete** -- Use `part.renumber(coordList)` or manual JSON renumbering. Renumber by desired routing order (R12 highest→lowest col, R13 lowest→highest). Update every `num` key AND every helix reference in all `scaf`/`stap` tuples.

26. **Scaffold routing order for extended grids** -- For 2×14: new_R12_pair → existing pairs → new_R13_pair. The chain is: H24↔H25 → H25↔H0 → ... → H22↔H23 → H23↔H26 → H26↔H27.

## JSON-Level Scaffold Manipulation

27. **Never use crossover references to determine scaffold direction after shifting** -- When extending data rightward, crossover refs change (pos 169's 3' ref moves from 170 to 296). Always use helix parity for direction: even → right, odd → left.

28. **Creating a crossover at an EMPTY position silently fails** -- `move_cavity_boundary` must create scaffold entries at new positions before placing crossovers.

29. **The last pair must NOT have a midseam crossover** -- This pair connects scaffold halves via edge-only crossovers. Adding a midseam splits the scaffold into 2 oligos.

30. **step4 right-side gap expansion can destroy the left boundary** -- When old right boundary is LEFT of new left boundary, gap clearing destroys the left crossover. Let post-step gap-clearing handle it.

## oxDNA & tacoxDNA

31. **tacoxDNA file naming and flags** -- Outputs `<input>.oxdna` and `<input>.top` (appends to full filename including .json). Use `he` flag for honeycomb lattice. 1 oxDNA length unit = 0.8518 nm.

32. **oxDNA relaxation: staged max_backbone_force_far is critical** -- Old pipeline used 10.0 (structure blows apart). Proven PACE recipe: 0.1 (gentle relax) → 1.0 (production relax). The gentle stage lets structure settle first.

33. **oxDNA thermostat and params** -- John thermostat (Langevin, `diff_coeff=2.5`, `newtonian_steps=103`) is proven stable for DNA origami. Bussi thermostat with tau=1000 was NOT tested on production structures. Use `dt=0.003`, `verlet_skin=0.5` for MD, `salt=1.0` for minimization.

34. **oxDNA input files need non-obvious mandatory keys** -- `time_scale = linear`, `refresh_vel = true`, `trajectory_file` are required. Without them, oxDNA fails with cryptic errors.

35. **oxDNA build: CMake < 4.x fix required** -- `CMP0037` policy must be set to NEW (not OLD) in CMakeLists.txt. CUDA build may fail with modern cmake/nvcc; CPU-only build works. Use `-DCMAKE_POLICY_VERSION_MINIMUM=3.5`.

36. **tacoxDNA initial placement ignores crossovers** -- Nucleotide positions depend ONLY on helix lattice positions (row, col), NOT crossover connectivity. A design with all crossovers and one with zero produce identical 3D coordinates. Crossover-sensitive feedback requires oxDNA MD relaxation.

## PCA Shape Analysis

37. **PCA axes: PC1=length, PC2=cross-sectional dimension, PC3=thickness** -- For oxDNA coordinate analysis. Flatness ratio = thickness/length. A 6-helix × 126bp flat sheet gives ~0.058 flatness and ~0.63nm planarity RMS.

38. **Cross-section circularity distinguishes shape classes** -- Flat sheet ~0.48, tube ~0.55, 2×3 grid ~0.84 (near-square). Higher circularity = more compact cross-section.

39. **L-shaped designs have thicker cross-sections** -- 3 horizontal + 2 vertical helices: 4.6nm vs 2.4nm flat sheet, planarity RMS 1.28nm. PCA captures this as increased flatness ratio (0.11 vs 0.058).

## Autobreak

40. **autobreak `__init__.py` has broken imports** -- `import cadnano, util` (old module names). Use `importlib.util.spec_from_file_location` to load `staplegraph.py` first, then `autobreak.py`. Pre-load `staplegraph` into `sys.modules['cadnano2.plugins.autobreak.staplegraph']` so the relative `from . import staplegraph` succeeds.

41. **Proven autobreak defaults** -- Target staple length 32bp, min leg length 3bp. Sweep parameter space: leg lengths {3, 5}, target lengths {28, 32, 42}bp.

## Verification

42. **Verify before and after every operation** -- Run cadnano_verifier.py before and after each tool invocation. It catches 8 failure modes invisible in the GUI.

43. **Edge crossover destruction** -- When modifying helix endpoints, edge crossovers silently break. Always check crossover integrity after resizing.

44. **Odd segment counts cause cadnano decode hangs** -- legacydecoder.py bug: `isSegmentStartOrEnd` assertion has a typo (`AssertionError`), so it's never caught and the loop hangs. Verify array lengths.

45. **Circular scaffold with no staples causes decode hang** -- Always add at least one staple or handle this edge case.

46. **NumPy 2.0 removed ndarray.ptp()** -- Use `np.ptp(arr, axis=0)` or `np.max(arr, axis=0) - np.min(arr, axis=0)` instead.

## Misc Cadnano Internals

47. **Oligo.color() not Oligo.getColor()** -- cadnano2 uses property-style methods.

48. **DocumentController for honeycomb: actionAddHoneycombPartSlot()** -- Not `actionNewHoneycombPartSlot()`.

49. **Headless Qt: QT_QPA_PLATFORM=offscreen + initAppWithGui()** -- Import AgentMethods AFTER initAppWithGui() — importing triggers Qt font init which crashes without QApplication. Scene rendering: `scene.render(painter, source=items_rect)` on QImage.

50. **newDocument() between designs in same process** -- Without it, helices persist from previous designs and `_make_methods(app)` gets stale documentControllers.

51. **Insertions are position-based, not strand-based** -- Adding insertion to scaffold at index X also appears on staple at X. Add to one strand type per position only.

52. **Scaffold tracing must start from the 5' end** -- When counting scaffold oligos by tracing connectivity, always start from a 5' end (entry with [0]==-1, [1]==-1, has 3' neighbor). Starting from an arbitrary base and tracing only in the 3' direction leaves upstream bases unvisited, producing phantom "1bp fragments." For closed loops (no starts), any base works as entry point since the trace wraps around.

## Autonomous Iteration / Cron Loops

53. **Score-based optimization can saturate before the design is real** -- The chimera cron hit score=1.000 by iteration 9 with a pure-geometry scoring function, then plateaued for 14 more iterations exploring richer top-cap variants (V2-V8) that all scored lower (~0.94). Composite metrics built from sub-1.0 components saturate fast. When this happens it usually means the metric isn't measuring what actually matters (here: scaffold routing was never evaluated). Switch metrics or switch the substrate (e.g., from geometry to actual scaffold path), don't keep adding sub-metrics.

54. **Remote cron triggers commit to GitHub, not Slack** -- Without a Slack MCP connector, remote scheduled agents can only push commits. The user reviews progress via the branch on GitHub. To add direct Slack delivery: connect a Slack MCP at https://claude.ai/settings/connectors and update the trigger.

55. **DAEDALUS edge length minimum is ~14.28 nm** -- 42bp × 0.34 nm/bp. Edges shorter than ~6 helical turns can't fold reliably (staple annealing geometry breaks). This is now a hard viability filter in eval_chimera.py.

56. **Chinese Postman closes scaffold circuits on non-Eulerian graphs** -- Each odd-degree vertex must be paired with another via duplicated edge traversals (n_odd//2 extra). A full dodecahedron has all 20 vertices at degree 3, requiring 10 extra traversals (~210 bp at 21nm edges). Open dome (15V, 20E) needs 5 extra. All-Eulerian variants (V7 decagonal antiprism, V8 pentagonal antiprism) avoid this cost entirely.

## 3D-Native vs Cadnano Substrate

57. **Cadnano JSON cannot represent 3D shapes** -- Cadnano JSON uses (row, col) honeycomb lattice coordinates and tacoxDNA computes 3D positions FROM those lattice coords assuming honeycomb geometry. Any chimeric/curved/wireframe structure that doesn't lie on a honeycomb lattice will produce nonsense (or crash) when passed through `cadnano_oxDNA.py -he`. The fix is NOT debugging tacoxDNA; the fix is bypassing cadnano entirely and emitting oxDNA directly with proper duplex geometry. DAEDALUS, vHelix, and DNAxiS all do this for the same reason.

58. **Parity-based scaf direction conflicts with circuit traversal** -- When walking an Eulerian circuit on a chimera multigraph, the direction in which the scaffold enters/exits each helix is determined by which graph endpoint comes first. But cadnano scaf entries use parity-based direction (even helices go +1, odd go -1). The two are independent and conflict; using parity gives 100s of broken scaffold pieces. Either track per-traversal direction or abandon cadnano entirely.

59. **dnaxis routing API requires Flask config bypass** -- `dnaxis/app/__init__.py` reads mail credentials from config.ini at import time. To use the routing modules (`app.routing.makeshape`, etc.) standalone in a library context, either stub a `[GENERAL]` config section or use importlib to load the routing files directly (relative imports complicate the importlib path though).

60. **pyDAEDALUS uses deprecated np.float** -- `Automated_Design/gen_schlegel.py`, `constants.py`, etc. use `np.float` which was removed in numpy 1.20+. Either patch the source or pin numpy<1.20. Same goes for `np.int`, `np.bool` if present.

61. **dnaxis + pyDAEDALUS scaffolds are "almost-circular"** -- Both emit a single linear scaffold strand with one open self-gap (one nt with prev=-1, one with next=-1, at adjacent positions). Splicer must `close_scaffold_gap()` (link e5↔e3) before any swap-cut splice; otherwise single-cut on two open chains leaves you with two open chains (verifier sees components=2).

62. **Splicer namespace-collision bug** -- When merging hemi (indices 0..hN-1) and J34 (indices 0..jN-1) topologies, conditions like `if prev not in (-1, A)` falsely match J34's pre-merge prev that happens to numerically equal hemi splice idx A. Fix: merge first (hemi indices unchanged, J34 offset by hN), then patch splice in MERGED numbering. Hit in v1 R-sweep — caused 2-3 scaffold components instead of 1.

63. **Per-nt z-slicing fragments staples mid-strand** -- Slicing the J34 dome by per-nucleotide z (e.g. keep z >= 0) breaks staples and the scaffold at every equator crossing → scaffold becomes 14+ fragments. Don't do this for "trim to upper rotunda" use case. Strand-centroid filter (drop strand if mean(z) < 0) preserves whole strands but orphans staples whose scaffold partner was dropped.

64. **Pair-aware slicing solves orphan-staple problem** -- For "trim to upper rotunda with full dsDNA": infer base-pair partners via 3D NN search of opposite-strand-class nucleotides within ~1.5 nm, then keep both members of a pair iff midpoint z >= 0. Reduces ssDNA orphans from many → 1. See `splice_chimera_v4.py`. PI confirmed this is the right approach.

65. **oxDNA pre-relaxation COM distances are inflated** -- Canonical paired-base COM distance is ~0.4 nm. In freshly converted pyDAEDALUS/dnaxis output (pre-relaxation), pair-partner COMs sit at 0.5–1.0 nm (median 0.75 nm). Need 1.0–1.5 nm window for NN base-pair inference, not 0.4. Also why verify_chimera.py collision-check at 0.5 nm flags hundreds of false positives — they're paired bases, not collisions.

66. **Splicer trade-off: single-equator vs upper-trim splice bond length** -- v1 (full-sphere J34, single equator splice) achieves max bond 5–10 nm. v2/v3/v4 (upper-trim) hit max bond 34–38 nm because they bridge across the J34 waist from arc-start to arc-end. Trade-off: clean visual (upper-only) costs long splice bond; full-sphere visual (lower J34 inside hemi) gives short splice bond. Proper unified routing (Hierholzer Eulerian over hemi-edges + rotunda-edges + bridge-edges) is meant to fix both. See bond_length_histograms.py output.

67. **K-splice on full-sphere J34 fails: south pole ≠ waist** -- v5 K-splice tried operating on raw hemi+J34 (closed loops), but the splice-plane band catches J34's SOUTH POLE (small xy, low scaffold density) instead of its WAIST (large xy near hemi rim). Result: 0 contact pairs found at ≤1.5 nm. Either pre-trim J34 to upper rotunda first (and re-glue arc fragments to a closed loop), or operate on a J34 that's been reoriented so its waist sits at the splice plane.

68. **v6 K-splice prerequisite: ≥2 closed scaffold loops** -- splice_chimera_v6_K.py errors with "need >= 2 closed loops to merge" if the v4 input has only 1 closed scaffold loop. Hit when applying v6 K-splice to chimera_v4_octa: octa pyDAEDALUS scaffold loop merged with hemi loop during the v4 splice, leaving 4 J34 fragments as orphan strands rather than scaffold components. Means K-splice is only useful when v4 leaves multi-loop scaffold (e.g. hemi+J34 case where hemi-half stays closed-circular and J34-arc fragments form a second closed-loop after gluing). Lesson: check `scaffold_components` BEFORE invoking v6 K-splice.

69. **v4 pair-aware splicer can outperform v1 on max bond, even with single-loop result** -- For chimera_octa_dome (v1 splice), max backbone bond = 12.84 nm. For chimera_v4_octa (v4 pair-aware), max = 6.95 nm — a 46% reduction — even though both produce 1 closed scaffold loop. The pair-aware slice picks splice-pair midpoints with better local dsDNA geometry, leading to less stretched bonds at the splice. So v4 is preferred over v1 for max-bond purposes regardless of whether the loop count matches.

70. **PCA shape doesn't distinguish splicer variants on same hemi+dome** -- v4, v5, v6 K-variants on R20+J34 input ALL produce identical PCA stats (PC1=38.2, PC2=38.3, PC3=34.5 nm, flat=0.903). Reason: splice variants reroute strands on the same set of 3D positions; the point cloud is geometrically identical regardless of how strands are wired through it. To distinguish splicer quality, use bond-length distribution (lessons #69) or scaffold-loop count, NOT PCA. PCA is for shape-of-the-3D-cloud, not routing-through-the-cloud.

71. **Splicer accountability: anomalous bonds are mostly NOT the splicer's fault** -- For chimera_R25_octa_v4, of 52 anomalous (>1 nm) backbone bonds, only 2 cross the hemi-octa boundary (the splice region). 14 are hemi-internal (pyDAEDALUS dnaxis output already has them) and 36 are octa-internal (pyDAEDALUS DAEDALUS output already has them). So the v4 splicer is responsible for only ~4% of anomalous bonds; the other 96% are pre-existing in the upstream source structures. Implication: future splicer iterations should target the ~2 boundary bonds (now ~11 nm) and not blame v4 for the long tail. To reduce the OTHER 50 anomalous bonds, fix pyDAEDALUS/dnaxis upstream OR run oxDNA relaxation. Lesson: when computing splicer quality, separate boundary-crossing bonds from internal anomalous bonds -- the latter are NOT splicer-attributable.

72. **R + octa + v4 splicer scaling: roughly +2-4 nm max bond per +5 R** -- For the R-sweep × octa × v4 family: R=15 -> 4.94 nm, R=20 -> 6.95 nm, R=25 -> 11.14 nm. Each +5 R adds 2-4 nm to max bond. The chimera_R15_octa_v4 variant achieves a max bond of 4.94 nm, only 0.17 nm worse than chimera_R15 (4.77 nm, NO splice baseline). This proves: when hemi and dome footprints are SMALL AND well-matched, v4 pair-aware splicer can essentially eliminate the splice penalty. The splicer-quality-is-geometry-coupled finding (lesson #71) is now quantifiable: smaller R = smaller equator circumference = better splice. Implication for design: prefer R=15-18 hemi for hemi-bearing chimeras when minimum bond stretch matters.

73. **Splicer quality depends on POLY-FRAGMENT-SYMMETRY at the equator slice, not face count** -- chimera_R15_octa_v4 (octa upper fragments [132,132,132,132], 4 EQUAL) achieves 4.94 nm max bond. chimera_R15_cube_v4 (cube upper fragments [265,89,89,89], 1 LONG + 3 short) achieves 14.17 nm max bond -- 2.9x worse despite identical hemi (R=15) and splicer (v4). Reason: pyDAEDALUS upper-half slicing of a cube produces an asymmetric set of arc fragments because the cube's z-axis cuts through 4 vertices and 4 edge-midpoints in a non-uniform way, leaving one arc much longer. The longer arc forces the splicer to reach further across the equator. Octa's symmetric truncation produces equal fragments. Implication for design: when picking a polyhedral cap for a small hemi, prefer shapes whose z-axis cut yields equal arc fragments. Octahedra and tetrahedra (high-symmetry) win; cubes and prisms (asymmetric under z-cut) lose. Lesson: it's not "what shape is the dome" but "how does pyDAEDALUS slice it" that determines splicer quality.

74. **Fragment-uniformity, not just symmetry, controls splicer quality** -- chimera_R15_dodeca_v4 has dodeca-upper fragments [305,305,305,135,135,135] (perfect 3+3 PAIR symmetry) but max bond 16.79 nm -- still much worse than R15+octa's 4.94 nm. So even pair-symmetric fragments fail when the lengths are bimodal. R=15 + poly + v4 ranking by max bond: octa 4.94 nm (4×132 EQUAL), cube 14.17 nm (1 long + 3 short), dodeca 16.79 nm (3+3 bimodal). REFINEMENT to lesson #73: pick poly cap by FRAGMENT-LENGTH-UNIFORMITY (all fragments equal), not just by face count or symmetry. Octahedron is special because its pyDAEDALUS upper-half slice produces 4 equal-length triangular arcs at the equator. Tetrahedron similarly produces 3 equal arcs. Higher-face polyhedra (cube/dodeca/icosa) fragment unevenly under the z-cut. Implication: when looking for a "small + clean" chimera, octa or tetra is the only choice that delivers; all other polyhedra incur 10+ nm splice penalty even with v4.

75. **Splicer-quality is controlled by UPPER cap's fragment-uniformity, NOT base's** -- chimera_cube_icosa (cube as BASE z-flipped, icosa as UPPER) achieves max bond 5.45 nm -- TIED with chimera_tetra_icosa for library-cleanest -- despite cube being "asymmetric" per lesson #74. But chimera_R15_cube_v4 (cube as UPPER cap) gives 14.17 nm. Difference: as the BASE, cube is just z-flipped without slicing -- no fragment penalty. As the UPPER cap, cube must be sliced at z=0 and the asymmetric arc lengths force a long splice bridge. Refines lesson #74: only the UPPER cap's pyDAEDALUS slice geometry matters. Implication for design: ANY high-symmetry base + icosa-or-tetra upper produces a clean chimera. The base shape can be chosen for aesthetics or for extensibility to multi-cap; the upper cap MUST be a uniformly-sliceable polyhedron (octa, tetra, icosa).

76. **z-min splicer parameter has ±1 nm robust tolerance window** -- v4 splicer's --z-min argument controls the slice plane height for the upper-cap. Sweep on chimera_R15_octa_v4 (z-min in {-2,-1,0,1,2}) shows: z-min in [-1, +1] all produce identical max bond 4.94 nm. z-min=-2 gives 11.50 nm, z-min=+2 gives 14.30 nm (2.3-2.9x degradation). Reason: octahedron's natural equator band is ~2 nm wide (the band where its 4 triangular faces meet). Slicing anywhere in that band produces the same 4 EQUAL fragments [132,132,132,132]. Outside the band, the slice crosses face boundaries, producing different fragment sets with worse symmetry. Implication for users: z-min default 0.0 is robust -- no need to tune unless using a low-symmetry polyhedron. Implication for splicer V5: auto-detect the equator band and snap z-min into it instead of trusting user input.

77. **v4 splicer wins ONLY for octa upper; loses for J34** -- The R x dome heatmap reveals v4 is NOT universally better than v1. For octa upper, v4 wins decisively (R=20: v4=6.95 nm vs v1=12.84 nm; R=25: v4=11.14 vs v1=N/A). For J34 upper, v4 LOSES BADLY (v4@R15=29.99 nm vs v1@R15=4.77 nm; v4@R20=34.34 vs v1@R20=7.67 nm). Reason: v4 pair-aware splicing keeps both base-paired nucleotides together, but J34 has many crossover loops with high local pair density -- v4 keeps too many nt and forces a long bridge across the J34's central rotunda. Octa has no such loops; pair-aware works fine. Refines lesson #74: v4 is the right splicer for ANY uniformly-sliceable Platonic dome (octa, tetra, cube as base, icosa as upper). v1 centroid splicer remains correct for J34 (Johnson solid with internal loops) and possibly for other complex polyhedra. Implication: splicer choice depends on the topology of the upper cap. Splicer V5 should auto-detect upper-cap loop count and pick v4 vs v1 accordingly.

78. **Base DOES affect splice quality even without slicing -- through equator-plane geometry** -- chimera_cube_octa (cube base + octa upper) max bond 6.08 nm, WORSE than chimera_dodeca_octa (5.05 nm) despite cube being a smaller, lower-face polyhedron. Refines lesson #75: base affects splice quality not through its OWN slicing (cube isn't sliced as base) but through the GEOMETRY IT PRESENTS AT THE SPLICE PLANE. Cube's z-flipped bottom puts the splice plane near a corner of one square face -- the splice candidates land asymmetrically. Octa/tetra/dodeca bases present TRIANGULAR or PENTAGONAL faces near the splice plane, which provide more uniform candidate spread for the splicer to pick from. Implication: prefer triangular- or higher-face polyhedra (tetra, octa, icosa) as base; avoid square-faced (cube) and rectangular-faced solids. Updated bases-with-octa-upper ranking: tetra (4.94) > octa (5.15) > dodeca (6.05) > cube (6.08).

79. **Splicer-autopicker heuristic: avg staple length cleanly separates J34 from Platonics** -- splice_chimera_v5_auto.py classifies upper-cap topology by AVG STAPLE LENGTH. J34 = 38.0 nt (rotunda needs many short staples for internal loops). Platonics = 49.0-58.8 nt (octa: 49.0, icosa: 54.4, cube/tetra/dodeca: 58.8). Threshold 45 nt cleanly separates J34 from all Platonics. 6/6 correct on tested cases. The autopicker then invokes splice_chimera_v4.py (Platonic) or splice_chimera.py (Johnson/rotunda). Removes need for users to know which splicer matches which dome. Implementation: count strand sizes via top file, exclude largest (scaffold), avg the rest.

80. **BASE+UPPER ROTATIONAL SYMMETRY MATTERS for splicer quality** -- chimera_tetra_octa: tetra base (3-fold equator) + octa upper (4 fragments) -> max 4.94 nm. chimera_octa_tetra: octa base (4-fold equator) + tetra upper (3 fragments) -> max 11.35 nm. SAME COMPONENTS SWAPPED, 2.3x splice penalty when symmetry mismatches. Reason: pyDAEDALUS upper-half slicing produces N fragments where N = number of edges crossing the equator. tetra has 3 (3-fold), octa has 4 (4-fold). When base equator-symmetry equals fragment count, splicer maps each fragment to a base vertex cleanly. When N != base-fold, one fragment must double-bridge, producing a long stretched bond. New design rule: pick base+upper with COMPATIBLE rotational symmetry. Same-fold pairs (octa+octa, dodeca+dodeca) automatically work. Cross-fold pairs need careful matching: (tetra-base, octa-upper) works because 3 of 4 octa fragments map to tetra; (octa-base, tetra-upper) FAILS because 3 tetra fragments cannot wrap 4-fold equator.

81. **V6 splicer: combine V5 autopicker + symmetry-mismatch detection** -- splice_chimera_v6_smart.py extends V5 with KNOWN_POLYS lookup table mapping (n_nt, n_strands) -> (name, fold_count). 6/6 detection on octa, J34, icosa, cube, tetra, dodeca. When base.fold != upper.fold, V6 warns and blocks (per lesson #80 -- 2x splice penalty). Override with --ignore-symmetry-warning. Detection signature: (n_nt, n_strands) is unique per pyDAEDALUS polyhedron output. KNOWN_POLYS = {(1116,11):tetra/3, (2232,25):octa/4, (2232,21):cube/4, (5580,51):dodeca/5, (5580,55):icosa/5, (8520,121):J34/5}. Future extension: add SmFP, truncated polyhedra, etc. by appending to KNOWN_POLYS dict.

82. **Symmetry-mismatch penalty depends on RATIO of folds, not just mismatch** -- Refines lesson #80. Mismatch penalty reduces with larger base-fold-count: octa(4)+tetra(3) = 11.35 nm penalty (4:3 too tight), but dodeca(5)+tetra(3) = 7.71 nm (5:3 has slack). Reason: 5-fold base gives splicer 5 candidate vertices to map 3 fragments; can SKIP 2 vertices and pick the best-positioned 3. 4-fold base only has 1 vertex to skip — less flexibility, longer bridges. Implication: when mismatched, prefer LARGER-fold base (dodeca/icosa over octa/cube). Rule of thumb: max bond ~ (base_fold - upper_fragments) / base_fold * scale. Smaller relative excess = gentler penalty. So tetra+icosa (3 + 5 fragments) should also work better than octa+tetra (4 + 3 fragments).

83. **Mismatch penalty depends on BASE VERTEX COUNT, not just fold** -- Refines lesson #82. dodeca(5-fold, 20 vertices) + tetra(3-frag) = 7.71 nm. icosa(5-fold, 12 vertices) + tetra(3-frag) = 11.14 nm. Both 5+3 mismatches but icosa is 45% worse. Reason: dodeca has 20 vertices to map 3 tetra fragments to (skip 17, pick best 3). Icosa has only 12 vertices (skip 9, pick 3). More vertices = more candidate set = better-positioned splice landing points = shorter bridges. Implication for cross-fold mismatches: prefer DODECA over ICOSA as base when paired with low-fragment-count uppers, despite both being "5-fold." Splicer V7 should rank candidate bases by VERTEX COUNT, not just fold count.

84. **Splicer V7 ranks alternative bases by vertex-slack** -- splice_chimera_v7_vertex.py extends V6 with VERTEX_COUNT in KNOWN_POLYS lookup. When symmetry mismatch detected, V7 prints a ranked list of all alternative bases by (vertex_count - upper_fragments). Test on octa+tetra mismatch (4+3): V7 recommends dodeca (slack 17, best), icosa (slack 9), cube (slack 5), octa (slack 3, current), tetra (slack 1, FOLD-MATCHED winner). The "FOLD-MATCHED" annotation prefers base.fold == upper.fold over high slack -- since matched configs eliminate mismatch entirely. Implication: V7 lets users see splice quality estimate BEFORE committing to a build. Future V8 could plot expected max bond from a regression model on the lessons #82+83 data.

85. **Mismatch curve is NON-MONOTONIC: peaks at slack 5, recovers at high slack** -- 5 datapoints for upper=tetra(3-frag) across various bases: tetra(slack 1)=5.10nm, octa(3)=11.35nm, cube(5)=12.62nm, icosa(9)=11.14nm, dodeca(17)=7.71nm. Curve is NOT monotonic. Lessons #82+#83 (more slack = better) is wrong. PEAK PENALTY at slack 5 (cube). Three regimes: (A) slack=1 MATCHED -- best, splicer maps fragment-to-vertex 1-to-1. (B) slack 3-9 WORST -- splicer has too many candidates to find a clean mapping but not enough to find canonical-distance landings. (C) slack >= 17 RECOVERS -- so many candidates that splicer always finds well-positioned ones. Hypothesis: face-angular-extent matters. Dodeca's pentagonal faces span ~72° each, allowing 3 tetra fragments to land within ONE pentagonal arc (no face-boundary crossings). Icosa/cube smaller faces force fragments to cross face boundaries. Implication: when picking a base for low-fragment-count uppers, prefer EITHER fold-matched (slack=1, regime A) OR much-bigger-fold (slack >= 17, regime C). Avoid the middle-slack regime B.

86. **Lesson #85 regime C is FRAGMENT-COUNT-DEPENDENT** -- chimera_dodeca_cube (dodeca 5-fold/20-vert + cube 4-frag, slack 16) gives 15.30 nm max bond -- failing the regime C "high slack recovers" prediction. Same dodeca base + tetra (3-frag, slack 17) recovers cleanly to 7.71 nm. So regime C only works when upper-fragment-count fits within ONE base face. Dodeca's pentagonal faces have 5 vertices and span ~72° each; 3 tetra fragments fit (in-face landing, no boundary crossings), but 4 cube fragments require crossing into adjacent pentagons. Refined regime-C condition: works when upper-fragments <= base-face-vertex-count (subject to spacing constraints). Pentagon (5 verts) supports 3 fragments comfortably. Implication for design: when picking base for K-fragment upper, prefer base whose face has K+1 vertices and spans wide enough angular extent for in-face landing. Splicer V8 could compute this geometrically and recommend the optimal base.

87. **Slack=1 with MISMATCH is catastrophic; regime A requires fold-MATCHED** -- chimera_octa_dodeca (octa 4-fold + dodeca 5-frag, slack 6-5=1, MISMATCHED): 20.89 nm max bond -- WORST hemi+poly variant in library. Compare slack=1 MATCHED (chimera_tetra_tetra: 5.10 nm, 4x lower). So lesson #85's "regime A" applies only when fold-MATCHED. When mismatched and low-slack, splicer uses almost every base vertex (5 of 6) with NO flexibility to skip poorly-positioned ones -- catastrophic. Refined rule: regime A requires both slack=1 AND fold-matched. For mismatched configs, REQUIRE slack >= 3 minimum, prefer slack >= 17 (regime C) for low-fragment-count uppers. Splicer V8 should add fold-match check to regime classification: regime_A iff (slack <= 2 AND base.fold == upper.fold).

88. **Matched-fold is necessary but NOT sufficient: cube+cube fails despite 4+4 match** -- chimera_cube_cube (matched homo, 4+4) gives 12.15 nm max bond. Compare other matched homos: tetra_tetra (3+3) 5.10 nm, octa_octa (4+4) 5.15 nm, dodeca_dodeca (5+5) 6.90 nm. So lesson #87's regime A "matched + low slack -> clean" still needs the upper-cap fragments to be UNIFORM (lesson #74). Cube's pyDAEDALUS upper-half slice produces [265, 89, 89, 89] -- bimodal, 1 long + 3 short. Even with matched 4+4, the 265-nt long arc forces a long bridge during splicing. Refined regime A condition: matched-fold AND uniform-upper-fragments (max(frags)/min(frags) ~ 1). For cube upper, ratio is 265/89 = 3 -- too asymmetric. Implication: avoid CUBE as upper cap regardless of base. Cube is OK as base (lesson #75: only z-flipped, no slicing) but BAD as upper. Updated rules table for upper cap: tetra (3 EQ frags) ✓, octa (4 EQ frags) ✓ BEST, icosa (5 EQ frags) ✓, cube (1L+3sh) ✗, dodeca (3+3 bimodal) ✗ for matched, ✓ via regime C for low-frag uppers.

89. **Only TETRA + OCTA have uniform pyDAEDALUS upper-half-slice fragments** -- chimera_icosa_icosa (matched 5+5 homo) gives 20.30 nm max bond — TERRIBLE. Despite matched-fold, icosa upper fails. So lesson #88's refined regime A condition (matched-fold AND uniform-upper-fragments) reveals: only tetra and octa produce uniform upper-slice fragments under pyDAEDALUS. Empirically: tetra_tetra (3 EQ) 5.10 nm ✓, octa_octa (4 EQ) 5.15 nm ✓, cube_cube (1L+3sh) 12.15 nm ✗ (lesson #88), icosa_icosa (asym) 20.30 nm ✗ NEW, dodeca_dodeca (3+3 bimodal) 6.90 nm — surprisingly OK with v1 (likely because v1's centroid-distance heuristic happens to align with dodeca's 3+3 grouping). Final upper-cap suitability: tetra/octa = best; cube/icosa = AVOID; dodeca = OK only with v1 splicer at matched-fold base. Implication for design: when picking upper cap, restrict to tetra or octa unless using dodeca-with-v1 explicitly. icosa as base is fine (lesson #75 #78); icosa as upper is BAD.

90. **V5 autopicker is wrong for cube/dodeca/icosa upper -- only octa+tetra should use v4** -- chimera_dodeca_dodeca_v4 (forced v4): 15.58 nm vs chimera_dodeca_dodeca (v1): 6.90 nm. v4 is 2.3x WORSE for dodeca upper. So V5 autopicker (avg-staple-length classifier, lesson #79) is WRONG: it picks v4 for any "Platonic" upper (avg staple >= 45 nt), but only octa upper actually benefits from v4. Refined splicer-choice rule: ONLY OCTA + TETRA upper -> v4 (uniform-fragment uppers). cube/dodeca/icosa upper -> v1 (asymmetric, v1's centroid heuristic handles them). J34 upper -> v1 (rotunda, lesson #77). Mechanism: v4 keeps both members of every base pair then cuts at z>=0; for octa's 4 EQ fragments this preserves geometry, but for asymmetric uppers v4 keeps too many nt and forces long bridges. V8 splicer should add upper-cap-shape lookup: v4 only if upper.name in ('octa', 'tetra').

91. **V8 splicer: refined rules from lessons #79-#90 -- 6/6 picker correct** -- splice_chimera_v8_refined.py uses an EXPLICIT upper-cap-name lookup instead of V5's avg-staple-length heuristic. Rule: V4_FRIENDLY_UPPER = {'octa', 'tetra'} (uniform fragments per lessons #88-#90); V1_FRIENDLY_UPPER = {'cube', 'dodeca', 'icosa', 'J34'} (asymmetric or rotunda). Falls back to V5's avg-staple-length for unknown polyhedra. Test: 6/6 correct (octa+tetra -> v4; cube+dodeca+icosa+J34 -> v1). Composes with V6's symmetry-mismatch warning + V7's vertex-rank for full splicer interface. The KNOWN_POLYS lookup table is now the authoritative source of truth for chimera splicing -- avoids all the guess-from-fragment-distribution failure modes from V5/V6/V7.

92. **v4 wins ONLY when base is hemisphere; for pure-poly base, v1 wins** -- chimera_octa_octa_v4 (forced v4) = 6.28 nm. chimera_octa_octa (v1) = 5.15 nm. v4 LOSES by 1.13 nm even for matched octa+octa. Compare hemi+octa cases where v4 wins decisively: chimera_octa_dome (R20+octa, v1) 12.84 nm vs chimera_v4_octa (R20+octa, v4) 6.95 nm — v4 wins by 5.9 nm. So v4's pair-aware advantage manifests when bridging from a CURVED hemisphere to a polyhedral cap (hemi has continuous-arc structure that v4's pair-keeping geometry matches), but for pure-polyhedral base+upper combos, v1's centroid-distance heuristic finds better splice points (no curved arcs to disrupt). FINAL splicer-choice rule (lesson #92 = ultimate refinement): use v4 IFF (base.is_hemisphere AND upper.is_uniform_platonic). For pure-poly base combos, ALWAYS use v1. V9 should add base-type detection (hemisphere vs polyhedron) and combine with V8's upper-cap-name lookup.

93. **V9 splicer: HEMI vs POLY base detection -- final composed splicer-choice rule** -- splice_chimera_v9_base_aware.py adds KNOWN_HEMIS lookup table to detect dnaxis hemispheres by (n_nt, n_strands) signature. Final rule per all session lessons: HEMI base + octa/tetra upper -> v4 (lesson #77+#92); HEMI base + cube/dodeca/icosa/J34 upper -> v1 (lesson #88-#90); POLY base + ANY upper -> v1 (lesson #92). 4/4 correct on test cases. KNOWN_HEMIS = {(2436,33):R15, (3570,48):R18, (4494,60):R20, (5124,71):R22, (6636,91):R25}. V9 also keeps V6's symmetry-mismatch warning (only fires for poly+poly). Production-ready splicer interface that composes all 23 splicer-related lessons (#71-#93). Next iteration: V10 could add expected-max-bond REGRESSION model from session data to give users an estimated quality score before building.

94. **V10 splicer: HEMI+OCTA-only v4 -- evidence-based conservative rule** -- splice_chimera_v10.py drops V9's HEMI+tetra->v4 clause based on chimera_v4_tetra evidence (R20+tetra v4 = 18.77 nm vs v1 chimera_tetra = 7.70 nm). V4 only proven to win in ONE case: HEMI base + octa upper (chimera_v4_octa: 6.95 vs chimera_octa_dome v1: 12.84). All other combos (HEMI+J34/cube/dodeca/icosa/tetra, POLY+anything) use v1. Most conservative possible rule -- v4 only when there's empirical evidence it wins. 6/6 correct on test cases. Production splicer is now V10. Future evidence may add more v4-cases (e.g. HEMI+tetra at smaller R might work; not yet measured), but absent evidence, conservative default = v1.

95. **Multi-cap chimera is FEASIBLE -- 3+ stacked elements work** -- chimera_R20_octa_octa_multi (R20 hemi base + octa middle + octa upper, 3 elements stacked) gives max bond 9.29 nm with 1 closed scaffold loop. Built by using existing chimera_v4_octa as the "hemi" input to splice_chimera.py with another octa as upper. Total 7254 nt (5 nt over M13, needs M13+p8064). Demonstrates that the splicer composes -- chimeras can be used as inputs to further splicing. Opens the door to 4+ element multi-cap towers, mixed-shape multi-caps (e.g. R+octa+tetra+icosa), and arbitrary stacking. Key constraint: each splice still requires single closed-loop scaffold input, so the output of splice N must be valid before serving as input to splice N+1. Implication for design: hierarchical chimera assembly is possible. Future direction: build splice_chimera_compose.py that chains multiple splice operations automatically.

96. **V11 splice_chimera_compose.py: auto-chain N-cap multi-cap chimeras** -- Per lesson #95, the splicer composes. V11 automates this: takes a list of (--upper-top, --upper-conf-or-oxdna) pairs, applies V10 rule per stage, verifies single-closed-loop scaffold between stages. Tested on R20+octa+octa+octa (4-element): produces same output (8898 nt, 9.29 nm max) as manual chained-splice. Handles unknown intermediate (n_nt, n_strands) signatures by falling through to V10's conservative-v1 default. Each stage output stored in <out-dir>/stage_N/ for debugging. Final output copied to <out-dir>/chimera.{top,conf,oxdna}. Production-ready compose interface for arbitrary N-cap towers.

97. **Pure-poly multi-cap PRESERVES library-cleanest max bond** -- chimera_tetra_octa_octa_v11 (3-element pure-poly: tetra base + 2 octa caps) gives max bond 4.94 nm -- TIES with chimera_tetra_octa (LEADER, 1-cap pure-poly) and chimera_R15_octa_v4 (BREAKTHROUGH, hemi+poly). So adding additional octa caps to a pure-poly base via V11 does NOT degrade splice quality. Compare hemi+multi-cap which jumped 6.95 -> 9.29 nm when adding a second cap. Pure-poly composition is BETTER than hemi-bearing composition. 4404 nt (FITS M13!), 63 nm tall tower. Implication for design: when scaling chimeras to micron-scale via multi-cap, pure-poly base + multi-octa caps is the optimal route. M13 (7249 nt) supports up to ~3 octa caps on tetra base (1380 + 3*1116 = 4728 nt for the mass + splicing overhead).
