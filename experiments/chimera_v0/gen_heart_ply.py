#!/usr/bin/env python3
"""gen_heart_ply.py — author a closed 2-manifold HEART prism .ply for the mesh_daedalus strategy.

The pyDAEDALUS router wants a watertight triangular mesh with consistent (outward) winding.
We take the classic parametric heart silhouette, sample N boundary points, and extrude it in z
into a low prism. Caps are triangulated as a centroid fan (topological disk -> manifold); side
walls are two triangles per edge. Front cap CCW, back cap CW so all normals point outward.

Usage: gen_heart_ply.py [--out custom_ply] [--n 16] [--width-nm 50] [--depth-frac 0.35]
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


def heart_outline(n):
    """N points ARC-LENGTH-uniform around the classic heart curve, CCW. Uniform edges keep the
    shortest edge close to the mean, so pyDAEDALUS's min-edge rule doesn't blow the mesh up."""
    m = 2000
    dense = []
    for k in range(m):
        t = 2 * math.pi * k / m
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        dense.append((x, y))
    cum = [0.0]
    for k in range(1, m + 1):
        a = dense[k - 1]; b = dense[k % m]
        cum.append(cum[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    total = cum[-1]
    pts = []
    for i in range(n):
        target = total * i / n
        k = 0
        while cum[k + 1] < target:
            k += 1
        f = (target - cum[k]) / max(cum[k + 1] - cum[k], 1e-9)
        a = dense[k]; b = dense[(k + 1) % m]
        pts.append((a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1])))
    return pts


def _area2(poly):
    s = 0.0
    for i in range(len(poly)):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % len(poly)]
        s += x1 * y2 - x2 * y1
    return s


def _in_tri(p, a, b, c):
    def sign(u, v, w):
        return (u[0] - w[0]) * (v[1] - w[1]) - (v[0] - w[0]) * (u[1] - w[1])
    d1, d2, d3 = sign(p, a, b), sign(p, b, c), sign(p, c, a)
    neg = (d1 < 0) or (d2 < 0) or (d3 < 0)
    pos = (d1 > 0) or (d2 > 0) or (d3 > 0)
    return not (neg and pos)


def ear_clip(poly):
    """Ear-clipping triangulation of a simple polygon (CCW). Returns index triangles."""
    idx = list(range(len(poly)))
    if _area2(poly) < 0:            # ensure CCW
        idx.reverse()
    tris = []
    guard = 0
    while len(idx) > 3 and guard < 10000:
        guard += 1
        clipped = False
        for k in range(len(idx)):
            i0, i1, i2 = idx[(k - 1) % len(idx)], idx[k], idx[(k + 1) % len(idx)]
            a, b, c = poly[i0], poly[i1], poly[i2]
            cross = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
            if cross <= 0:          # reflex or collinear
                continue
            if any(_in_tri(poly[m], a, b, c) for m in idx if m not in (i0, i1, i2)):
                continue
            tris.append((i0, i1, i2))
            idx.pop(k)
            clipped = True
            break
        if not clipped:
            break
    if len(idx) == 3:
        tris.append((idx[0], idx[1], idx[2]))
    return tris


def build(n=16, width_nm=50.0, depth_frac=0.35):
    poly = heart_outline(n)
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    span_x = max(xs) - min(xs)
    scale = width_nm / span_x               # normalize so widest point == width_nm
    cx = 0.5 * (max(xs) + min(xs))
    cy = 0.5 * (max(ys) + min(ys))
    poly = [((x - cx) * scale, (y - cy) * scale) for (x, y) in poly]
    depth = depth_frac * width_nm
    zf, zb = depth / 2, -depth / 2

    verts = [(x, y, zf) for (x, y) in poly]          # front 0 .. n-1
    verts += [(x, y, zb) for (x, y) in poly]         # back  n .. 2n-1

    cap = ear_clip(poly)                             # CCW index triangles of the cap
    faces = []
    for (a, b, c) in cap:
        faces.append([a, b, c])                      # front cap, +z outward
        faces.append([n + c, n + b, n + a])          # back cap, -z outward (reversed)
    for i in range(n):
        j = (i + 1) % n
        faces.append([i, j, n + j])                  # side wall, outward winding
        faces.append([i, n + j, n + i])
    return verts, faces


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="custom_ply")
    ap.add_argument("--n", type=int, default=16)
    ap.add_argument("--width-nm", type=float, default=50.0)
    ap.add_argument("--depth-frac", type=float, default=0.35)
    a = ap.parse_args()
    outdir = EXP / a.out
    outdir.mkdir(parents=True, exist_ok=True)
    verts, faces = build(a.n, a.width_nm, a.depth_frac)
    path = outdir / "heart.ply"
    write_ply(path, verts, faces)
    print(f"wrote {path}  ({len(verts)} verts, {len(faces)} faces, width={a.width_nm}nm)")


if __name__ == "__main__":
    main()
