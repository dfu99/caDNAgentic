# Backend headless recipes (verified -> oxDNA)

Nailed by the backend-recipes workflow. Each produces design.oxdna + design.top. All the
Rosetta tools need macOS + Rosetta 2 (`arch -x86_64`); copy the release dir to a writable cwd.

## PERDIX (2D/planar wireframe DNA origami)

- **available:** True  |  **verified_nt:** 6006

**input_format:**

```
Interactive stdin, 2 prompts. INPUT 1 (target geometry): an integer 1-24 selecting a built-in demo, OR a geometry filename located in input/ with extension .ply/.geo/.igs/.iges/.svg. The chooser reads the line as a character string, then scan()'s for the last '.': a dot => treat as file (name.ext, must exist at input/name.ext); no dot => parse as integer demo id (source: .repos/PERDIX/src/1_Input.f90 Input_Initialize, lines 84-115). INPUT 2 (min edge length): menu 1-9 (1=42bp ... 9=126bp) or a typed bp value >=37. Cross-section is fixed DX honeycomb 2-duplex. PLY = standard ASCII PLY mesh: N planar vertices (x y z, z=0) + faces "<k> i0 i1 ... i(k-1)" (0-indexed); every mesh EDGE (boundary+internal) becomes one DNA duplex, so the PLY IS the wireframe.
```

**general_input:**

```
YES — arbitrary generated geometry works via a pre-meshed planar .ply that the harness writes into input/. VERIFIED: I authored a novel 7-vertex/6-triangle hexagon (input/custom_hex.ply, NOT any of the 24 demos), ran `printf "custom_hex.ply\n1\n" | arch -x86_64 ./PERDIX-Terminal`, and got a complete design (12 edges, 27 staples, 2431 nt) plus cadnano JSON + .cndo, then converted to oxDNA (2431 nt). The .ply importer (src/Importer.f90 Importer_PLY, lines 49-108) is PURE FORTRAN — it parses vertices/faces directly with zero Python shell-out, so it fully sidesteps the py2.7 mesher. REQUIREMENT: the harness must emit an already-triangulated/quad-meshed PLY (do its own 2D meshing); PERDIX does NOT mesh a PLY for you. Bare polygon outlines belong to the .geo/.svg path, which does NOT work here (see blockers).
```

**invocation:**

```
## Headless run (must copy the release dir to writable scratch first; cwd MUST contain env.txt + input/ + tools/ + output/):
cp -R /Users/dan/code/caDNAgentic-harness/.repos/PERDIX/release/_mac_probe /tmp/recipe_perdix/perdix
cd /tmp/recipe_perdix/perdix
mkdir -p output   # PERDIX rm's/recreates the per-design SUBdir but needs parent output/ to exist

## --- ARBITRARY shape (preferred): drop a pre-meshed planar PLY into input/, feed BARE filename ---
cp myshape.ply input/myshape.ply
printf "myshape.ply\n1\n" | arch -x86_64 ./PERDIX-Terminal
#   line 1 = bare filename WITH extension, NO path/slash (a '/' terminates the Fortran list-directed
#            char read -> "input conversion error"; PERDIX auto-prepends input/ and checks it exists)
#   line 2 = min edge length: menu 1-9 (1=>42bp,3=>63bp,5=>84bp...9=>126bp) OR a literal bp value >=37

## --- Built-in demo (verified): 1st line = integer 1-24 ---
printf "19\n1\n" | arch -x86_64 ./PERDIX-Terminal
#   19 = L-Shape[42bp]; runs in ~1s; exit 0; look for "+=== completed" banner in stderr
```

**raw_output:**

