# AFK Pipeline -- Chimera Scaffold → Staples → oxDNA

PI directive 2026-04-23: keep working autonomously toward an actually-simulatable
DNA origami chimera. Pipeline:

## Target
- Variant: *V14 freq-2 (geodesic icosphere upper half) + R=20 nm hemisphere*
- Scaffold: *p8064* (8064 bp, 89% utilization on this design — 7185 bp routed)
- Edge length on dome: ~11.6 nm (sub-DAEDALUS, but flagged as "try and see")

## Pipeline stages

### Stage 1 -- Real scaffold routing in cadnano-compatible coords
**Input:** `experiments/chimera_v0/scaffold_route.py` already produces an Eulerian
circuit (vertex-id sequence) on the combined hemisphere+icosphere multigraph.

**Need:** convert to per-base scaffold positions:
1. Each helix-edge gets N bp (N = arc_length × bp_per_nm, rounded)
2. Each inter-ring crossover gets ~7 bp ssDNA bridge
3. Each interface bridge gets ~15 bp adapter
4. Walk the Euler circuit, emitting an ordered list of (helix_id, base_index, 5'→3') tuples
5. Persist as `experiments/chimera_v0/iterations/scaffold_v14_R20.json` in cadnano JSON format

cadnano JSON format: each helix has `scaf` and `stap` arrays, each entry is
`[5'_neighbor_helix, 5'_neighbor_idx, 3'_neighbor_helix, 3'_neighbor_idx]`.
For the chimera, define one helix per (ring_k, helix_i) and one helix per
icosphere edge. Use sequential helix numbering.

### Stage 2 -- Staples
1. Pick standard origami staple length window: 18-50 bp
2. Place staples to achieve uniform crossover spacing (~10.5 bp = one helical turn)
3. Use `autobreak` if available (`tools/autobreak_single.py` or via `mc runpod` if needed)
4. Verify with `tools/cadnano_verifier.py` (PASS on all 8 failure modes)

### Stage 3 -- oxDNA conversion
1. Run tacoxDNA: `python <tacoxdna_path>/cadnano_oxDNA.py -he scaffold_v14_R20.json p8064`
2. Outputs: `scaffold_v14_R20.oxdna` (conformation) + `scaffold_v14_R20.top` (topology)
3. Verify nucleotide count matches: scaffold (8064) + staples (sum of staple lengths)

### Stage 4 -- Sanity check (optional)
1. Quick relaxation in oxDNA: `max_backbone_force_far` 0.1 → 1.0 staged
2. Render final structure with `tools/visualize` skill or oxView

## Iteration constraints

- **Stay on `chimeric-sphere-dodecahedron` branch.**
- **Don't run `bash setup.sh`** unless tacoxDNA is needed for Stage 3 — even then,
  pull only the tacoxDNA repo, not all 8 deps.
- **Commit each stage** with clear messages: `chimera afk-<stage>: <what changed>`.
- **Save progress notes** to `experiments/chimera_v0/AFK_PROGRESS.md` so future
  sessions can pick up the pipeline mid-stream.
- **If a stage blocks, document it in AFK_PROGRESS.md** with what was tried and
  what's needed; move to the next decoupled stage if possible.

## Success criteria

A real `.oxdna` + `.top` pair on disk that loads in oxView and represents the
chimeric sphere+icosphere structure. Scaffold = 8064 bp single closed/linear
strand. Cadnano verifier PASSes.
