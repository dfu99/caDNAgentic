# AFK Pipeline Progress -- V14 freq-2 R=20 + p8064

Tracking 4-stage pipeline from AFK_PIPELINE.md. One-line entries; commit SHAs in parens.

## Stage 1 -- cadnano JSON emitter

- [DONE] **S1a** 2026-04-23: skeleton emitter `scaffold_to_cadnano.py` with `build_skeleton()` produces 384 vstrands (324 hemi + 60 icosphere edges) at HELIX_ARRAY_LEN=64. Output: `iterations/scaffold_v14_R20_skeleton.json`.
- [TODO] S1b: walk Eulerian circuit and populate scaf arrays with 5/3-prime neighbor pointers
- [TODO] S1c: validate with `tools/cadnano_verifier.py` and iterate until PASS

## Stage 2 -- staples

- [TODO] S2a: place staples at ~10.5 bp spacing
- [TODO] S2b: optionally autobreak; re-verify

## Stage 3 -- oxDNA

- [TODO] S3a: clone tacoxDNA only
- [TODO] S3b: run cadnano_oxDNA.py -he with p8064; verify nucleotide count

## Stage 4 -- sanity

- [TODO] S4: render .oxdna; write AFK_COMPLETE marker; update planning.md

## Known caveats

- Hemisphere helix count = 324 at R=20 (vs 498 at R=22 originally cited). Lower R means fewer total helices — bp budget will likely come in *under* 7185.
- HELIX_ARRAY_LEN=64 is generous; icosphere helices need ~34 bp. May tighten to 48 once routing is verified.
- Lattice positions (row, col) are placeholder integers, not honeycomb-conforming. tacoxDNA `-he` flag treats them as honeycomb coords and computes 3D positions from row/col — this will produce GEOMETRICALLY WRONG output unless we override with explicit 3D coords. Need to investigate tacoxDNA's input options for non-lattice designs (or write a custom converter).
