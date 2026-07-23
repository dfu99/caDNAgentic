#!/usr/bin/env python3
"""gen_composite.py — MULTI-TECHNIQUE composite shapes (PI 2026-06-14: mix techniques per surface
contour; make novel shapes too geometrically complex for a human to hand-design).

The three strategies expressed as per-region degrees of freedom on a stacked-ring shell, so a single
routable manifold can carry all three at once (contour-adaptive design):
  - FACET  (pyDAEDALUS-like): straight prism band, low n -> flat faces.
  - TWIST  (MagicDNA-like):   cross-section rotates progressively along z -> a chiral/torsioned band.
  - CURVE  (DNAxiS-like):     radius follows a smooth profile r(z) -> a rounded band.
Each ring carries (z, r, twist); n is constant so the bands connect into one mesh. This is the
foundation of the mixing system: a region map -> per-ring (r, twist) -> one structure. (Deeper step,
noted: true multi-EMITTER splicing — DNAxiS rings ⊕ pyDAEDALUS cage at the oxDNA level — is next.)

Usage: gen_composite.py [--out custom_ply]
"""
import argparse
import math
from pathlib import Path

EXP = Path(__file__).resolve().parent


def write_ply(path, verts, faces):
    with open(path, "w") as f:
        f.write("ply\nformat ascii 1.0\n")
        f.write(f"element vertex {len(verts)}\nproperty float32 x\nproperty float32 y\nproperty float32 z\n")
        f.write(f"element face {len(faces)}\nproperty list uint8 int32 vertex_indices\nend_header\n")
        for v in verts:
            f.write(f"{v[0]:.6f} {v[1]:.6f} {v[2]:.6f}\n")
        for fc in faces:
            f.write(f"{len(fc)} " + " ".join(str(i) for i in fc) + " \n")


def sor_twist(rings_spec, n=6, cap_bottom=True, cap_top=True):
    """rings_spec: list of (z, r, twist_rad). Builds an n-gon shell; consecutive rings joined by quads
    (a per-ring twist offset shears them into a chiral band). r<=eps -> apex. Polygon end caps."""
    eps = 1e-6
    verts, rings = [], []
    for (z, r, tw) in rings_spec:
        if r <= eps:
            verts.append((0.0, 0.0, z)); rings.append([len(verts) - 1])
        else:
            idx = []
            for k in range(n):
                a = 2 * math.pi * k / n + tw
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
    if cap_bottom and len(rings[0]) == n:
        faces.append(list(reversed(rings[0])))
    if cap_top and len(rings[-1]) == n:
        faces.append(list(rings[-1]))
    return verts, faces


def novel_totem(n=6):
    """A contour-mixed 'totem': faceted hex base -> MagicDNA-twisted waist -> DNAxiS-curved dome cap.
    No single classical tool makes this — it needs three techniques stacked on one axis."""
    spec = []
    spec += [(0.0, 0.70, 0.0), (0.55, 0.70, 0.0), (1.05, 0.70, 0.0)]          # FACET: straight hex prism
    base = 1.05
    for i in range(1, 5):                                                     # TWIST: rotating waist
        spec.append((base + i * 0.5, 0.60, i * (math.pi / 9)))                # +20deg per ring -> ~80deg total
    z0 = base + 4 * 0.5; tw = 4 * (math.pi / 9)
    for i in range(1, 4):                                                     # CURVE: domed cap (DNAxiS-like)
        th = (math.pi / 2) * (i / 4)
        spec.append((z0 + 0.85 * math.sin(th), 0.60 * math.cos(th), tw))
    return sor_twist(spec, n=n, cap_top=True)   # cap the small top ring (closed manifold; was open -> route-fail)


def twisted_prism(n=4, rings=8, twist_total=2 * math.pi, r=0.6, h=2.4):
    """Pure MagicDNA-style twist DOF: a square cross-section rotating a full turn along the axis -> a
    chiral DNA rod (a 'drill'). Demonstrates torsion in isolation."""
    spec = [(i * h / (rings - 1), r, twist_total * i / (rings - 1)) for i in range(rings)]
    return sor_twist(spec, n=n)


def helix_ramp(n=6, rings=14, R=1.3, r=0.4, turns=1.25):
    """A toroidal tube whose centerline spirals up (a helical/螺旋 ramp) — a coil, the curving+twisting
    combination as a single sweep. Novel: a closed helical-ramp shell."""
    verts, ringidx = [], []
    for i in range(rings):
        t = i / (rings - 1)
        ang = 2 * math.pi * turns * t
        cx, cy, cz = R * math.cos(ang), R * math.sin(ang), 1.8 * t
        # local frame: tangent in xy + climb; place an n-gon facing along the tube
        tang = (-math.sin(ang), math.cos(ang), 1.8 / (2 * math.pi * turns * R) if turns else 0)
        tn = math.sqrt(sum(c * c for c in tang)); tang = tuple(c / tn for c in tang)
        # basis perpendicular to tangent
        up = (0, 0, 1)
        w = (tang[1] * up[2] - tang[2] * up[1], tang[2] * up[0] - tang[0] * up[2], tang[0] * up[1] - tang[1] * up[0])
        wn = math.sqrt(sum(c * c for c in w)) or 1; w = tuple(c / wn for c in w)
        u = (w[1] * tang[2] - w[2] * tang[1], w[2] * tang[0] - w[0] * tang[2], w[0] * tang[1] - w[1] * tang[0])
        idx = []
        for k in range(n):
            a = 2 * math.pi * k / n
            off = tuple(r * math.cos(a) * u[d] + r * math.sin(a) * w[d] for d in range(3))
            verts.append((cx + off[0], cy + off[1], cz + off[2])); idx.append(len(verts) - 1)
        ringidx.append(idx)
    faces = []
    for lo, hi in zip(ringidx[:-1], ringidx[1:]):
        for k in range(n):
            j = (k + 1) % n
            faces.append([lo[k], lo[j], hi[j], hi[k]])
    faces.append(list(reversed(ringidx[0]))); faces.append(list(ringidx[-1]))
    return verts, faces


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(EXP / "custom_ply"))
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    specs = {
        "composite_totem": novel_totem(),
        "composite_twisted_prism": twisted_prism(),
        "composite_helix_ramp": helix_ramp(),
    }
    for name, (v, f) in specs.items():
        write_ply(out / f"{name}.ply", v, f)
        print(f"wrote {name}: {len(v)}v {len(f)}f")


if __name__ == "__main__":
    main()
