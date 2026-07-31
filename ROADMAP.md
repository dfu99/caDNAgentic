# cadnagentic — distribution state & roadmap

Checkpoint for testing the standalone distribution. `caddna-harness` v0.3.0.

## What ships and works standalone (`pip install`, no repo / GPL / binaries / subscription)

- **`cadnagentic`** — interactive REPL + CLI. Plain-language prompt → native design → shape-fidelity
  gate → report. Commands: `gen`, `fidelity`, `report`, `cost`, `benchmark`, `relax` (opt), the shell.
- **Native design engine** (clean-room A-trail; the imported DAEDALUS/PERDIX principles as original
  pure-Python code):
  - surfaces of revolution — sphere, ellipsoid, capsule, tube/cylinder, cone (deformed geodesic mesh)
  - wireframe polyhedra — tetra, cube, octahedron, dodecahedron, icosahedron, cuboctahedron
  - **2D planar glyph wireframe (native PERDIX-2D)** — letters / characters
- **Objective fidelity** — hull-silhouette IoU (SoR), facet-normal EGI + Chamfer (polyhedra, rotation-
  grid aligned), 2D footprint IoU (glyphs).
- **89-point benchmark** — `cadnagentic benchmark` runs the whole corpus through the native engine.
  Current native coverage: **40 / 89**. It honestly reports what it cannot build.

## Optional (used only if present; degrade gracefully, never required)

Metered `agent`/`sdk` backends (Claude CLI / API key), oxDNA relaxation, the external-tool backends
(full-object DNAxiS, pyDAEDALUS, PERDIX/TALOS binaries, cadnano), and the batch Fable-vs-Opus A/B.

## Future work (filed, not started)

1. **MagicDNA-style multi-component hierarchical assembly** (Huang & Castro) — the freeform
   airplane/cup capability. This is NOT an A-trail delta: it needs a new *component/assembly layer*
   (parameterized bundles/plates, relative placement, scaffold routing across component junctions,
   multi-scaffold support) plus a composite-shape fidelity notion. The biggest, most different track.
2. **Native lattice / raster backend** → rectangle, multilayer_sheet, block, cuboid, box
   (~24 corpus shapes — the single largest coverage gain). Solid/sheet = raster of parallel duplices.
3. **Torus** — revolve a circle offset by the major radius → genus-1 mesh, route with the native A-trail.
4. **Featured (genus>0)** — a sheet with a hole; the same open-boundary machinery as glyphs.
5. **Helix bundle** — N-helix bundle on a honeycomb cross-section (the TALOS bundle-edge delta).
6. **Organic / arbitrary mesh** — routes today when a `.ply` is supplied; needs prompt→mesh sourcing.
7. **Open-SoR fidelity** — cone/paraboloid open shells still fail the (closed-surface) fidelity target.
8. **Native geometry refinement** — DX double-crossovers + a scaffold-length budget (SoR nt counts are
   large today because the coarse wireframe sets the shortest edge to a fixed bp).

## Autonomous dev loop

`scripts/dev_loop/` can close these gaps unattended (isolated worktree per tick, shell-arbitrated
merge gate that can't land a regression). It is currently **stood down** (disarmed, cron removed). To
revive: re-add the crontab line, `rm scripts/dev_loop/STOP`, `touch scripts/dev_loop/ARMED`. See
`scripts/dev_loop/README.md`.
