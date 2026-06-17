#!/usr/bin/env python3
"""bend_oxdna.py — curve a straight DNA bundle along an arc (MagicDNA bend).

Takes a STRAIGHT multi-helix bundle/tube emitted by DNAxiS (rings stacked along
+z, scaffold + staple crossovers already routed) and bends its centerline into a
circular arc — exactly how MagicDNA / Dietz-Douglas-Shih curve a helix bundle:
keep the cross-section rigid, sweep the helix axis along a curved path. The
topology (.top: strands, 3'/5' neighbours, every crossover) is untouched; only
the 3D coordinates and the per-nucleotide a1/a3 orientation frames are rotated.

The bend is a height-dependent rotation about y: a nucleotide at axial height z
maps to arc angle phi = (z - z0)/R_arc, its cross-section offset px (toward/away
from the centre of curvature) lands at radius (R_arc - px). Inner wall compresses,
outer wall stretches — oxDNA minimisation on the pod relaxes that strain; whether
staples hold (<=10% shed) is the test.

Usage:
  bend_oxdna.py --top straight.top --conf straight.oxdna --bend-deg 90 \
                --out-top chimera.top --out-conf chimera.oxdna
"""
import argparse
import math
from pathlib import Path

import numpy as np

NM_TO_OXDNA = 1.0 / 0.8518


def read_conf(path):
    lines = Path(path).read_text().splitlines()
    t_line, b_line, e_line = lines[0], lines[1], lines[2]
    box = [float(x) for x in b_line.split()[2:5]]
    rows = []
    for ln in lines[3:]:
        if ln.strip():
            rows.append([float(x) for x in ln.split()])
    return t_line, box, np.array(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--top", required=True)
    ap.add_argument("--conf", required=True)
    ap.add_argument("--bend-deg", type=float, default=90.0,
                    help="total bend angle over the bundle length (degrees)")
    ap.add_argument("--axis", choices=["z", "y", "x"], default="z",
                    help="straight bundle's long axis (DNAxiS stacks along z)")
    ap.add_argument("--out-top", required=True)
    ap.add_argument("--out-conf", required=True)
    args = ap.parse_args()

    t_line, box, rows = read_conf(args.conf)
    pos = rows[:, 0:3].copy()
    a1 = rows[:, 3:6].copy()
    a3 = rows[:, 6:9].copy()

    # order axes so the long (stacking) axis is index 2 ("z"), bend toward +x (index 0)
    axmap = {"z": (0, 1, 2), "y": (0, 2, 1), "x": (2, 1, 0)}[args.axis]
    P = pos[:, axmap]
    A1 = a1[:, axmap]
    A3 = a3[:, axmap]

    z = P[:, 2]
    z0, z1 = float(z.min()), float(z.max())
    L = z1 - z0                      # bundle length in oxDNA units
    theta = math.radians(args.bend_deg)
    if theta < 1e-6 or L < 1e-6:
        R_arc = 1e9
    else:
        R_arc = L / theta            # arc radius so the full length sweeps bend-deg
    # centre the cross-section on the bundle axis (mean x,y) so px is offset-from-axis
    cx, cy = float(P[:, 0].mean()), float(P[:, 1].mean())

    out = np.zeros_like(P)
    oA1 = np.zeros_like(A1)
    oA3 = np.zeros_like(A3)
    for i in range(P.shape[0]):
        px = P[i, 0] - cx
        py = P[i, 1] - cy
        phi = (P[i, 2] - z0) / R_arc
        c, s = math.cos(phi), math.sin(phi)
        # centreline + rigid cross-section (rotation about y by phi)
        rad = R_arc - px
        out[i, 0] = R_arc - rad * c
        out[i, 1] = py
        out[i, 2] = rad * s
        # rotate orientation frames by the same R_y(phi)
        for src, dst in ((A1, oA1), (A3, oA3)):
            vx, vy, vz = src[i]
            dst[i, 0] = vx * c + vz * s
            dst[i, 1] = vy
            dst[i, 2] = -vx * s + vz * c

    # undo the axis permutation
    inv = np.argsort(axmap)
    new_pos = out[:, inv]
    new_a1 = oA1[:, inv]
    new_a3 = oA3[:, inv]

    # recentre and size the box to fit
    new_pos -= new_pos.mean(axis=0)
    span = float(np.max(np.abs(new_pos)) * 2 + 20 * NM_TO_OXDNA)
    box_s = max(span, max(box))

    rows[:, 0:3] = new_pos
    rows[:, 3:6] = new_a1
    rows[:, 6:9] = new_a3

    lines = [t_line, f"b = {box_s:.6f} {box_s:.6f} {box_s:.6f}", "E = 0.0 0.0 0.0"]
    for r in rows:
        lines.append(" ".join(f"{v:.6f}" for v in r))
    Path(args.out_conf).write_text("\n".join(lines) + "\n")
    # topology copies through unchanged (the whole point: crossovers preserved)
    Path(args.out_top).write_text(Path(args.top).read_text())

    print(f"bent {P.shape[0]} nt by {args.bend_deg} deg; L={L*0.8518:.1f}nm "
          f"R_arc={R_arc*0.8518:.1f}nm; box={box_s:.1f}")


if __name__ == "__main__":
    main()
