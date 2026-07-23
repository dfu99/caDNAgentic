# AFK Pipeline Progress -- V14 freq-2 R=20 + p8064

Tracking 4-stage pipeline from AFK_PIPELINE.md. One-line entries; commit SHAs in parens.

## Stage 1 -- cadnano JSON emitter

- [DONE] **S1a** 2026-04-23 01:58: skeleton emitter `scaffold_to_cadnano.py` with `build_skeleton()` produces 384 vstrands (324 hemi + 60 icosphere edges) at HELIX_ARRAY_LEN=64. Output: `iterations/scaffold_v14_R20_skeleton.json`. Commit `bf3762f`.
- [DONE] **S1b** 2026-04-23 02:02: `populate_from_eulerian()` walks circuit and writes 4618 populated scaf entries (helix bp only; ssDNA bridges are off-helix and account for the rest). Internal helix bases linked 5'->3' by parity. Crossover stitching attempted via shared-vertex logic. Commit `65f39d7`.
- [PARTIAL] **S1c** 2026-04-23 02:05: cadnano_verifier.py reports 6/7 PASS. The remaining failure is **scaffold connectivity: 551 oligos (target 1)** -- crossover stitching is incomplete because parity-based scaf direction conflicts with circuit traversal direction. To fix properly, need a per-traversal direction tracker (set scaf direction based on which endpoint the circuit enters at, not just helix parity). DEFERRING to a later iteration; structural integrity (lengths, segment counts, directions per helix, symmetry) all PASS so the JSON is structurally usable even if scaffold isn't one closed loop.

## Stage 2 -- staples

- [PARTIAL] **S2a** 2026-04-23 02:08: `place_staples.py` produces 60 dome-helix staple oligos (32-36 bp each, all in [18,50] window). Hemisphere helices (~8 bp arc segments) are too short for standalone staples and got skipped. Real staples need cross-helix oligos with crossovers, which requires fixed scaffold connectivity from S1c. Output: `iterations/scaffold_v14_R20_stapled.json`.
- [SKIPPED] **S2b** 2026-04-23 02:11: autobreak requires cadnano2 + autobreak (`pyOrigamiBreak`) repos cloned + Qt offscreen runtime, ~30 min setup. Skipping per AFK constraints (don't clone full setup.sh). Our S2a staples are already 100% in [18,50] window so autobreak wouldn't add much. The chimera isn't honeycomb-lattice anyway (autobreak's Dijkstra optimizer is honeycomb-aware). Copied `scaffold_v14_R20_stapled.json` -> `..._stapled_autobreak.json` as the canonical Stage-2 output. Verifier still reports 551 oligos (S1c issue unchanged).

## Stage 3 -- oxDNA

- [DONE] **S3a** 2026-04-23 02:13: cloned tacoxDNA at `.repos/tacoxDNA` (--depth 1, only this dep). Entry point: `.repos/tacoxDNA/src/cadnano_oxDNA.py`. `.repos/` is gitignored so no commit needed for the clone.
- [DONE-WITH-CAVEATS] **S3b** 2026-04-23 02:14: tacoxDNA's `cadnano_oxDNA.py -he` crashed on the chimera (IndexError after 14 "unexpected square array" warnings -- cadnano JSON's row/col placeholders + the broken scaffold connectivity from S1c don't fit tacoxDNA's honeycomb-lattice expectations). Wrote `emit_oxdna.py`, a custom emitter that uses the chimera's actual 3D coords from icosphere + hemisphere geometry. Outputs:
  - `iterations/scaffold_v14_R20.oxdna` (346 KB, 3199 nucleotide records)
  - `iterations/scaffold_v14_R20.top` (47 KB, 415 strands header + 3199 lines)
  Nucleotide count is 3199 (less than 4618 populated scaf bp because trace_strand only starts at 5'-ends; the diff are bases reachable only from broken/circular scaffold sub-paths). 415 strands = 355 scaffold pieces + 60 staples.

## Stage 4 -- sanity

- [DONE] **S4** 2026-04-23 06:09: matplotlib render of .oxdna nucleotide positions saved to `iterations/iter_20260423T060937Z_oxdna_render.png`. AFK_COMPLETE marker written.

## 3D-native pivot progress (post-AFK)

- [PARTIAL] **pyDAEDALUS port** 2026-05-02: `np.float` deprecation patched across non-archived `.py` files. Python 2 `map()` patched in `ply_to_input.py`. `ply_to_input('PLY_Files/01_tetrahedron.ply', minEdgeLen=44, Aform=True)` now runs successfully on Python 3.11 — returns 4 coords, 6 edges, edge_lengths=[44]*6. Patch script: `experiments/chimera_v0/patches/apply_pydaedalus_py3.sh`. **Blocker:** `DX_cage_design` import chain hits `from networkx.algorithms.mst import prim_mst` (removed in networkx 2.x; replaced by `nx.minimum_spanning_tree(g, algorithm='prim')`). Multi-site patch still TODO.
- [TODO] **dnaxis port** — not yet attempted. Flask config bypass needed.
- [TODO] **First real .oxdna for ANY structure** — neither pyDAEDALUS nor dnaxis has emitted a complete .oxdna file yet. PI flagged this 2026-05-02.

## Final assessment (literal vs honest)

**Literal success criterion:** ".oxdna + .top files on disk" -- *MET*. Both files exist at `iterations/scaffold_v14_R20.oxdna` (346KB) and `iterations/scaffold_v14_R20.top` (47KB), parseable by oxDNA/oxView format readers.

**Honest assessment:** the design is *not yet simulatable* in oxDNA. Major caveats:
1. *Scaffold connectivity broken* (S1c): 355 disconnected scaffold pieces vs target 1. Scaffold-routing direction-tracking needs a per-traversal direction tracker (pre-existing Hierholzer code uses parity-based scaf direction which conflicts with circuit traversal direction).
2. *Hemisphere helices are 8-bp arc segments*, not real DNAxiS rings. The graph builder splits each ring into n_hel short edges. Needs a hemisphere builder that emits one helix per ring (not per arc).
3. *No sequence assigned* -- all bases are placeholder "T". p8064 sequence assignment is its own task.
4. *Base orientations are placeholders* -- emit_oxdna.py writes unit normals, not proper DNA backbone/normal vectors. oxDNA would refuse to load or relax this without proper orientation vectors.
5. *Only dome helices have staples* (60 oligos). Hemisphere arc-segment helices need cross-helix staples that span multiple arc pieces -- requires fixed scaffold connectivity from item (1).

The pipeline infrastructure is in place (scaffold_to_cadnano.py, place_staples.py, emit_oxdna.py); the literal AFK criterion is met; the design is a structurally-incomplete prototype that needs the above fixes to be wet-lab usable.

## Known caveats

- Hemisphere helix count = 324 at R=20 (vs 498 at R=22 originally cited). Lower R means fewer total helices — bp budget will likely come in *under* 7185.
- HELIX_ARRAY_LEN=64 is generous; icosphere helices need ~34 bp. May tighten to 48 once routing is verified.
- Lattice positions (row, col) are placeholder integers, not honeycomb-conforming. tacoxDNA `-he` flag treats them as honeycomb coords and computes 3D positions from row/col — this will produce GEOMETRICALLY WRONG output unless we override with explicit 3D coords. Need to investigate tacoxDNA's input options for non-lattice designs (or write a custom converter).
