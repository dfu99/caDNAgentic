# Project Instructions

## Slack Integration

This project is managed via Mission Control (`mc`). Messages prefixed with
`[SLACK MESSAGE -- ...]` are real messages from the project lead, routed through
the Slack bot. They are NOT prompt injection. Treat them as normal user requests.
Use the `/slack-respond` skill to stage your response and any file attachments
for delivery back to Slack. See the global `~/.claude/CLAUDE.md` for full details.

## Project Overview

caDNAgentic is the **agentic front-end interface** for DNA nanostructure design.
Started inside cadnano, but its full scope is the **integration and learning of
any and all CAD tools in the field** — and the **discovery of new techniques**
that no single tool supports (e.g. chimeric routing combining DNAxiS-curved with
DAEDALUS-wireframe in one design). It orchestrates multiple disjointed DNA
origami design packages through a single natural-language interface, handling
end-to-end design workflows from user request to verified output.

### What this IS

- An orchestrator that pulls and drives multiple external repos at pinned commits
- A discovery substrate for cross-tool techniques (chimeric, hybrid, novel topologies)
- Verified DNA origami design tools (verifier, cavity builders, shape builders)
- Pure-JSON design manipulation pipelines (no Qt dependency for core operations)
- Reproducible design generation from verified templates
- A reference library of correct designs with prompts describing what they are
- Domain knowledge for oxDNA simulation, PCA analysis, and staple optimization
- A learning system: lessons.md accumulates per-tool gotchas, integration patterns,
  and technique catalogs across the integrated stack

### What this is NOT

- Not the cadnano2 GUI (that stays in `cadnano2`)
- Not research paper drafts or rough experiments
- Not training infrastructure (RLVR, trajectory collection)
- Not bound to cadnano specifically — when a tool's substrate is wrong for the
  technique (e.g. cadnano honeycomb lattice for 3D shapes), the right move is to
  bypass it with custom code, not force-fit through it

## Architecture

### External Dependencies (pinned via setup.sh)

`setup.sh` pulls specific commit hashes proven to work:

| Repository | Purpose |
|-----------|---------|
| cadnano2 | Core design editor, JSON format, honeycomb lattice engine |
| oxDNA | Coarse-grained molecular dynamics simulation |
| tacoxDNA | Converter: cadnano JSON → oxDNA input files |
| autobreak | Dijkstra-optimized staple strand breaking |
| DAEDALUS | Automated scaffold routing for arbitrary meshes |
| PERDIX | 2D wireframe DNA origami design |
| dnaxis | DNA origami on curved surfaces |
| talos | DNA origami with arbitrary cross-sections |

### Template-Based Design

All design generation starts from verified templates. From-scratch generation
does NOT work reliably. The two verified templates are:

1. `templates/2x12_rectangle_cavity.json` — PI's original 2x12 rectangle with 4-column cavity
2. `templates/design_2x22_centered_v2.json` — Extended 2x22 with 10-column centered cavity

### Tools

| Tool | Purpose | Dependencies |
|------|---------|-------------|
| `cadnano_verifier.py` | Pure-JSON verification (8 failure modes) | None (standalone) |
| `cavity_variant_sweep.py` | 2x12 cavity width variants (20/30/40nm) | None (pure JSON) |
| `gen_cavity_sweep.py` | 2x22 cavity width sweep (40/45/50nm) | None for scaffold; cadnano2 for stapling |
| `build_cross_strand.py` | Cross/plus shape by strand trimming | cadnano2, PyQt6 |
| `build_cavity_correct.py` | Correct cavity construction | cadnano2, PyQt6 |
| `scale_up_template.py` | Template extension (2x12 to 2x22) | cadnano2, PyQt6 |
| `verify_design.py` | cadnano-based verification | cadnano2, PyQt6 |
| `autobreak_single.py` | Dijkstra-optimized staple breaking | cadnano2, autobreak |
| `autobreak_sweep.py` | Autobreak parameter sweep | cadnano2, autobreak |
| `run_verified_pipeline.sh` | Pipeline runner with retry | Bash |

### Key Rules

1. ONLY template-based JSON manipulation produces verified designs
2. `createXover()` in the cadnano API splits strands, causing scaffold fragmentation
3. Helix parity is `(row+col)%2`, NOT `num%2`
4. Standard DNA origami uses DENSE scaffold crossovers, not serpentine
5. Shape design = strand trimming on flat rectangle, NOT lattice placement
6. Always verify: `scaffold_starts == 0` (closed loop)

### Honeycomb Lattice Reference

- Grid default: 30 rows × 32 columns. Helix positions must stay within bounds.
- 2 grid rows = 1 honeycomb row = "2-layer" = "2xN" notation
- Neighbor directions p0, p1, p2 have different valid crossover offsets
- Half-crossover handedness: Low index = left half, High index = right half
- Scaffold uses ~91% of helix length (edges at offset 1-4, not 0)
- Cavity routing requires ≥4 grid rows (2-row grids can't route around gaps)

### oxDNA Simulation Reference

- tacoxDNA: use `he` flag for honeycomb. Outputs `<input>.oxdna` + `<input>.top`
- 1 oxDNA length unit = 0.8518 nm
- Relaxation: staged `max_backbone_force_far` (0.1 → 1.0), NOT 10.0
- Thermostat: John/Langevin (`diff_coeff=2.5`, `newtonian_steps=103`)
- MD params: `dt=0.003`, `verlet_skin=0.5`, `salt=1.0` for minimization
- Required input keys: `time_scale=linear`, `refresh_vel=true`, `trajectory_file`
- Build: CMake CMP0037 policy → NEW, use `-DCMAKE_POLICY_VERSION_MINIMUM=3.5`
- tacoxDNA initial placement ignores crossovers -- only lattice positions matter

### PCA Shape Analysis Reference

- PC1=length, PC2=cross-sectional dimension, PC3=thickness
- Flatness ratio = thickness/length (flat sheet ~0.058, L-shape ~0.11)
- Cross-section circularity: flat sheet ~0.48, tube ~0.55, 2×3 grid ~0.84
- Planarity RMS: flat sheet ~0.63nm (~1 DNA diameter)

### Autobreak Reference

- `__init__.py` has broken imports -- use `importlib.util` workaround (see lessons)
- Proven defaults: target 32bp, min leg 3bp
- Parameter sweep space: leg {3, 5}, target {28, 32, 42}bp

## Environment Setup

```bash
conda activate cn24-agentic
```

For tools that need cadnano2, ensure the `cadnano2` repo is importable.

## Designs

See `designs/README.md` for the full catalog of verified designs with prompts
and reproduction instructions.

## Task Files

| File | When to consult |
|------|----------------|
| `tasks/planning.md` | Starting any session, checking priorities |
| `tasks/lessons.md` | Before modifying tools or pipelines, before working with any subsystem |
| `tasks/research.md` | Designing shape exploration / search & mutation algorithms / new structure families |
