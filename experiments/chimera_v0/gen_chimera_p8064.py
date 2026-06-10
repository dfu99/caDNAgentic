#!/usr/bin/env python3
"""gen_chimera_p8064.py — chimeric splices engineered to fit a p8064 scaffold with <60 nt staples
(PI 2026-06-09, informed by Benson et al. ACS Nano 2019 oxDNA-refinement + DX-wireframe scaling).

Diagnosis of why chimera_domed_hex_prism needed a 16,764-nt scaffold + had 81-nt staples:
  (1) EDGE NON-UNIFORMITY (ratio 4.5x): pyDAEDALUS pins the SHORTEST edge to min_edge (44 bp at
      turns=4) and scales the rest, so a 4.5x-longer edge becomes ~200 bp -> scaffold = Σ edge_bp
      balloons, and long edges -> long staples.
  (2) HIGH VERTEX DEGREE: the dome apex / fan-cap centers are degree-6. Staples wrap a vertex, so a
      degree-d vertex makes a ~d-edge staple. Measured: octahedron/cuboctahedron (deg 4) -> staples
      {44,54} all <60; icosahedron (deg 5, uniform edges) -> still has 81-nt staples.

Fix for BOTH p8064 and <60 nt: a LOW-DEGREE, UNIFORM-EDGE chimera. A hexagonal "vase":
  - hexagon rings stacked along z with a CURVED radius profile r(z) (the DNAxiS surface-of-revolution
    idea -> the "curved" half of the chimera),
  - QUAD side faces (no fan/triangulation -> vertices stay degree<=4, like a cube's squares; pyDAEDALUS
    routes quad faces fine -- cube/dodecahedron do),
  - POLYGONAL hexagon end-caps (one n-gon face each, NO center vertex -> no high-degree apex).
For n=6, hexagon radius == edge length, so perimeter edges == cap radial spans; choosing ring spacing
≈ that edge keeps ALL edges within a tight band -> min_edge=44 makes every edge ~44 bp -> short
uniform staples and a scaffold = (#edges)*44 that we size to <=8064 by choosing the ring count.

Usage: gen_chimera_p8064.py [--out custom_ply]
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


def hex_vase(profile, n=6):
    """Rings (z, r) -> quad-sided n-gon vase with polygonal end caps. Low vertex degree (<=4),
    no triangulated diagonals. profile is bottom->top; first/last become the cap polygons."""
    verts, rings = [], []
    for (z, r) in profile:
        idx = []
        for k in range(n):
            a = 2 * math.pi * k / n
            verts.append((r * math.cos(a), r * math.sin(a), z)); idx.append(len(verts) - 1)
        rings.append(idx)
    faces = []
    # quad side faces (outward winding)
    for lo, hi in zip(rings[:-1], rings[1:]):
        for k in range(n):
            j = (k + 1) % n
            faces.append([lo[k], lo[j], hi[j], hi[k]])
    # polygonal end caps: bottom (downward) and top (upward)
    faces.append(list(reversed(rings[0])))     # bottom n-gon, normal -z
    faces.append(list(rings[-1]))              # top n-gon, normal +z
    return verts, faces


def dome_profile(a=1.0, body_rings=4, dome_rings=3):
    """Edge-length ~a everywhere: hexagon radius R=a (n=6), ring spacing a for the straight body,
    then a quarter-circle dome of radius a over the last rings (curved cap that necks in)."""
    R = a / (2 * math.sin(math.pi / 6))         # = a for n=6
    prof = [(i * a, R) for i in range(body_rings)]   # straight hexagonal body, spacing a
    z0 = (body_rings - 1) * a
    for k in range(1, dome_rings + 1):               # dome: r shrinks on a quarter circle, keeps top face
        th = (math.pi / 2) * (k / (dome_rings + 1))  # stop before the pole -> top stays an n-gon (no apex)
        prof.append((z0 + a * math.sin(th), R * math.cos(th)))
    return prof


def vase_profile(a=1.0, rings=8):
    """A smooth single-curve vase (cosine bulge) — curved wall, faceted hex cross-section."""
    R = a
    prof = []
    for i in range(rings):
        t = i / (rings - 1)
        r = R * (0.62 + 0.38 * math.sin(math.pi * t))   # bulge in the middle
        prof.append((i * a, r))
    return prof


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(EXP / "custom_ply"))
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    specs = {
        "chimera_hexvase_dome_s": hex_vase(dome_profile(body_rings=3, dome_rings=3)),
        "chimera_hexvase_dome_m": hex_vase(dome_profile(body_rings=6, dome_rings=4)),
        "chimera_hexvase_bulge":  hex_vase(vase_profile(rings=8)),
    }
    for name, (v, fcs) in specs.items():
        write_ply(out / f"{name}.ply", v, fcs)
        # report edge uniformity (the predictor of scaffold + staple length)
        E = set()
        for f in fcs:
            for q in range(len(f)):
                E.add(tuple(sorted((f[q], f[(q + 1) % len(f)]))))
        ls = [math.dist(v[x], v[y]) for x, y in E]
        deg = {}
        for f in fcs:
            for x in f:
                deg[x] = deg.get(x, 0) + 1
        print(f"{name}: {len(v)}v {len(fcs)}f {len(E)} edges; edge ratio {max(ls)/min(ls):.2f}; "
              f"max vertex degree {max(deg.values())}")


if __name__ == "__main__":
    main()
