#!/usr/bin/env python3
"""gen_custom_ply.py — author custom closed manifold PLY meshes for shapes the pyDAEDALUS library
lacks (PI: "what about stars, letters ...").

These drop into experiments/chimera_v0/custom_ply/ and the MeshGenerator (generators.py) scans that
dir too, so the generalized queue routes them through the same emit -> MD -> archive pipeline as the
54 library meshes. pyDAEDALUS wants a closed manifold of triangular faces with outward winding.

  star_bipyramid_5 : a 5-point star polygon (alternating outer/inner radius) as the equator of a
                     dipyramid -> all-triangle faces, robustly manifold (a 3D ninja-star / jack).
  letter_L         : an L-shaped footprint extruded in z -> a block letter (genus 0).

Usage: gen_custom_ply.py [--out custom_ply]
"""
import argparse
import math
from pathlib import Path

EXP = Path(__file__).resolve().parent


def write_ply(path, verts, faces):
    with open(path, "w") as f:
        f.write("ply\nformat ascii 1.0\n")
        f.write(f"element vertex {len(verts)}\n")
        f.write("property float32 x\nproperty float32 y\nproperty float32 z\n")
        f.write(f"element face {len(faces)}\n")
        f.write("property list uint8 int32 vertex_indices\nend_header\n")
        for v in verts:
            f.write(f"{v[0]:.6f} {v[1]:.6f} {v[2]:.6f}\n")
        for fc in faces:
            f.write(f"{len(fc)} " + " ".join(str(i) for i in fc) + " \n")


def star_bipyramid(points=5, r_out=1.0, r_in=0.42, h=0.85):
    """Dipyramid over a 2*points star polygon. Triangular faces only -> always manifold."""
    n = 2 * points
    verts = []
    for k in range(n):
        ang = 2 * math.pi * k / n
        rad = r_out if k % 2 == 0 else r_in
        verts.append((rad * math.cos(ang), rad * math.sin(ang), 0.0))
    top, bot = len(verts), len(verts) + 1
    verts.append((0.0, 0.0, h))
    verts.append((0.0, 0.0, -h))
    faces = []
    for i in range(n):
        j = (i + 1) % n
        faces.append([top, i, j])      # upper fan (CCW from outside)
        faces.append([bot, j, i])      # lower fan (opposite winding)
    return verts, faces


def letter_L(t=0.34, w=0.66, hgt=1.0, depth=0.5):
    """L footprint extruded in z. Footprint (CCW): an L = vertical bar (width t, height hgt) plus a
    foot (width w, height t). Decomposed into 2 boxes so triangulation is trivial & manifold."""
    # footprint outline, CCW
    fp = [(0.0, 0.0), (w, 0.0), (w, t), (t, t), (t, hgt), (0.0, hgt)]
    nf = len(fp)
    front = [(x, y, 0.0) for (x, y) in fp]      # z=0
    back = [(x, y, depth) for (x, y) in fp]     # z=depth
    verts = front + back
    # cap triangulation: 2 boxes -> bottom foot [0,1,2,3] and vertical bar [0,3,4,5]
    caps_front = [[0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 5]]
    faces = []
    for tri in caps_front:
        faces.append([tri[0], tri[1], tri[2]])                 # front (z=0), CCW outward (-z)
        faces.append([tri[0] + nf, tri[2] + nf, tri[1] + nf])  # back (z=depth), reversed (+z)
    for i in range(nf):                                        # side walls
        j = (i + 1) % nf
        faces.append([i, j, j + nf])
        faces.append([i, j + nf, i + nf])
    return verts, faces


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(EXP / "custom_ply"))
    ap.add_argument("--include-drafts", action="store_true",
                    help="also emit shapes that do NOT yet route through pyDAEDALUS DX (letters)")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    # VERIFIED routable through emit_mesh_pydaedalus (DX A-trail): star bipyramids (7340/9864 nt).
    specs = {"star_bipyramid_5": star_bipyramid(5),
             "star_bipyramid_6": star_bipyramid(6)}
    # DRAFT: a flat extruded letter has degree-2 vertices in the face graph, which DAEDALUS's A-trail
    # routing rejects (IndexError in set_routing_direction). Letters/flat 2D shapes need PERDIX-2D
    # (a different router) or a valid-polyhedron construction. Kept here for when that lands.
    if a.include_drafts:
        specs["letter_L"] = letter_L()
    for name, (v, fcs) in specs.items():
        p = out / f"{name}.ply"
        write_ply(p, v, fcs)
        print(f"wrote {p}  ({len(v)} verts, {len(fcs)} faces)")


if __name__ == "__main__":
    main()
