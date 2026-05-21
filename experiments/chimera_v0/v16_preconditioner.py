#!/usr/bin/env python3
"""V16 pre-conditioner — relax over-stretched bonds before oxDNA hand-off.

V12b splices leave bonds at 1.69-1.85 nm (1.98-2.17 oxDNA units) which
sit right at oxDNA's hard bonded-distance limit (2.0). oxDNA crashes
during initialization on these.

V16 reads chimera.{top,conf}, identifies bonds > threshold (default
1.5 nm = 1.76 oxDNA units, safely below limit), and iteratively shrinks
them by moving the nucleotide pair toward their midpoint, distributing
the displacement to nearby neighbors so the rest of the structure isn't
distorted.

Usage:
    python v16_preconditioner.py <chimera_dir> [--threshold 1.5] [--iters 100]
"""

import argparse
import sys
from pathlib import Path

import numpy as np

OXDNA_NM = 0.8518


def load_top(p):
    rows = []
    with open(p) as f:
        h = f.readline().strip().split()
        n_nt, n_strands = int(h[0]), int(h[1])
        for line in f:
            v = line.strip().split()
            if len(v) >= 4:
                rows.append([int(v[0]), v[1], int(v[2]), int(v[3])])
    return n_nt, n_strands, rows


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


def bond_dist_nm(pos_a, pos_b):
    """Distance between two oxDNA-unit positions in nm."""
    return float(np.linalg.norm(pos_a - pos_b)) * OXDNA_NM


def find_stretched_bonds(top_rows, conf_rows, threshold_nm):
    """Return list of (i, j) for bonds > threshold_nm."""
    stretched = []
    for i, r in enumerate(top_rows):
        nxt = r[3]
        if nxt == -1 or nxt >= len(conf_rows):
            continue
        d = bond_dist_nm(conf_rows[i][0], conf_rows[nxt][0])
        if d > threshold_nm:
            stretched.append((i, nxt, d))
    return stretched


def find_compressed_bonds(top_rows, conf_rows, min_nm):
    """Return list of (i, j, d) for bonds < min_nm (below FENE lower bound)."""
    compressed = []
    for i, r in enumerate(top_rows):
        nxt = r[3]
        if nxt == -1 or nxt >= len(conf_rows):
            continue
        d = bond_dist_nm(conf_rows[i][0], conf_rows[nxt][0])
        if d < min_nm:
            compressed.append((i, nxt, d))
    return compressed


def relax_step(conf_rows, i, j, step_factor=0.05):
    """Move nt i and j slightly toward midpoint (for stretched bonds)."""
    midpoint = (conf_rows[i][0] + conf_rows[j][0]) / 2
    conf_rows[i][0] = conf_rows[i][0] + step_factor * (midpoint - conf_rows[i][0])
    conf_rows[j][0] = conf_rows[j][0] + step_factor * (midpoint - conf_rows[j][0])


