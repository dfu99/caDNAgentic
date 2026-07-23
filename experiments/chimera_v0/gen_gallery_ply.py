#!/usr/bin/env python3
"""gen_gallery_ply.py — a showcase gallery of DNA-origami-routable meshes (PI 2026-06-11:
"show me the power of Fable ... torus/polyhedra/spheres ... mushrooms/flasks/bulbs ... klein
bottles/mobius strips"). Each is a closed manifold authored procedurally; chimeric SoR profiles
(DNAxiS-curved) + faceted cross-sections where that helps the shape. Routed via emit_mesh_pydaedalus.

Topology notes (the intelligent part):
  - Mobius strip has a BOUNDARY and is non-orientable -> not directly routable. We build the SOLID
    half-twisted band: a rectangular-section tube around a circle whose cross-section rotates by pi
    over one loop. Its boundary is a closed ORIENTABLE surface (a twisted torus) -> routable, and it
    *looks* Mobius. The closure permutes the 4 section corners by 180deg (i -> i+2).
  - Klein bottle is non-orientable and cannot embed in R^3 without SELF-INTERSECTION; the figure-8
    immersion mesh self-intersects, so DX routing is expected to fail. We emit it anyway and report
    the obstruction honestly (the honest-engineering move, not a fake).
  - Spheres/SoR caps have a high-degree pole; fine for routing (gives a few long vertex staples that
    rebreak_staples.py can split). Tori/quad tubes are all degree-4 (cleanest).

Usage: gen_gallery_ply.py [--out custom_ply]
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


def sor(profile, n=10, close_bottom=True, close_top=True):
    """Surface of revolution: list of (z, r) rings -> n-gon cross-section closed manifold (quads +
    fan caps). r<=eps collapses to an apex. The DNAxiS-curved + faceted chimera primitive."""
    eps = 1e-6
    verts, rings = [], []
    for (z, r) in profile:
        if r <= eps:
            verts.append((0.0, 0.0, z)); rings.append([len(verts) - 1])
        else:
            idx = []
            for k in range(n):
                a = 2 * math.pi * k / n
                verts.append((r * math.cos(a), r * math.sin(a), z)); idx.append(len(verts) - 1)
            rings.append(idx)
    faces = []
    for lo, hi in zip(rings[:-1], rings[1:]):
        if len(lo) == n and len(hi) == n:
            for k in range(n):
                j = (k + 1) % n
                faces.append([lo[k], lo[j], hi[j], hi[k]])
        elif len(lo) == n and len(hi) == 1:
            for k in range(n):
                faces.append([lo[k], lo[(k + 1) % n], hi[0]])
        elif len(lo) == 1 and len(hi) == n:
            for k in range(n):
                faces.append([lo[0], hi[(k + 1) % n], hi[k]])
    if close_bottom and len(rings[0]) == n:
        verts.append((0.0, 0.0, profile[0][0])); c = len(verts) - 1
        for k in range(n):
            faces.append([c, rings[0][(k + 1) % n], rings[0][k]])
    if close_top and len(rings[-1]) == n:
        verts.append((0.0, 0.0, profile[-1][0])); c = len(verts) - 1
        for k in range(n):
            faces.append([c, rings[-1][k], rings[-1][(k + 1) % n]])
    return verts, faces


def uv_sphere(nlat=7, nlon=12, R=1.0):
    prof = [( -R * math.cos(math.pi * i / (nlat + 1)), R * math.sin(math.pi * i / (nlat + 1)))
            for i in range(nlat + 2)]   # i=0 -> bottom pole (r~0), i=nlat+1 -> top pole
    return sor(prof, n=nlon, close_bottom=False, close_top=False)


def torus(nu=18, nv=10, R=1.6, r=0.7):
    verts = []
    for i in range(nu):
        u = 2 * math.pi * i / nu
        for j in range(nv):
            v = 2 * math.pi * j / nv
            x = (R + r * math.cos(v)) * math.cos(u)
            y = (R + r * math.cos(v)) * math.sin(u)
            z = r * math.sin(v)
            verts.append((x, y, z))
    faces = []
    for i in range(nu):
        for j in range(nv):
            a = i * nv + j
            b = ((i + 1) % nu) * nv + j
            c = ((i + 1) % nu) * nv + (j + 1) % nv
            d = i * nv + (j + 1) % nv
            faces.append([a, b, c, d])
    return verts, faces


def mushroom():
    # thin stem -> flared rounded cap (dome). chimeric: curved cap + stem column.
    prof = [(0.0, 0.34)]
    prof += [(z, 0.30) for z in (0.4, 0.8, 1.1)]          # stem
    prof += [(1.25, 0.55), (1.4, 0.95), (1.6, 1.05)]       # flare to cap underside
    prof += [(1.85, 0.95), (2.05, 0.6), (2.2, 0.0)]        # rounded cap dome -> apex
    return sor(prof, n=12)


def flask():
    # round-bottom flask: round body + narrow neck.
    prof = [(0.0, 0.0), (0.15, 0.55), (0.45, 0.9), (0.8, 1.0), (1.15, 0.9), (1.4, 0.55)]
    prof += [(1.55, 0.28)] + [(z, 0.26) for z in (1.8, 2.1, 2.35)]   # neck
    return sor(prof, n=12)


def bulb():
    # light bulb: screw base cylinder + round bulb.
    prof = [(0.0, 0.30)] + [(z, 0.30) for z in (0.25, 0.5)]   # base
    prof += [(0.62, 0.45), (0.8, 0.78), (1.05, 0.95), (1.35, 0.95), (1.6, 0.72), (1.78, 0.4), (1.9, 0.0)]
    return sor(prof, n=12)


def vase():
    prof = [(0.0, 0.6), (0.3, 0.75), (0.7, 0.95), (1.1, 0.7), (1.4, 0.5), (1.7, 0.62), (2.0, 0.55)]
    return sor(prof, n=12)


def mobius_solid(nu=60, w=0.5, h=0.16, R=1.6):
    """SOLID half-twisted band: rectangular cross-section sweeping a circle, section rotating pi over
    the loop. Closed orientable boundary (twisted torus). Closure maps section corner i -> i+2."""
    # rectangle corners (centered), order around the section
    rect = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    rings = []
    verts = []
    for i in range(nu):
        u = 2 * math.pi * i / nu
        cx, cy, cz = R * math.cos(u), R * math.sin(u), 0.0
        # frame: radial (outward) and z; rotate the section by half-twist u/2
        rad = (math.cos(u), math.sin(u), 0.0)
        zax = (0.0, 0.0, 1.0)
        tw = u / 2.0
        idx = []
        for (a, b) in rect:
            # rotate (a along radial, b along z) by tw in the radial-z plane
            ar = a * math.cos(tw) - b * math.sin(tw)
            br = a * math.sin(tw) + b * math.cos(tw)
            x = cx + ar * rad[0]
            y = cy + ar * rad[1]
            z = cz + br
            verts.append((x, y, z)); idx.append(len(verts) - 1)
        rings.append(idx)
    faces = []
    for i in range(nu):
        A = rings[i]
        if i < nu - 1:
            B = rings[i + 1]; perm = [0, 1, 2, 3]
        else:
            B = rings[0]; perm = [2, 3, 0, 1]      # half-twist closure (180deg corner remap)
        for k in range(4):
            j = (k + 1) % 4
            faces.append([A[k], A[j], B[perm[j]], B[perm[k]]])
    return verts, faces


def klein_figure8(nu=40, nv=16, R=1.4):
    """Figure-8 immersion of the Klein bottle (self-intersecting in R^3 — expected to fail DX
    routing; included to demonstrate the topological obstruction honestly)."""
    verts = []
    for i in range(nu):
        u = 2 * math.pi * i / nu
        for j in range(nv):
            v = 2 * math.pi * j / nv
            cu, su = math.cos(u), math.sin(u)
            cv, sv = math.cos(v), math.sin(v)
            r = R + math.cos(u / 2) * sv - math.sin(u / 2) * math.sin(2 * v)
            x = r * cu
            y = r * su
            z = math.sin(u / 2) * sv + math.cos(u / 2) * math.sin(2 * v)
            verts.append((x, y, z))
    faces = []
    for i in range(nu):
        for j in range(nv):
            a = i * nv + j
            b = ((i + 1) % nu) * nv + j
            c = ((i + 1) % nu) * nv + (j + 1) % nv
            d = i * nv + (j + 1) % nv
            faces.append([a, b, c, d])
    return verts, faces


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(EXP / "custom_ply"))
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    specs = {
        "gallery_sphere": uv_sphere(),
        "gallery_torus": torus(),
        "gallery_mushroom": mushroom(),
        "gallery_flask": flask(),
        "gallery_bulb": bulb(),
        "gallery_vase": vase(),
        "gallery_mobius": mobius_solid(),
        "gallery_klein": klein_figure8(),
    }
    for name, (v, fcs) in specs.items():
        write_ply(out / f"{name}.ply", v, fcs)
        print(f"wrote {name}: {len(v)}v {len(fcs)}f")


if __name__ == "__main__":
    main()
