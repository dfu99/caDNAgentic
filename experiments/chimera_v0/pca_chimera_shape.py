#!/usr/bin/env python3
"""PCA shape analysis on TRUE-chimera structures.

Decomposes the nucleotide point cloud into principal components. For
each half (hemi vs poly) separately, computes:
  - bounding-axis lengths (PC1/PC2/PC3 extents)
  - flatness ratio (PC3 / PC1)
  - planarity RMS

Goal: prove the spliced chimera retains BOTH halves' geometric identity
(hemi half = spherical, poly half = faceted). The TRUE-chimera leader
chimera_R12_cube_v12 is the primary case.

Per project README PCA reference:
  PC1 = length; PC2 = cross-section; PC3 = thickness
  Flat sheet ~0.058, L-shape ~0.11, tube ~0.5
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
            if i < 3: continue
            v = line.strip().split()
            if len(v) >= 3:
                pos.append([float(v[0]), float(v[1]), float(v[2])])
    return np.array(pos) * OXDNA_NM


def pca_metrics(points):
    """Center, run PCA, return extents and flatness."""
    centered = points - points.mean(axis=0)
    _, S, Vt = np.linalg.svd(centered, full_matrices=False)
    proj = centered @ Vt.T
    extents = proj.max(axis=0) - proj.min(axis=0)
    pc1, pc2, pc3 = extents
    flatness = pc3 / pc1 if pc1 > 0 else 0.0
    # Planarity RMS: RMS distance of points from PC1/PC2 plane
    planarity = float(np.sqrt(np.mean(proj[:, 2]**2)))
    return {
        "extents_nm": [float(pc1), float(pc2), float(pc3)],
        "flatness": float(flatness),
        "planarity_rms_nm": planarity,
        "singular_values": [float(s) for s in S],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("chimera_dir")
    ap.add_argument("--z-split", type=float, default=0.0)
    args = ap.parse_args()

    d = Path(args.chimera_dir)
    n_nt, n_strands, rows = load_top(d / "chimera.top")
    conf = d / "chimera.conf"
    if not conf.exists():
        conf = d / "chimera.oxdna"
    pos = load_conf_pos(conf)
    pos_c = pos - pos.mean(axis=0)

    # Split into halves
    lower = pos_c[pos_c[:, 2] < args.z_split]
    upper = pos_c[pos_c[:, 2] >= args.z_split]

    print(f"\n=== PCA shape analysis: {d.name} ===\n")
    print(f"Total: {n_nt} nt, {n_strands} strands\n")

    print("FULL STRUCTURE:")
    full = pca_metrics(pos_c)
    print(f"  extents (nm): {full['extents_nm'][0]:.2f} x {full['extents_nm'][1]:.2f} x {full['extents_nm'][2]:.2f}")
    print(f"  flatness:     {full['flatness']:.3f}")
    print(f"  planarity RMS: {full['planarity_rms_nm']:.2f} nm")

    print(f"\nLOWER HALF ({len(lower)} nt):")
    lower_m = pca_metrics(lower)
    print(f"  extents (nm): {lower_m['extents_nm'][0]:.2f} x {lower_m['extents_nm'][1]:.2f} x {lower_m['extents_nm'][2]:.2f}")
    print(f"  flatness:     {lower_m['flatness']:.3f}")
    print(f"  planarity RMS: {lower_m['planarity_rms_nm']:.2f} nm")

    print(f"\nUPPER HALF ({len(upper)} nt):")
    upper_m = pca_metrics(upper)
    print(f"  extents (nm): {upper_m['extents_nm'][0]:.2f} x {upper_m['extents_nm'][1]:.2f} x {upper_m['extents_nm'][2]:.2f}")
    print(f"  flatness:     {upper_m['flatness']:.3f}")
    print(f"  planarity RMS: {upper_m['planarity_rms_nm']:.2f} nm")

    # Interpretation
    print("\n=== Interpretation ===")
    if lower_m["flatness"] > 0.6:
        print(f"  Lower half is BULKY (flatness {lower_m['flatness']:.2f}) — full hemisphere-like")
    else:
        print(f"  Lower half is FLATTENED (flatness {lower_m['flatness']:.2f})")
    if upper_m["flatness"] > 0.6:
        print(f"  Upper half is BULKY (flatness {upper_m['flatness']:.2f}) — likely cube-like")
    else:
        print(f"  Upper half is FLATTENED (flatness {upper_m['flatness']:.2f})")
    pc1_ratio = upper_m["extents_nm"][0] / lower_m["extents_nm"][0]
    print(f"  upper-to-lower PC1 ratio: {pc1_ratio:.2f}")
    print(f"    (1.0 = balanced; >1 = upper dominates; <1 = lower dominates)")

    return 0


if __name__ == "__main__":
    sys.exit(main())