```
Written to output/<name>_DX_<bp>bp/ (e.g. output/19_L_Shape_42bp_DX_42bp/ or output/custom_hex_DX_42bp/). Key files: (a) <name>_DX_<bp>bp_16_cndo_format.cndo — CanDo v1.0 .cndo, columns dnaTop,id,up,down,across,seq; contains full 3D nucleotide coords AND the actual DNA sequence baked in (M13-derived scaffold + designed staples). (b) <name>_DX_<bp>bp_15_json_caDNAno.json — cadnano2 JSON on honeycomb lattice. (c) <name>_DX_<bp>bp_17_sequence.csv — per-strand sequences (row1 = scaffold, then staples), incl. lengths. Plus 14 *.bild Chimera viz files, TXT_Sequence.txt, TXT_Edge_Length.txt, TXT_PERDIX.txt (verbose log).
```

**to_oxdna:**

```
## PREFERRED: CanDo (.cndo) path — sequence already baked in, faithful 3D coords, no seq file, no warnings:
PY=/Users/dan/.conda/envs/cn24-agentic/bin/python   # Python 3.10.4, has numpy
cp output/<name>_DX_<bp>bp/<name>_DX_<bp>bp_16_cndo_format.cndo design.cndo
$PY /Users/dan/code/caDNAgentic-harness/.repos/tacoxDNA/src/CanDo_oxDNA.py design.cndo
# -> writes design.cndo.oxdna and design.cndo.top (converter appends .oxdna/.top to the input name)
mv design.cndo.oxdna design.oxdna
mv design.cndo.top   design.top

## ALTERNATIVE: cadnano JSON path (same 6006-nt topology, but emits many "strands seem too far apart"
## warnings because wireframe helices don't sit on tacoxDNA's assumed honeycomb lattice -> geometry is
## lattice-reconstructed, less physical; would need `-q scaffold.seq` for real bases). Prefer CanDo.
$PY /Users/dan/code/caDNAgentic-harness/.repos/tacoxDNA/src/cadnano_oxDNA.py design_cadnano.json he
```

**blockers:**

```
No hard wall for the intended use. Real, verified end-to-end: PERDIX demo-19 and a novel custom PLY both -> oxDNA (design.top line1 "6006 70" and "2431 28" respectively). Caveats to wire into the router: (1) x86_64-only Mach-O binary => needs macOS + Rosetta 2 (arch -x86_64); not runnable on Linux/ARM natively. (2) cwd must be a writable COPY of the release dir containing env.txt + input/ + tools/ + output/ (parent output/ must pre-exist). (3) THE py2.7 WALL is real but ONLY on the .geo/.iges/.svg parametric route: src/Importer.f90 Importer_GEO (line 173) shells out to `python tools/Shapely/Shapely.py` + PyDistMesh whenever the .geo header face-count is 0 (boundary-only), and SVG converts to such a boundary .geo first — that needs Python 2.7 + Shapely 1.6.4 + PyDistMesh, which are NOT installed here, so those inputs fail. AVOID entirely by feeding pre-meshed PLY (pure Fortran, confirmed working). (4) First-input file path must be a bare `name.ext` in input/ (no slashes) or the Fortran list-directed read dies with "forrtl: severe (64) input conversion error". (5) cadnano-JSON->oxDNA path works but geometry is distorted (far-apart warnings); use the .cndo path for faithful coords+sequence.
```

## TALOS (3D arbitrary-cross-section wireframe DNA origami; 6-helix-bundle edges). Precompiled Fortran binary TALOS-Terminal, Mach-O x86_64, run under Rosetta 2 via `arch -x86_64`.

- **available:** True  |  **verified_nt:** 3108

**input_format:**

```
Target geometry as a surface mesh. Two forms: (a) one of 40 built-in polyhedra selected by integer id 1..40 (listed in input/*.ply and in the binary's menu); (b) an ASCII PLY mesh file (standard `ply / format ascii 1.0`, element vertex x/y/z, element face `property list uint8 int32 vertex_indices`). Triangular AND polygonal (quad+) faces are accepted (the cube demo uses quad faces). Design knobs are the 3 remaining integer args (vertex style, cross-section connection, min edge length in bp).
```