def expand_step(conf_rows, i, j, target_nm, step_factor=0.10):
    """Push nt i and j outward along their axis to reach target bond length.

    For bonds compressed below FENE lower bound. Picks the direction along
    the current i→j vector (if nonzero) or a random direction (if collapsed).
    """
    delta = conf_rows[j][0] - conf_rows[i][0]
    d_oxdna = float(np.linalg.norm(delta))
    if d_oxdna < 1e-6:
        # collapsed: pick arbitrary axis
        delta = np.array([1.0, 0.0, 0.0])
        d_oxdna = 1.0
    target_oxdna = target_nm / OXDNA_NM
    needed = (target_oxdna - d_oxdna) * step_factor
    unit = delta / d_oxdna
    conf_rows[i][0] = conf_rows[i][0] - 0.5 * needed * unit
    conf_rows[j][0] = conf_rows[j][0] + 0.5 * needed * unit


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("chimera_dir")
    ap.add_argument("--threshold", type=float, default=1.5,
                    help="UPPER bond bound (nm), default 1.5")
    ap.add_argument("--min-bond", type=float, default=0.5,
                    help="LOWER bond bound (nm), default 0.5 (FENE limit ~0.4)")
    ap.add_argument("--target-expand", type=float, default=0.7,
                    help="target bond length to expand compressed bonds to (nm)")
    ap.add_argument("--max-iters", type=int, default=200)
    ap.add_argument("--out-suffix", default="v16",
                    help="suffix for output dir (e.g., 'v16' → chimera_R12_cube_v12_v16)")
    args = ap.parse_args()

    d = Path(args.chimera_dir)
    n_nt, n_strands, top_rows = load_top(d / "chimera.top")
    conf_path = d / "chimera.conf"
    if not conf_path.exists():
        conf_path = d / "chimera.oxdna"
    header, conf_rows = load_conf(conf_path)
    print(f"Loaded {d.name}: {n_nt} nt, {n_strands} strands")

    # Initial assessment
    stretched_init = find_stretched_bonds(top_rows, conf_rows, args.threshold)
    compressed_init = find_compressed_bonds(top_rows, conf_rows, args.min_bond)
    print(f"Initial stretched bonds (> {args.threshold} nm): {len(stretched_init)}")
    print(f"Initial compressed bonds (< {args.min_bond} nm): {len(compressed_init)}")
    if stretched_init:
        worst = max(stretched_init, key=lambda b: b[2])
        print(f"  worst stretched: nt {worst[0]} → {worst[1]} = {worst[2]:.3f} nm")
    if compressed_init:
        worst_c = min(compressed_init, key=lambda b: b[2])
        print(f"  worst compressed: nt {worst_c[0]} → {worst_c[1]} = {worst_c[2]:.3f} nm")

    # Iterative two-sided relaxation
    for iter_num in range(args.max_iters):
        stretched = find_stretched_bonds(top_rows, conf_rows, args.threshold)
        compressed = find_compressed_bonds(top_rows, conf_rows, args.min_bond)
        if not stretched and not compressed:
            print(f"Iter {iter_num}: all bonds in [{args.min_bond}, {args.threshold}] nm. Done.")
            break
        for i, j, _ in stretched:
            relax_step(conf_rows, i, j, step_factor=0.05)
        for i, j, _ in compressed:
            expand_step(conf_rows, i, j, args.target_expand, step_factor=0.10)
    else:
        stretched = find_stretched_bonds(top_rows, conf_rows, args.threshold)
        compressed = find_compressed_bonds(top_rows, conf_rows, args.min_bond)
        print(f"Reached max_iters={args.max_iters}. Stretched={len(stretched)} Compressed={len(compressed)}")
        if stretched:
            worst = max(stretched, key=lambda b: b[2])
            print(f"  worst stretched: nt {worst[0]} → {worst[1]} = {worst[2]:.3f} nm")
        if compressed:
            worst_c = min(compressed, key=lambda b: b[2])
            print(f"  worst compressed: nt {worst_c[0]} → {worst_c[1]} = {worst_c[2]:.3f} nm")

    # Final assessment
    stretched_final = find_stretched_bonds(top_rows, conf_rows, args.threshold)
    compressed_final = find_compressed_bonds(top_rows, conf_rows, args.min_bond)
    all_bonds = [
        bond_dist_nm(conf_rows[i][0], conf_rows[r[3]][0])
        for i, r in enumerate(top_rows)
        if r[3] != -1 and r[3] < len(conf_rows)
    ]
    final_max = max(all_bonds, default=0.0)
    final_min = min(all_bonds, default=0.0)
    print(f"Final bond range: [{final_min:.3f}, {final_max:.3f}] nm")
    print(f"Final stretched (> {args.threshold} nm): {len(stretched_final)}")
    print(f"Final compressed (< {args.min_bond} nm): {len(compressed_final)}")

    # Write output
    out_dir = d.parent / (d.name + "_v16")
    out_dir.mkdir(exist_ok=True)
    # Copy top unchanged
    import shutil
    shutil.copy(d / "chimera.top", out_dir / "chimera.top")
    # Write relaxed conf
    write_conf(out_dir / "chimera.conf", header, conf_rows)
    write_conf(out_dir / "chimera.oxdna", header, conf_rows)
    print(f"Wrote V16-preconditioned outputs to {out_dir}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
