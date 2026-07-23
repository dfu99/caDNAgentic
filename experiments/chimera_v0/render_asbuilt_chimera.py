#!/usr/bin/env python3
"""AFK62-T2: render an as-built chimera (.top + .oxdna) for visual inspection.

Multi-panel:
  (1) 3D scatter colored scaffold (blue) vs staples (orange)
  (2) 3D scatter colored by z-height — shows the hemisphere (bottom) -> dome
      (top) transition; the equator seam sits where the curvature changes
  (3) side profile (x-z) with the equator plane (z=0) marked

Usage:
  python render_asbuilt_chimera.py --top T.top --conf C.oxdna --out fig.png \
      [--title "..."] [--seam-z 0.0]
"""
import argparse
from collections import Counter
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OXDNA_NM = 0.8518


def load_top(p):
    rows = []
    with open(p) as f:
        h = f.readline().split()
        n_nt, n_strands = int(h[0]), int(h[1])
        for line in f:
            v = line.split()
            if len(v) >= 4:
                rows.append(int(v[0]))   # strand id only
    return n_nt, n_strands, rows


def load_conf_pos(p):
    pos = []
    with open(p) as f:
        for i, line in enumerate(f):
            if i < 3:
                continue
            v = line.split()
            if len(v) >= 3:
                pos.append([float(v[0]), float(v[1]), float(v[2])])
    return np.array(pos) * OXDNA_NM


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--top", required=True)
    ap.add_argument("--conf", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--title", default="")
    ap.add_argument("--seam-z", type=float, default=0.0,
                    help="z (nm) of the equator splice plane to mark")
    args = ap.parse_args()

    n_nt, n_strands, sids = load_top(args.top)
    pos = load_conf_pos(args.conf)
    n = min(len(sids), len(pos))
    sids, pos = np.array(sids[:n]), pos[:n]

    # center xy on the structure axis
    pos[:, 0] -= pos[:, 0].mean()
    pos[:, 1] -= pos[:, 1].mean()

    scaf_id = Counter(sids).most_common(1)[0][0]
    is_scaf = sids == scaf_id

    fig = plt.figure(figsize=(15, 5.2))
    title = args.title or Path(args.conf).parent.name
    fig.suptitle(f"As-built chimera — {title}\n"
                 f"{n_nt} nt, {n_strands} strands; scaffold strand {scaf_id} "
                 f"= {int(is_scaf.sum())} nt", fontsize=12)

    # (1) scaffold vs staples
    ax1 = fig.add_subplot(131, projection="3d")
    ax1.scatter(pos[is_scaf, 0], pos[is_scaf, 1], pos[is_scaf, 2],
                s=2, c="#1f4fd8", alpha=0.55, label="scaffold")
    ax1.scatter(pos[~is_scaf, 0], pos[~is_scaf, 1], pos[~is_scaf, 2],
                s=2, c="#ff7a1a", alpha=0.45, label="staples")
    ax1.set_title("scaffold (blue) vs staples (orange)", fontsize=10)
    ax1.legend(loc="upper right", fontsize=8, markerscale=3)

    # (2) colored by z (hemisphere bottom -> dome top)
    ax2 = fig.add_subplot(132, projection="3d")
    sc = ax2.scatter(pos[:, 0], pos[:, 1], pos[:, 2], s=2, c=pos[:, 2],
                     cmap="viridis", alpha=0.55)
    ax2.set_title("colored by z (hemisphere $\\to$ dome)", fontsize=10)
    fig.colorbar(sc, ax=ax2, fraction=0.03, pad=0.02, label="z (nm)")

    for ax in (ax1, ax2):
        ax.set_xlabel("x (nm)", fontsize=8)
        ax.set_ylabel("y (nm)", fontsize=8)
        ax.set_zlabel("z (nm)", fontsize=8)
        ax.view_init(elev=14, azim=35)

    # (3) side profile x-z with equator plane
    ax3 = fig.add_subplot(133)
    ax3.scatter(pos[is_scaf, 0], pos[is_scaf, 2], s=2, c="#1f4fd8", alpha=0.5)
    ax3.scatter(pos[~is_scaf, 0], pos[~is_scaf, 2], s=2, c="#ff7a1a", alpha=0.35)
    ax3.axhline(args.seam_z, color="red", lw=1.5, ls="--",
                label=f"equator seam (z={args.seam_z:.1f})")
    ax3.set_xlabel("x (nm)", fontsize=9)
    ax3.set_ylabel("z (nm)", fontsize=9)
    ax3.set_title("side profile (x-z)", fontsize=10)
    ax3.set_aspect("equal")
    ax3.legend(fontsize=8, loc="upper right")
    zspan = pos[:, 2].max() - pos[:, 2].min()
    xspan = pos[:, 0].max() - pos[:, 0].min()
    ax3.text(0.02, 0.02, f"bbox: x {xspan:.1f} nm, z {zspan:.1f} nm",
             transform=ax3.transAxes, fontsize=8, va="bottom",
             bbox=dict(boxstyle="round", fc="white", alpha=0.7))

    fig.tight_layout(rect=(0, 0, 1, 0.93))
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.out, dpi=150)
    print(f"figure -> {args.out}")
    print(f"  {n_nt} nt, {n_strands} strands, scaffold={int(is_scaf.sum())} nt")
    print(f"  bbox x={xspan:.1f} z={zspan:.1f} nm")


if __name__ == "__main__":
    main()