**general_input:**

```
YES — accepts ARBITRARY generated geometry, not just the 24/40 demos. Mechanism (Importer.f90 line 62 + 1_Input.f90 lines 100-105/146-151): if arg1 contains a dot it is split into name.ext and TALOS opens `input/<name>.<ext>` relative to cwd. So the harness writes its mesh to input/<name>.ply and calls `arch -x86_64 ./TALOS-Terminal <name>.ply <vertex> <section> <edge>`. VERIFIED end-to-end: I authored a non-demo triangular prism (6 verts / 5 faces / 9 edges, /tmp/recipe_talos/run/input/prism_custom.ply), ran `arch -x86_64 ./TALOS-Terminal prism_custom.ply 1 1 1`, got output/prism_custom_6HB_42bp_Flat/, converted its .cndo -> oxDNA = 5034 nt / 61 strands. LIMITATION: supported mesh types are .ply (direct), .geo (direct), and .stl/.wrl (only via `tools/meshconv`, which is ABSENT from this mac release) — so on this machine the harness must emit ASCII PLY (or GEO); STL/WRL will fail. Mesh should be a closed manifold polyhedron (wireframe scaffold routing).
```

**invocation:**

```
HEADLESS via command-line ARGUMENT mode (NOT the interactive stdin menu — that's why the earlier `printf "1\n1\n"` probe hit EOF; the menu needs 4 lines, but passing 4 argv completely bypasses stdin). Source 1_Input.f90 lines 91-168: if iargc()>0 it reads 4 positional args: geometry, vertex, section, edge-length.

Setup once (copy release into a writable cwd that contains env.txt + input/):
  cp -R /Users/dan/code/caDNAgentic-harness/.repos/TALOS/release/_mac_probe/. /tmp/recipe_talos/run/
  cd /tmp/recipe_talos/run

Built-in demo (tetrahedron, flat vertex, inner connection, 42bp min edge), VERIFIED:
  arch -x86_64 ./TALOS-Terminal 1 1 1 1 </dev/null

Arg meaning: <geom> <vertex> <section> <edge>
  geom   = 1..40 built-in id, OR a filename like `myshape.ply` (arbitrary; see general_input)
  vertex = 1 flat, 2 mitered
  section= 1 inner-connection 6HB, 2 middle-connection 6HB
  edge   = 1..5 -> min edge length 42/63/84/105/126 bp
Runs to completion, exits 0, ~0.4s. Redirect stdin from /dev/null. The startup lines `sh: title/mode/color: command not found` and `date: illegal time format` are harmless: they are Windows console cmds issued via SYSTEMQQ that no-op on macOS and do NOT affect output.
```

**raw_output:**

```
Writes to output/<name>_6HB_<edge>bp_<Vertex>/ (e.g. output/01_Tetrahedron_6HB_42bp_Flat/). Key product files (prefix = dir name):
  ..._16_CNDO.cndo          -> CanDo v1.0 text: full 3D dnaTop (per-nt up/down/across + assigned base), dNode xyz, triads, base-pairs. Self-contained (scaffold+staple sequences already embedded). BEST oxDNA input.
  ..._15_JSON_caDNAno.json  -> caDNAno JSON (would need a scaffold sequence for tacoxDNA's cadnano_oxDNA.py).
  ..._17_sequence.csv       -> final staple + scaffold sequences (row 1 = scaffold, 1512 nt for the tetra).
  plus ..._00_PLY.ply, ..._NN_*.bild (Chimera viz), .geo, TXT_*.txt logs.
Sequences: env.txt has `para_set_seq_scaf 0` = use the default M13mp18/p7249-family scaffold baked into env.txt, so sequences are auto-assigned; no user sequence input required.
```

**to_oxdna:**

