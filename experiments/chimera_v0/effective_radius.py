#!/usr/bin/env python3
"""AFK15-T4: Auto-detect effective radius (inner scaffold ring) of polyhedra.

For each polyhedron .top + .conf, find the scaffold nucleotides near the
splice plane and compute the most-populated radial distance from z-axis.
This is the "effective inner ring radius" that controls splice quality
via lesson #122/#125's inner-ring snap mechanism.

Once computed, predicts: pair distance ≈ |R_eff_lower - R_eff_upper|.

Usage:
    python effective_radius.py <dir1> [<dir2> ...]
    python effective_radius.py --all
"""

import argparse
import sys
from collections import Counter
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


def load_conf_pos(p):
    pos = []
    with open(p) as f:
        for i, line in enumerate(f):
            if i < 3:
                continue
            v = line.strip().split()
            if len(v) >= 3:
                pos.append([float(v[0]), float(v[1]), float(v[2])])
    return np.array(pos) * OXDNA_NM


def effective_radius(top_path, conf_path, z_window_nm=2.0):
    """Compute the effective inner-ring radius of the base of this structure.

    Method:
    1. Identify scaffold = longest strand.
    2. Find the LOWEST z extent of scaffold; define "base plane" there.
    3. For scaffold nts within z_window of base plane, compute radial dist
       from z-axis.
    4. Return the LOWER quartile of that distribution = inner ring.
       (Lower quartile because the splicer's NN-pair search picks the
       closest cross-half pair, biased toward the smallest radial dist.)
    """
    n_nt, n_strands, rows = load_top(top_path)
    pos = load_conf_pos(conf_path)
    counts = Counter(r[0] for r in rows)
    scaf_sid = max(counts.items(), key=lambda kv: kv[1])[0]
    scaf_pos = np.array([pos[i] for i, r in enumerate(rows) if r[0] == scaf_sid])

    # Center on z-axis (xy centroid → origin)
    xy_centroid = scaf_pos[:, :2].mean(axis=0)
    centered = scaf_pos.copy()
    centered[:, 0] -= xy_centroid[0]
    centered[:, 1] -= xy_centroid[1]

    z_base = centered[:, 2].min()
    near_base_mask = centered[:, 2] < (z_base + z_window_nm)
    near_base = centered[near_base_mask]
    if len(near_base) < 3:
        return None
    radii = np.sqrt(near_base[:, 0]**2 + near_base[:, 1]**2)
    inner_ring = float(np.percentile(radii, 25))
    median_ring = float(np.percentile(radii, 50))
    outer_ring = float(np.percentile(radii, 75))
    return {
        "n_scaf": len(scaf_pos),
        "n_near_base": len(near_base),
        "z_base_nm": float(z_base),
        "inner_ring_nm": inner_ring,
        "median_ring_nm": median_ring,
        "outer_ring_nm": outer_ring,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="*",
                    help="paths to chimera/polyhedron dirs containing chimera.top OR hemisphere.top")
    ap.add_argument("--all", action="store_true",
                    help="scan all polyhedra + hemis under iterations/")
    args = ap.parse_args()

    targets = []
    if args.all:
        root = Path(__file__).parent / "iterations"
        # Polyhedra source dirs
        for sub in ["pydaedalus_first_runs", "pydaedalus_cube",
                     "pydaedalus_octahedron", "pydaedalus_dodeca", "j34_singleXO"]:
            d = root / sub
            if not d.exists():
                continue
            for top in d.glob("*.cndo.top"):
                targets.append(("poly", top))
        # Hemis
        for sub in root.glob("dnaxis_hemi*"):
            if sub.is_dir() and (sub / "hemisphere.top").exists():
                targets.append(("hemi", sub / "hemisphere.top"))
    else:
        for p in args.paths:
            pp = Path(p)
            if pp.is_dir():
                for fname in ["hemisphere.top", "chimera.top"]:
                    if (pp / fname).exists():
                        targets.append(("dir", pp / fname))
                        break
            elif pp.is_file():
                targets.append(("file", pp))

    if not targets:
        sys.exit("no targets found")

    print(f"{'name':40s} {'inner':>8s} {'median':>8s} {'outer':>8s}  n_scaf")
    print("=" * 76)
    for _kind, top in sorted(targets, key=lambda t: str(t[1])):
        # Try multiple conf-file patterns
        candidates = [
            top.parent / (top.name[:-4] + ".oxdna"),   # foo.cndo.oxdna
            top.with_suffix("").with_suffix(".oxdna"), # foo.oxdna
            top.parent / "hemisphere.conf",
            top.parent / "chimera.conf",
            top.parent / "chimera.oxdna",
        ]
        conf = next((c for c in candidates if c.exists()), None)
        if conf is None:
            continue
        info = effective_radius(top, conf)
        if info is None:
            continue
        name = top.parent.name + "/" + top.stem
        print(f"{name[:40]:40s} {info['inner_ring_nm']:8.2f} "
              f"{info['median_ring_nm']:8.2f} {info['outer_ring_nm']:8.2f}  "
              f"{info['n_scaf']}")


if __name__ == "__main__":
    main()
