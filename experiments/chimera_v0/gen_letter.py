#!/usr/bin/env python3
"""gen_letter.py — text / letters as routable DNA-origami manifolds (PI 2026-06-16: "can you
design things like letters?").

Letters are a 2D-wireframe problem. PERDIX is the field's native 2D tool but isn't wired into our
stack yet; meanwhile a FLAT extrusion fails pyDAEDALUS DX routing (degenerate thickness, lesson
#231 note). The fix: build each glyph as a voxel grid and extrude it to a chunky 3D SLAB whose
depth ~ stroke width, so it's a genuine closed 3D manifold the wireframe router accepts — and
whose cell edges are all equal length (uniform fragments route cleanly, lessons #73/#74).

Each filled cell contributes a front + back cap quad; a wall quad is added only on sides that face
an empty cell or the grid edge, so interior cell-edges stay flat and the silhouette (incl. letter
counters/holes like D, A, O) is watertight. Output PLY -> emit_mesh_pydaedalus.py -> oxDNA.

Usage:
  gen_letter.py --text DNA --out custom_ply          # one PLY per glyph
  gen_letter.py --text D --depth 1 --cell 1.0
"""
import argparse
from pathlib import Path

EXP = Path(__file__).resolve().parent

# 5-row blocky font (top row first). '#' = filled cell. Designed so counters (D/A/O holes) enclose.
FONT = {
    "D": ["##.", "#.#", "#.#", "#.#", "##."],
    "N": ["#.#", "##.", "#.#", "#.#", "#.#"],   # blocky: left bar + step + right bar
    "A": [".#.", "###", "#.#", "###", "#.#"],   # pointed apex on SOLID row -> edge-connected (manifold), enclosed counter
    "O": ["###", "#.#", "#.#", "#.#", "###"],
    "L": ["#..", "#..", "#..", "#..", "###"],
    "T": ["###", ".#.", ".#.", ".#.", ".#."],
    "H": ["#.#", "#.#", "###", "#.#", "#.#"],
    "E": ["###", "#..", "###", "#..", "###"],
    "I": ["###", ".#.", ".#.", ".#.", "###"],
    "X": ["#.#", "#.#", ".#.", "#.#", "#.#"],
    "C": ["###", "#..", "#..", "#..", "###"],
    "U": ["#.#", "#.#", "#.#", "#.#", "###"],
}


def write_ply(path, verts, faces):
    with open(path, "w") as f:
        f.write("ply\nformat ascii 1.0\n")
        f.write(f"element vertex {len(verts)}\nproperty float32 x\nproperty float32 y\nproperty float32 z\n")
        f.write(f"element face {len(faces)}\nproperty list uint8 int32 vertex_indices\nend_header\n")
        for v in verts:
            f.write(f"{v[0]:.6f} {v[1]:.6f} {v[2]:.6f}\n")
        for fc in faces:
            f.write(f"{len(fc)} " + " ".join(str(i) for i in fc) + " \n")


def glyph_mesh(grid, cell=1.0, depth=1.0):
    rows = len(grid)
    filled = set()
    for r, line in enumerate(grid):
        for c, ch in enumerate(line):
            if ch == "#":
                filled.add((c, rows - 1 - r))   # flip so row 0 is the top
    vmap = {}
    def vid(x, y, z):
        k = (round(x, 6), round(y, 6), round(z, 6))
        if k not in vmap:
            vmap[k] = len(vmap)
        return vmap[k]
    faces = []
    Z = depth * cell
    for (c, r) in sorted(filled):
        x0, y0 = c * cell, r * cell
        x1, y1 = x0 + cell, y0 + cell
        a, b, cc, d = vid(x0, y0, 0), vid(x1, y0, 0), vid(x1, y1, 0), vid(x0, y1, 0)
        e, f, g, h = vid(x0, y0, Z), vid(x1, y0, Z), vid(x1, y1, Z), vid(x0, y1, Z)
        faces.append([a, d, cc, b])             # front cap (z=0)
        faces.append([e, f, g, h])              # back cap (z=Z)
        if (c, r - 1) not in filled: faces.append([a, b, f, e])   # bottom wall
        if (c, r + 1) not in filled: faces.append([d, h, g, cc])  # top wall
        if (c - 1, r) not in filled: faces.append([a, e, h, d])   # left wall
        if (c + 1, r) not in filled: faces.append([b, cc, g, f])  # right wall
    verts = [None] * len(vmap)
    for k, i in vmap.items():
        verts[i] = k
    return verts, faces


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--text", default="DNA")
    ap.add_argument("--out", default=str(EXP / "custom_ply"))
    ap.add_argument("--cell", type=float, default=1.0)
    ap.add_argument("--depth", type=float, default=1.0, help="slab depth in cell units (keep ~1 so it's 3D, not flat)")
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    for ch in a.text.upper():
        if ch not in FONT:
            print(f"skip '{ch}' (not in font)"); continue
        v, f = glyph_mesh(FONT[ch], cell=a.cell, depth=a.depth)
        p = out / f"letter_{ch}.ply"
        write_ply(p, v, f)
        print(f"wrote {p.name}: {len(v)}v {len(f)}f")


if __name__ == "__main__":
    main()
