#!/usr/bin/env python3
"""V16b — V16 + small symmetry-breaking perturbation.

Matched-R hemi+hemi spheres (R9+R9, R10+R10, R12+R12) fail oxDNA even
after V16+V17. The hypothesis (lesson #142): perfect rotational symmetry
of two identical halves triggers oxDNA instability. V16b adds a tiny
random offset (~0.05 nm) to break the symmetry while preserving overall
geometry.
"""

import argparse
import shutil
import sys
from pathlib import Path

import numpy as np

OXDNA_NM = 0.8518


def load_conf(p):
    header = []
    rows = []
    with open(p) as f:
        for i, line in enumerate(f):
            if i < 3:
                header.append(line.rstrip("\n"))
                continue
            v = line.rstrip("\n").split()
            if len(v) >= 3:
                pos = np.array([float(v[0]), float(v[1]), float(v[2])])
                rest = " ".join(v[3:])
                rows.append([pos, rest])
    return header, rows


def write_conf(p, header, rows):
    with open(p, "w") as f:
        for h in header:
            f.write(h + "\n")
        for pos, rest in rows:
            f.write(f"{pos[0]} {pos[1]} {pos[2]} {rest}\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("chimera_dir")
    ap.add_argument("--offset-nm", type=float, default=0.05)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    d = Path(args.chimera_dir)
    conf_p = d / "chimera.conf"
    if not conf_p.exists():
        conf_p = d / "chimera.oxdna"
    header, rows = load_conf(conf_p)

    rng = np.random.default_rng(args.seed)
    # Apply small random offset to break perfect symmetry (in oxDNA units)
    offset_units = args.offset_nm / OXDNA_NM
    n = len(rows)
    perturbations = rng.normal(0, offset_units, size=(n, 3))
    for i, (pos, rest) in enumerate(rows):
        rows[i][0] = pos + perturbations[i]

    out_dir = d.parent / (d.name + "_sym_broken")
    out_dir.mkdir(exist_ok=True)
    shutil.copy(d / "chimera.top", out_dir / "chimera.top")
    write_conf(out_dir / "chimera.conf", header, rows)
    write_conf(out_dir / "chimera.oxdna", header, rows)
    print(f"Symmetry-broken {d.name}: offset {args.offset_nm} nm RMS")
    print(f"  Output: {out_dir}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