```
Use tacoxDNA's CanDo converter on the .cndo (self-contained — no separate sequence file needed, unlike the cadnano-JSON route):
  /Users/dan/.conda/envs/cn24-agentic/bin/python \
    /Users/dan/code/caDNAgentic-harness/.repos/tacoxDNA/src/CanDo_oxDNA.py \
    output/01_Tetrahedron_6HB_42bp_Flat/01_Tetrahedron_6HB_42bp_Flat_16_CNDO.cndo
It appends suffixes, writing <cndo>.oxdna (configuration) and <cndo>.top (topology). Rename to design.oxdna / design.top:
  cp <cndo>.oxdna design.oxdna ; cp <cndo>.top design.top
Optional flags: -b/--box=N (box size), -f (print external-force file). Needs numpy (present in cn24-agentic).
```

**blockers:**

```
None fatal — full recipe works on this machine. Real end-to-end results: tetrahedron demo `1 1 1 1` -> design.top line1 = `3108 37` (3108 nt, 1 scaffold of 1512 nt + 36 staples); custom prism PLY -> `5034 61`. Minor caveats: (1) x86_64 binary must run under Rosetta 2 (`arch -x86_64`); on Apple Silicon Rosetta must be installed. (2) STL/WRL input unavailable (no tools/meshconv in the mac release) — emit ASCII PLY or GEO. (3) cwd MUST contain env.txt + input/, and generated meshes must be placed at input/<name>.ply before invocation. (4) Converter output filenames get `.oxdna`/`.top` appended to the full .cndo path (rename as shown). (5) Non-fatal SYSTEMQQ shell noise (title/mode/color/date) prints to stderr but does not affect the design.
```

## cadnano2-lattice

- **available:** True  |  **verified_nt:** 2016

**input_format:**

```
Programmatic: the build script consumes a list of (row,col) cadnano lattice positions + a per-helix length in bp (argv), and drives cadnano2's document/part model API headlessly. cadnano2 itself works on its in-memory model; no file input needed to build. Honeycomb step=21, square step=32; helix_len ideally a multiple of step. Valid honeycomb neighbor pairs (for crossovers) follow the (row+col) parity structure, e.g. (12,12)<->(12,13) horizontal, (12,13)<->(13,13) vertical.
```

**general_input:**

```
ARBITRARY. The harness passes any set of lattice (row,col) coordinates + helix length; the builder creates exactly those virtual helices, fills each with a full-length scaffold+staple duplex, and auto-places scaffold crossovers wherever two requested helices are honeycomb (or square) neighbors. Not limited to the 24 built-in demos — cadnano2 has no demo library; it is a programmable model. Both honeycomb ('he') and square ('sq') lattices verified. This is the intended path for SOLID/dense slabs/blocks the wireframe tools can't do.
```

**invocation:**

```
Headless build of a dense lattice block (no display needed; PyQt6 offscreen). Copy the builder to scratch first (do NOT edit .repos source). Builder at /tmp/recipe_cadnano2-lattice/build_block.py takes ARBITRARY geometry: argv = out.json, helix_len_bp, and a space-separated list of "row,col" honeycomb lattice positions.

# Honeycomb example (6-helix connected slab -> 504 nt):
QT_QPA_PLATFORM=offscreen /Users/dan/.conda/envs/cn24-agentic/bin/python /tmp/recipe_cadnano2-lattice/build_block.py /tmp/recipe_cadnano2-lattice/design.json 42 "12,12 12,13 13,13 13,12 14,12 14,13"

# Bigger slab (16-helix, 2016 nt):
QT_QPA_PLATFORM=offscreen /Users/dan/.conda/envs/cn24-agentic/bin/python /tmp/recipe_cadnano2-lattice/build_block.py /tmp/recipe_cadnano2-lattice/slab16.json 63 "$(/Users/dan/.conda/envs/cn24-agentic/bin/python -c 'print(" ".join("%d,%d"%(r,c) for r in range(10,14) for c in range(10,14)))')"

The builder does: sys.path.insert(0,'/Users/dan/code/caDNAgentic-harness/.repos/cadnano2'); import cadnano2.cadnano as cadnano; app=cadnano.initAppWithGui(); dc=list(app.documentControllers)[0]; dc.actionAddHoneycombPartSlot() (or .actionAddSquarePartSlot() for square); part=dc.document().selectedPart(); part.createVirtualHelix(r,c); vh.scaffoldStrandSet().createStrand(lo,hi); vh.stapleStrandSet().createStrand(lo,hi); part.createXover(sa,idx,sb,idx) between honeycomb neighbors at Crossovers.honeycombScafLow offsets; dc.writeDocumentToFile(out.json). No stdin. Run each design in a FRESH subprocess (QApplication is a singleton).
```

