#!/usr/bin/env python3
"""gen_cone_ply.py — closed-manifold cone mesh (apex + base disk) for pyDAEDALUS mesh_daedalus
routing. A cone apex is un-routable by the smooth DNAxiS surface-of-revolution emitter (can't
close a helix bundle to a point); a faceted mesh CAN carry a real triangulated tip.

Usage: gen_cone_ply.py --height 50 --radius 13 --segments 14 --out cone_50nm.ply
"""
import argparse
import math
from pathlib import Path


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


def cone(height, radius, segments):
    """Apex at +z, base circle at z=0, base center for the cap fan. Outward winding (CCW as
    seen from outside) on both the side faces and the base cap."""
    verts = []
    ring0 = 0
    for k in range(segments):
        ang = 2 * math.pi * k / segments
        verts.append((radius * math.cos(ang), radius * math.sin(ang), 0.0))
    apex = len(verts)
    verts.append((0.0, 0.0, height))
    base_center = len(verts)
    verts.append((0.0, 0.0, 0.0))

    faces = []
    for i in range(segments):
        j = (i + 1) % segments
        faces.append([ring0 + i, ring0 + j, apex])        # side, CCW outward
        faces.append([base_center, ring0 + j, ring0 + i])  # base cap, CCW outward (facing -z)
    return verts, faces


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--height", type=float, default=50.0)
    ap.add_argument("--radius", type=float, default=13.0)
    ap.add_argument("--segments", type=int, default=14)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    verts, faces = cone(args.height, args.radius, args.segments)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    write_ply(out, verts, faces)
    print(f"wrote {out}: {len(verts)} verts, {len(faces)} faces")


if __name__ == "__main__":
    main()
