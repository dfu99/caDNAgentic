#!/usr/bin/env python3
"""gen_klein_ply.py — a Klein-bottle-RESEMBLING closed manifold (PI 2026-06-12: "cheat — make the
outside part, skip the self-intersection; a resembling surface render is impressive enough").

A true Klein bottle is non-orientable and self-intersects in R^3 (lesson #231) -> not DX-routable.
The cheat: sweep a TUBE (circular cross-section, varying radius) along the Klein silhouette centerline
— bulb body, neck rising, arcing over the top, coming back down alongside the bulb to a flared mouth —
and CAP both ends. The neck approaches the body but never passes through, so it's a clean closed
orientable genus-0 surface that *looks* like a Klein bottle and routes through pyDAEDALUS.

Usage: gen_klein_ply.py [--out custom_ply] [--n 10]
"""
import argparse
import math
from pathlib import Path

import numpy as np

EXP = Path(__file__).resolve().parent


def _norm(v):
    v = np.array(v, float); n = np.linalg.norm(v)
    return v / n if n > 1e-9 else v


def swept_tube(C, R, n=10):
    """Sweep an n-gon circle (radius R[i]) along centerline C[i]; quads between rings, fan caps.
    Circle plane is perpendicular to the local tangent (frame uses the world y-axis as reference)."""
    C = [np.array(p, float) for p in C]
    verts, rings = [], []
    for i, (P, r) in enumerate(zip(C, R)):
        T = C[1] - C[0] if i == 0 else (C[-1] - C[-2] if i == len(C) - 1 else C[i + 1] - C[i - 1])
        T = _norm(T); w = _norm(np.cross(T, [0, 1, 0])); u = _norm(np.cross(w, T))
        idx = []
        for k in range(n):
            a = 2 * math.pi * k / n
            verts.append(tuple(P + r * math.cos(a) * u + r * math.sin(a) * w)); idx.append(len(verts) - 1)
        rings.append(idx)
    faces = []
    for lo, hi in zip(rings[:-1], rings[1:]):
        for k in range(n):
            j = (k + 1) % n
            faces.append([lo[k], lo[j], hi[j], hi[k]])
    verts.append(tuple(np.mean([verts[i] for i in rings[0]], axis=0))); c0 = len(verts) - 1
    for k in range(n):
        faces.append([c0, rings[0][(k + 1) % n], rings[0][k]])
    verts.append(tuple(np.mean([verts[i] for i in rings[-1]], axis=0))); c1 = len(verts) - 1
    for k in range(n):
        faces.append([c1, rings[-1][k], rings[-1][(k + 1) % n]])
    return verts, faces


def klein_resembling(n=10):
    C = [(0.0, 0, 0.0), (0.0, 0, 0.35), (0.02, 0, 0.75), (0.05, 0, 1.15), (0.09, 0, 1.55),
         (0.14, 0, 1.95), (0.2, 0, 2.25)]
    for ang in np.linspace(math.pi, -0.2, 7):          # neck arcs over the top, to the right
        C.append((0.62 + 0.46 * math.cos(ang), 0, 2.3 + 0.46 * math.sin(ang)))
    C += [(1.06, 0, 1.95), (1.0, 0, 1.55), (0.88, 0, 1.18), (0.72, 0, 0.9), (0.55, 0, 0.72)]
    R = [0.18, 0.55, 0.66, 0.62, 0.42, 0.26, 0.22] + [0.2] * 7 + [0.2, 0.21, 0.24, 0.3, 0.4]
    return swept_tube(C, R, n=n)


def write_ply(path, verts, faces):
    with open(path, "w") as f:
        f.write("ply\nformat ascii 1.0\n")
        f.write(f"element vertex {len(verts)}\nproperty float32 x\nproperty float32 y\nproperty float32 z\n")
        f.write(f"element face {len(faces)}\nproperty list uint8 int32 vertex_indices\nend_header\n")
        for v in verts:
            f.write(f"{v[0]:.6f} {v[1]:.6f} {v[2]:.6f}\n")
        for fc in faces:
            f.write(f"{len(fc)} " + " ".join(str(i) for i in fc) + " \n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(EXP / "custom_ply"))
    ap.add_argument("--n", type=int, default=10)
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    v, f = klein_resembling(n=a.n)
    write_ply(out / "gallery_klein_resembling.ply", v, f)
    print(f"wrote gallery_klein_resembling: {len(v)}v {len(f)}f")


if __name__ == "__main__":
    main()
