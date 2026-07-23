#!/usr/bin/env python3
"""gen_coarse.py — SYNTHESIS-SCALE coarse versions of the gallery shapes (PI 2026-06-12: 287k nt is
way too large; need meshes within real DNA-origami range — one ~7-8k-nt scaffold).

Law (lesson #230): scaffold_nt ≈ 2 × Σ(edge_bp); at turns=4 the min edge is 44 bp, so for a
scaffold ≤ p8064 (8,064 nt) we need roughly Σ(edge_bp) ≤ 4,032 → ~90 edges if uniform. Coarse = few
faces. These regenerate each shape at low resolution (n=6 cross-section, few rings) so they fit one
common scaffold (total nt ≈ 2×scaffold ≈ ≤16k). Reuses the gen_gallery_ply / gen_klein_ply builders.

Usage: gen_coarse.py [--out custom_ply]
"""
import argparse
from pathlib import Path

from gen_gallery_ply import sor, uv_sphere, torus, mobius_solid, write_ply
from gen_klein_ply import swept_tube
import math
import numpy as np

EXP = Path(__file__).resolve().parent


# Profiles kept LOW-RATIO (body radius <= ~1.8x neck) + few rings: with n=6 the hexagon edge == radius,
# so compressing the radius range AND spacing rings ~1 radius apart keeps every edge near the 44-bp
# floor -> scaffold ~= 2*Σedge_bp stays under p8064. Ring spacing tuned to the mean radius.
def c_mushroom():   # short stem + dome cap, radius 0.45..0.8 (ratio ~1.8)
    p = [(0.0, 0.45), (0.7, 0.45), (0.95, 0.8), (1.35, 0.72), (1.6, 0.45), (1.75, 0.0)]
    return sor(p, n=6)


def c_flask():
    p = [(0.0, 0.0), (0.25, 0.7), (0.7, 0.78), (1.05, 0.55), (1.35, 0.45)]
    return sor(p, n=6)


def c_bulb():
    p = [(0.0, 0.45), (0.4, 0.45), (0.75, 0.8), (1.15, 0.7), (1.5, 0.0)]
    return sor(p, n=6)


def c_vase():
    p = [(0.0, 0.6), (0.55, 0.8), (1.05, 0.58), (1.55, 0.62)]
    return sor(p, n=6)


def c_klein(n=5):   # coarser, fatter tube (radius 0.3) -> lower edge ratio, fewer rings
    C = [(0.0, 0, 0.0), (0.05, 0, 0.8), (0.15, 0, 1.6), (0.25, 0, 2.15)]
    for ang in np.linspace(math.pi, 0.0, 4):
        C.append((0.62 + 0.5 * math.cos(ang), 0, 2.25 + 0.5 * math.sin(ang)))
    C += [(1.1, 0, 1.6), (0.85, 0, 0.95)]
    R = [0.3, 0.5, 0.45, 0.32] + [0.3] * 4 + [0.3, 0.36]
    return swept_tube(C, R, n=n)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(EXP / "custom_ply"))
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    specs = {
        "coarse_sphere": uv_sphere(nlat=4, nlon=7),
        "coarse_torus": torus(nu=8, nv=4, R=2.0, r=0.55),
        "coarse_mushroom": c_mushroom(),
        "coarse_flask": c_flask(),
        "coarse_bulb": c_bulb(),
        "coarse_vase": c_vase(),
        "coarse_mobius": mobius_solid(nu=14, w=0.5, h=0.3, R=1.4),
        "coarse_klein": c_klein(),
    }
    for name, (v, f) in specs.items():
        write_ply(out / f"{name}.ply", v, f)
        # edge count + uniformity (predict scaffold ~= 2*Σedge_bp)
        E = set()
        for fc in f:
            for q in range(len(fc)):
                E.add(tuple(sorted((fc[q], fc[(q + 1) % len(fc)]))))
        ls = [math.dist(v[x], v[y]) for x, y in E]
        print(f"{name}: {len(v)}v {len(f)}f {len(E)} edges ratio {max(ls)/min(ls):.2f}")


if __name__ == "__main__":
    main()
