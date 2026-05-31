# MagicDNA — digest & transfer notes

**Pfeifer, W. G., Castro, C. E., Arya, G.** "Versatile computer-aided design of
free-form DNA nanostructures and assemblies." *Sci. Adv.* **9**, eadi0697 (2023).
DOI: 10.1126/sciadv.adi0697

PDFs in this dir:
- `... (MagicDNA ...) - main.pdf`
- `... (MagicDNA ...) - SI.pdf`  (73 pp, 67 figs; the file the PI sent 2026-05-31)

Digested 2026-05-31 in response to PI Slack ("I've sent you files — see below").

---

## What it is
A CAD pipeline (MATLAB front-end, exports to cadnano/oxDNA) for **free-form
multi-helix-bundle DNA origami** built from a line sketch. It is the closest
published tool to caDNAgentic's chimera scope: arbitrary 3D curves and graphs,
heterogeneous cross-sections, automated scaffold routing, oxDNA-in-the-loop,
hierarchical assembly. Demonstrated library: full alphabet + numerals + named
shapes (Hilbert, Nozzle, Gclef, Queen, Trifolium, NuSpring, FNANO).

## Design workflow (per-structure pattern, repeated in every Fig. S3/S6/S38–S47)
1. **Line sketch** — target shape as a graph: vertices + edges (the centerline).
2. **Cross-section per edge** — pick a helix-bundle profile (6HB, 12HB, SQ2×4,
   triangular 7HB, …) and *extrude* it along each line segment.
3. **Connectivity matrix** — edges + per-edge integers encode assembly order and
   drive automated scaffold + staple routing.
4. **Vertices bend via edge gradients** (see law below) — no manual vertex tuning.
5. **oxDNA** the mean configuration; iterate.

## The transferable quantitative result — edge-gradient → bend-angle law
Fig. S1b / S2. A gradient in base-pairs-per-cross-section-layer at a joint bends
the bundle by a predictable angle:

```
alpha = 2 * atan( (dZ2/dN_x) * 0.34 / spacing )
```

- `dZ2/dN_x` = Δbp per layer across the cross-section (the "edge gradient", an integer knob)
- `0.34 nm` = rise/bp;  `spacing` = effective inter-helix spacing
- oxDNA validation (Fig. S2) across 12HB, SQ2×4, 6HB, SQ4×2 (honeycomb **and**
  square lattices) tracks the **spacing ≈ 3.2 nm** continuum curve. The 2.0/2.5 nm
  geometric spacings over-predict the angle — the *effective* bending spacing is larger.
- Range: gradient 0→27 spans bend 0°→~145°.

Read-offs (spacing 3.2 nm): 60°→g≈5, 90°→g≈9, 120°→g≈16, 135°→g≈23.

Figure: `figures/magicdna_edge_gradient_law_2026-05-31.png`.

## Other transferable techniques
- **Modular design discipline** (SI "Design iterations"): design + simulate each
  sub-component individually; integrate only once each meets its target geometry;
  budget **1–2 extra integration iterations**. Vertex angles are *not* iterated —
  the edge-gradient algorithm is robust from the vertex study. Matches and
  validates the chimera nested-component approach.
- **Heterogeneous cross-sections in ONE structure via transition planes**
  (Fig. S47 "i"/"j"): a triangular 7HB bundle joined to 2×2 and 4×4 square bundles,
  with explicit transition planes where the profile changes. This is the
  *same-tool* analog of chimeric routing (joining dissimilar cross-sections) — a
  concrete reference pattern for the curved↔faceted join.
- **Hierarchical assembly via sticky-end overhangs**: Nozzle species α/β/γ/δ
  multimerize into chains at 10–20 mM Mg (Figs. S9–S18). Programmable
  higher-order assembly from a free-form monomer.
- **Wet-lab calibration**: 14 h thermal anneal (65→30 °C); folding yields
  **81–93%** by agarose-gel band intensity across all 7 named structures
  (Table S1). Nozzle needed an extended anneal.

## Why it matters to caDNAgentic / chimera
1. **Pre-compute vertex gradients instead of sweeping R.** The faceted-cap vertex
   geometry the project finds empirically (R9–R16 sweep; lessons #205/#207) has a
   closed-form, oxDNA-validated predictor here. R-sweep can become *verification*
   of a pre-computed gradient rather than blind search.
2. **Transition-plane heterogeneous cross-section** is the published precedent for
   joining dissimilar bundles — directly relevant to the curved↔faceted junction
   that fails at an equator splice (lesson #204) but holds when nested (#205/#207).
3. **Modular simulate-then-integrate** is exactly the nested-component method, now
   with an external recommendation ("1–2 integration iterations").
4. **Yield context.** MagicDNA's free-form structures fold at 81–93% wet-lab yield.
   The project's oxDNA shed-NT MARGINAL band (~12%) is a *pre-screen* proxy; these
   yields suggest the bar may be conservative and worth cross-checking on the bench.

## Integration candidate?
MagicDNA is MATLAB + a cadnano export path. For the project it is most valuable as
(a) the **edge-gradient design law** (portable formula, adopt directly) and
(b) a **reference for the connectivity-matrix abstraction** and transition-plane
joins. A full code integration is lower priority than lifting the law.

See `tasks/lessons.md` Lesson #208.
