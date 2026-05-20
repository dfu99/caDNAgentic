#!/usr/bin/env python3
"""Rotate an oxDNA structure around the Z-axis by theta degrees.

Pre-processor for the V19 splice pipeline. Rotates positions AND backbone
direction vectors. The .top file is copied unchanged (topology is invariant
under rigid rotation).
"""

import argparse
import math
import shutil
import sys
from pathlib import Path


def rotate_xy(x, y, c, s):
    return c * x - s * y, s * x + c * y


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in-oxdna", required=True)
    ap.add_argument("--in-top", required=True)
    ap.add_argument("--out-oxdna", required=True)
    ap.add_argument("--out-top", required=True)
    ap.add_argument("--theta-deg", type=float, required=True,
                     help="Rotation around Z in degrees (CCW from +x to +y)")
    args = ap.parse_args()

    theta = math.radians(args.theta_deg)
    c, s = math.cos(theta), math.sin(theta)

    in_oxdna = Path(args.in_oxdna)
    out_oxdna = Path(args.out_oxdna)
    out_oxdna.parent.mkdir(parents=True, exist_ok=True)

    with open(in_oxdna) as fin, open(out_oxdna, "w") as fout:
        # 3 header lines copied as-is
        for _ in range(3):
            fout.write(fin.readline())
        # Body: rotate (x, y) of position and (bx, by) of backbone direction
        n = 0
        for ln in fin:
            parts = ln.split()
            if len(parts) < 15:
                fout.write(ln)
                continue
            vals = [float(p) for p in parts]
            # vals[0:3] = position (x, y, z)
            # vals[3:6] = backbone direction
            # vals[6:9] = base direction (already perpendicular)
            # vals[9:12] = velocity (rotate if nonzero)
            # vals[12:15] = angular velocity
            px, py = rotate_xy(vals[0], vals[1], c, s)
            bx, by = rotate_xy(vals[3], vals[4], c, s)
            xx, xy_ = rotate_xy(vals[6], vals[7], c, s)
            vx, vy = rotate_xy(vals[9], vals[10], c, s)
            ax, ay = rotate_xy(vals[12], vals[13], c, s)
            vals[0], vals[1] = px, py
            vals[3], vals[4] = bx, by
            vals[6], vals[7] = xx, xy_
            vals[9], vals[10] = vx, vy
            vals[12], vals[13] = ax, ay
            fout.write(" ".join(f"{v:.6f}" for v in vals) + "\n")
            n += 1

    shutil.copy(args.in_top, args.out_top)
    print(f"Rotated {n} nucleotides by {args.theta_deg}° around Z")
    print(f"  → {out_oxdna}")
    print(f"  → {args.out_top}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