**raw_output:**

```
cadnano-legacy JSON (standard cadnano2 format) written by dc.writeDocumentToFile(). Structure: {"name":..., "vstrands":[{"num","row","col","scaf":[[vh5p,idx5p,vh3p,idx3p],...],"stap":[...],"loop","skip","stap_colors",...}]}. Written to the path passed as argv[1] (e.g. /tmp/recipe_cadnano2-lattice/design.json). Occupied-base sanity counter printed to stdout (OCCUPIED_BASES = helices*helix_len*2).
```

**to_oxdna:**

```
tacoxDNA cadnano converter. Writes <jsonbasename>.oxdna + <jsonbasename>.top into the CURRENT directory (basename only, so cd to the output dir first):

cd /tmp/recipe_cadnano2-lattice && /Users/dan/.conda/envs/cn24-agentic/bin/python /Users/dan/code/caDNAgentic-harness/.repos/tacoxDNA/src/cadnano_oxDNA.py design.json he

Second arg is the lattice type: 'he' for honeycomb, 'sq' for square (MUST match how the part was built). Output for design.json is design.json.oxdna + design.json.top; rename to design.oxdna/design.top if the harness wants those exact names. Sequence is OPTIONAL: add -q seqfile (one A/C/G/T line per virtual helix, R=random per base; e.g. an M13/p8064 scaffold split per helix — a raw p8064-style sequence lives in /Users/dan/code/caDNAgentic-harness/.repos/PERDIX/make/env.txt). With no -q, tacoxDNA assigns a random sequence; the nucleotide COUNT and geometry are identical either way. Optional -b box, -p virt2nuc map, -o oxview.
```

**blockers:**

```
No hard blocker — full end-to-end verified on this machine. Honest caveats: (1) It is NOT pure model-core / Qt-free: it constructs a real QApplication (CadnanoQt) but under QT_QPA_PLATFORM=offscreen, so it needs PyQt6 (present in cn24-agentic at /Users/dan/.conda/envs/cn24-agentic/lib/python3.10/site-packages/PyQt6) and runs with no display/X server. The advertised 'Dummy Qt, no PyQt' path fails because HeadlessCadnano (initAppWithoutGui) lacks documentWasCreatedSignal that Document.__init__ emits — would require monkeypatching source, which the offscreen route avoids. (2) QApplication is a process singleton: build ONE design per subprocess (the harness should shell out per design), don't loop in-process. (3) Harmless stderr noise: 'qt.qpa.fonts Populating font family aliases' + 'propagateSizeHints' warnings. (4) Crossovers only auto-place between coords that are genuine honeycomb/square neighbors; isolated helices still convert fine (tacoxDNA ignores crossovers for placement) but yield unconnected parallel duplexes. Verified runs, design.top line 1: 2x2 honeycomb 42bp=336 nt; 6-helix connected honeycomb 42bp(5 xovers)=504 nt; 2x2 square 64bp=512 nt; 16-helix honeycomb slab 63bp(18 xovers)=2016 nt (design.oxdna line count 2019 = 2016 nt + 3 header, consistent).
```

