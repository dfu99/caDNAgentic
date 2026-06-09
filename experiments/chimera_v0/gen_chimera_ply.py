#!/usr/bin/env python3
"""gen_chimera_ply.py — author CHIMERIC meshes: a DNAxiS-style curved cap fused onto a polyhedral
body, as ONE closed manifold (PI 2026-06-09: "make splices; utilize dnaxis, magicdna, polyhedral").

Why a single mesh instead of the V19 oxDNA-coordinate splicer: the V19 cap+body splices are only
MARGINAL (10-22% staple shed) because the glued seam is weak. But pyDAEDALUS wireframes are
*uniformly* 0%-shed (94 structures, lesson #226). So we realize the chimera as one routable manifold:
the lateral surface is a surface-of-revolution profile r(z) (DNAxiS idea) that is STRAIGHT over the
body (a polygonal prism — polyhedral idea) and CURVES over the cap (a dome). The cross-section is a
fixed n-gon throughout, and the vertex-angle / edge length varies smoothly from body to cap — the
MagicDNA edge-gradient vertex-angle law applied across the junction. One scaffold, one A-trail, no
seam to shed.

Each shape is a stack of n-gon rings (profile points (z, r)) closed by an apex (cap) and a center
(base) — all triangular faces, outward winding, every vertex degree >=3 (so DAEDALUS A-trail routes
it; cf. lesson #227 where flat letters failed). Output PLYs go to custom_ply/ where MeshGenerator
already scans them, so the explore queue makes + MD-validates + renders them automatically.

  domed_hex_prism    hexagonal prism body + hemispherical dome cap         (faceted body, curved top)
  domed_oct_prism    octagonal prism body + dome cap
  capsule_hex_prism  hexagonal prism with domes on BOTH ends               (curved-faceted-curved)
  cone_to_hex_tube   round-ish (12-gon) curved base flaring to a hex prism  (curved->polygonal tube)

Usage: gen_chimera_ply.py [--out custom_ply]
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


def _solid_from_profile(profile, n, close_bottom=True, close_top=True):
    """Build a closed n-gon-cross-section solid from a list of (z, radius) rings (bottom->top).
    Rings with r<=eps collapse to a single apex/center vertex. Triangular faces, outward winding."""
    eps = 1e-6
    verts = []
    rings = []          # each entry: list of vertex indices, OR a single index (apex)
    for (z, r) in profile:
        if r <= eps:
            verts.append((0.0, 0.0, z)); rings.append([len(verts) - 1])     # collapsed -> apex
        else:
            idx = []
            for k in range(n):
                a = 2 * math.pi * k / n
                verts.append((r * math.cos(a), r * math.sin(a), z)); idx.append(len(verts) - 1)
            rings.append(idx)
    faces = []
    # side faces between consecutive rings
    for lo, hi in zip(rings[:-1], rings[1:]):
        if len(lo) == n and len(hi) == n:                       # ring -> ring : quads
            for k in range(n):
                j = (k + 1) % n
                faces.append([lo[k], lo[j], hi[j]])
                faces.append([lo[k], hi[j], hi[k]])
        elif len(lo) == n and len(hi) == 1:                     # ring -> apex (top)
            for k in range(n):
                j = (k + 1) % n
                faces.append([lo[k], lo[j], hi[0]])
        elif len(lo) == 1 and len(hi) == n:                     # apex -> ring (bottom collapse)
            for k in range(n):
                j = (k + 1) % n
                faces.append([lo[0], hi[j], hi[k]])
    # explicit flat caps if the ends are full rings (use a center vertex, fan)
    if close_bottom and len(rings[0]) == n:
        z0 = verts[rings[0][0]][2]; verts.append((0.0, 0.0, z0)); c = len(verts) - 1
        for k in range(n):
            j = (k + 1) % n
            faces.append([c, rings[0][j], rings[0][k]])          # downward normal
    if close_top and len(rings[-1]) == n:
        z1 = verts[rings[-1][0]][2]; verts.append((0.0, 0.0, z1)); c = len(verts) - 1
        for k in range(n):
            j = (k + 1) % n
            faces.append([c, rings[-1][k], rings[-1][j]])        # upward normal
    return verts, faces


def domed_prism(n=6, R=1.0, body_h=1.4, dome_h=1.0, dome_rings=4):
    """Polygonal prism body (straight walls) + hemispherical dome cap (curved SoR profile)."""
    prof = [(0.0, R), (body_h, R)]                               # straight prism wall
    for k in range(1, dome_rings + 1):
        th = (math.pi / 2) * (k / dome_rings)
        prof.append((body_h + dome_h * math.sin(th), R * math.cos(th)))   # last r->0 = apex
    return _solid_from_profile(prof, n, close_bottom=True, close_top=False)


def capsule_prism(n=6, R=1.0, body_h=1.2, dome_h=0.9, dome_rings=4):
    """Prism body with domes on BOTH ends (curved - faceted - curved)."""
    prof = []
    for k in range(dome_rings, 0, -1):                          # bottom dome (apex up to rim)
        th = (math.pi / 2) * (k / dome_rings)
        prof.append((-dome_h * math.sin(th) - 0.0, R * math.cos(th)))
    prof += [(0.0, R), (body_h, R)]                            # straight wall
    for k in range(1, dome_rings + 1):                         # top dome
        th = (math.pi / 2) * (k / dome_rings)
        prof.append((body_h + dome_h * math.sin(th), R * math.cos(th)))
    return _solid_from_profile(prof, n, close_bottom=False, close_top=False)


def cone_to_poly_tube(n=12, R_lo=1.2, R_hi=0.7, h=2.2, rings=5):
    """A near-round (n=12) curved frustum flaring into a narrower prism — a curved->polygonal tube
    (the cross-section stays a 12-gon but the wall goes from curved taper to straight: the
    edge-gradient law in action). Capped flat both ends."""
    prof = []
    for i in range(rings + 1):
        t = i / rings
        # curved (cosine-eased) lower half, straight upper half -> visible curve->straight transition
        r = R_lo + (R_hi - R_lo) * (0.5 - 0.5 * math.cos(math.pi * min(2 * t, 1.0))) if t < 0.5 \
            else R_hi
        prof.append((h * t, r))
    return _solid_from_profile(prof, n, close_bottom=True, close_top=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(EXP / "custom_ply"))
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    specs = {
        "chimera_domed_hex_prism": domed_prism(n=6),
        "chimera_domed_oct_prism": domed_prism(n=8),
        "chimera_capsule_hex_prism": capsule_prism(n=6),
        "chimera_cone_to_poly_tube": cone_to_poly_tube(n=12),
    }
    for name, (v, fcs) in specs.items():
        p = out / f"{name}.ply"
        write_ply(p, v, fcs)
        print(f"wrote {p}  ({len(v)} verts, {len(fcs)} faces)")


if __name__ == "__main__":
    main()
