# Research direction — algorithmic shape search for DNA nanostructures

> Consult when: designing the chimera/shape exploration beyond hand-enumerated
> hemisphere+cap pairs; deciding search/mutation algorithms; adding new structure
> families. Pairs with `tasks/planning.md` (current priorities) and lessons #213/#214.

## The question (PI Slack 2026-06-02)
"Try structures other than chimeric hemispheres. What algorithm makes sense to
codify shape mutation?"

## Recommendation (one line)
**MAP-Elites (Quality-Diversity) over a generative shape grammar, with a cheap
geometric surrogate gating the expensive oxDNA-MD fitness.** Not a vanilla GA.

### Why QD / MAP-Elites, not a plain GA or Bayesian-opt-to-one-optimum
1. The PI's explicit goal is *diversity* ("try OTHER structures"). QD *illuminates*
   the whole design space — it keeps the best-stable structure in every geometric
   niche, instead of converging to a single winner. That is exactly "give me a zoo
   of stable shapes," not "give me the one most stable shape."
2. Fitness (MD disassociation fraction) is **expensive (~11 min/eval on one GPU)
   and noisy**. QD is sample-efficient and tolerates noise; a large-population GA
   would burn the GPU. A surrogate (geometric features → predicted stability) lets
   us pre-screen mutants and spend MD only on the promising/novel ones.
3. We already have the fitness signal wired and now observable (lesson #214):
   `analyze_disassociation.py` → frac → STABLE/MARGINAL/UNSTABLE.

## Representation = generative shape grammar (three families, one fitness)
"Codify shape mutation" = define a genotype with well-typed mutation operators.

**1. Curved (surface-of-revolution) — DONE, this is the seed generalization.**
   Genotype = radius profile `r(z)` + params. The hemisphere `r(z)=√(R²−z²)` is one
   point. `emit_hemisphere_dnaxis.py` now has a profile registry + `--shape`:
   `{hemisphere, ellipsoid (oblate/prolate), paraboloid, cone, capsule,
   superquadric}`. Mutation = perturb `(R, aspect, exponent)` (continuous → Gaussian
   step) or switch family (discrete). Built & routed tonight: `dnaxis_capsule_R12`
   (3612 nt tube+cap), `dnaxis_ellipsoid_prolate_R12` (2310 nt egg-dome).

**2. Polyhedral / wireframe — Conway operators as a closed mutation algebra.**
   Genotype = a polyhedron mesh; operators `{dual, ambo, truncate, kis, snub,
   ortho, expand, gyro, augment/diminish/gyrate}` each map a polyhedron to a new
   one — *this is literally a shape-mutation grammar* and it generates the whole
   Johnson/Archimedean/Catalan zoo (and novel members) from Platonic seeds. Route
   with DAEDALUS/TALOS (already integrated). Augment/diminish == the cap-nesting we
   already do, generalized.

**3. Chimeric (the project's edge) — module graph-grammar.**
   Genotype = a graph of components glued at R_eff-compatible seams. Depth-1 is
   today's hemi+cap. Generalize: stacked frusta, hemi+cylinder+hemi = closed
   capsule, branched junctions, mix substrates (a Conway-mesh cap on a superquadric
   base). Mutation = add/remove/swap a module or re-pick a seam. The 5 nm seam wall
   + ring-adjacency feasibility become the grammar's connection rule (a feasibility
   filter / repair op, not a hard pre-reject — measure, don't reject).

## Behavior space (the MAP-Elites archive axes)
Geometric descriptors, cheap to compute from the routed structure:
`sphericity · genus (topology — torus/handle vs sphere!) · face/ring count ·
aspect ratio · R_eff · seam count · nt budget`. Each cell keeps its most-stable
elite. PCA descriptors (PC1 length / PC2 cross-section / PC3 thickness — see
CLAUDE.md) are ready-made alternative axes.

## Fitness & the loop
`mutate → develop/route → (surrogate pre-screen) → oxDNA-MD → disassoc frac →
update archive → select elite → mutate`. Reuse the existing cron drain loop as the
evaluation engine; the MD verdict is the fitness. Diagram:
`figures/shape_mutation_algorithm.png`.

## Roadmap
- [x] Curved-family generator + mutation knobs (`--shape/--aspect/--exponent`).
- [x] Proof: build+route 2 non-hemisphere shapes (capsule, prolate ellipsoid).
- [ ] Geometric descriptor extractor (sphericity/genus/aspect/R_eff) → surrogate features.
- [ ] Wire the explore loop to evaluate **standalone** structures, not just pairs
      (today `discover_components()` globs `dnaxis_hemi*` and the splicer assumes a
      pair). Add a single-structure MD path so a lone capsule/ellipsoid can be scored.
- [ ] MAP-Elites archive (JSON grid) + mutation/selection operators.
- [ ] Conway-operator mesh generator → DAEDALUS routing (family #2).
- [ ] Surrogate (start: gradient-boosted regressor on geom features → frac).

## Open risks
- DNAxiS routing fails for some profiles/radii (ring-adjacency `KeyError`, e.g. hemi
  R19/R23). Not every genotype is feasible → the develop step must catch failures
  and mark that genotype infeasible (lethal mutation), not crash the loop.
- Steep `dr/dz` profiles (sharp cones, narrow waists) exceed the crossover bond
  length → unroutable. Offline ring preview (`build_surface_rings`) gives a maxjump
  proxy to pre-filter before spending a routing attempt.
