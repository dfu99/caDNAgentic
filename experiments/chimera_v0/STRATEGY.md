# Chimeric Sphere + Dodecahedron -- Design Strategy

## Goal

A single DNA origami structure with:
- *Bottom hemisphere*: curved/axisymmetric (DNAxiS / Han 2011 / Fu method)
- *Top dodecahedron*: wireframe polyhedron (DAEDALUS / Veneziano method)
- *One continuous M13 scaffold* threading through both halves

## Why this is hard

The two methodologies are incompatible by default:

| Aspect          | DNAxiS (curved)                | DAEDALUS (wireframe)            |
|-----------------|--------------------------------|----------------------------------|
| Architecture    | Stacked DX rings on axis       | One DX duplex per polyhedron edge |
| Scaffold path   | Sequential ring traversal      | Eulerian circuit through vertices |
| Helix density   | Dense bundle (concentric)      | Sparse mesh (edges only)         |
| Crossover style | Interring half-crossovers      | Vertex DX-tile crossovers        |

The challenge is the *equator interface*: where the densely packed top ring of the hemisphere transitions into the sparse pentagonal edges of the dodecahedron base.

## Approach (v0)

### Step 1: Geometric layout (THIS PASS)
- Generate a hemisphere of radius R as concentric rings
- Place a dodecahedron of edge length L on top, oriented so a pentagonal face sits at the equator
- Match: R, L such that pentagon vertices coincide with hemisphere top-ring helix positions
- Render as 3D matplotlib figure for visual sanity check

### Step 2: Scaffold routing (NEXT PASS)
- Route hemisphere scaffold from bottom pole, ring-by-ring up to equator
- Splice into Eulerian circuit of dodecahedron edges
- Return scaffold via the same vertex back to start (closed loop) OR leave as linear

### Step 3: cadnano JSON construction (FUTURE)
- Use DNAxiS API to generate hemisphere portion → cadnano JSON
- Use DAEDALUS to generate dodecahedron portion → cadnano JSON
- Splice the two JSONs at the equator helices (custom merge tool)
- Verify with `tools/cadnano_verifier.py`

### Step 4: Iteration
- oxDNA simulation (relaxation + MD) for stability
- PCA shape analysis to confirm chimeric geometry preserved

## Key parameters

- Hemisphere radius: 30 nm (half of typical ~60 nm origami sphere)
- Dodecahedron edge length: 21 nm (63 bp = 6 turns, DAEDALUS standard)
- Scaffold: M13mp18 ssDNA, 7249 bases (need ~5000–7000 bp budget)
- Number of rings in hemisphere: ~12 (R=30 nm, h=2.5 nm/ring)
- Dodecahedron edges: 30 (standard)

## Open questions

1. Should the dodecahedron be *closed* (fully formed polyhedron) or *open dome*
   (matching geometry of a hemisphere)? An open dome (half-dodecahedron) would
   let the structure resemble a closed sphere overall.
2. How to handle the scaffold base-pair mismatch at the interface -- likely needs
   an "adapter" region of unstructured ssDNA loop.
3. Is the M13 scaffold long enough? 30 edges × 63 bp = 1890 bp for dodecahedron.
   12 rings × ~330 bp = ~4000 bp for hemisphere. Total ~5900 bp. Should fit.

## Evaluation criteria

See `evaluators/`:
- `eval_scaffold_continuity.py`: scaffold is single closed/linear strand, no fragments
- `eval_geometric_closure.py`: hemisphere top ring vertices align with dodecahedron base
- `eval_genus.py`: combined surface has expected topological genus (= 0 for closed shell)
