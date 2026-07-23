#!/usr/bin/env python3
"""AFK62-T4: side-by-side as-built comparison of two hemi+dome chimeras.

Renders, for each chimera, the x-z side profile (scaffold vs staples) plus a
shared stats panel. Highlights how a different DOME polyhedron at the SAME
equator (R_eff 10.04 nm) changes the upper geometry / size / strain while the
splice plane is identical.

Usage:
  python render_hemi_dome_comparison.py \
      --a TOP_A CONF_A "label A" --b TOP_B CONF_B "label B" \
      --out fig.png [--title "..."]
"""
import argparse
from collections import Counter
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OXDNA_NM = 0.8518


def load(top_path, conf_path):
    sids = []
    with open(top_path) as f:
        h = f.readline().split()
        n_nt, n_strands = int(h[0]), int(h[1])
        for line in f:
            v = line.split()
            if len(v) >= 4:
                sids.append(int(v[0]))
    pos = []
    with open(conf_path) as f:
        for i, line in enumerate(f):
            if i < 3:
                continue
            v = line.split()
            if len(v) >= 3:
                pos.append([float(v[0]), float(v[1]), float(v[2])])
    pos = np.array(pos) * OXDNA_NM
    n = min(len(sids), len(pos))
    return n_nt, n_strands, np.array(sids[:n]), pos[:n]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--a", nargs=3, required=True, metavar=("TOP", "CONF", "LABEL"))
    ap.add_argument("--b", nargs=3, required=True, metavar=("TOP", "CONF", "LABEL"))
    ap.add_argument("--out", required=True)
    ap.add_argument("--title", default="hemi+dome cross-polyhedron comparison")
    args = ap.parse_args()

    panels = [args.a, args.b]
    fig, axes = plt.subplots(1, 2, figsize=(12, 6.5))
    fig.suptitle(args.title, fontsize=13)

    for ax, (top, conf, label) in zip(axes, panels):
        n_nt, n_strands, sids, pos = load(top, conf)
        pos[:, 0] -= pos[:, 0].mean()
        scaf = Counter(sids).most_common(1)[0][0]
        scaf_n = int((sids == scaf).sum())
        is_scaf = sids == scaf
        ax.scatter(pos[is_scaf, 0], pos[is_scaf, 2], s=2.5, c="#1f4fd8",
                   alpha=0.5, label="scaffold")
        ax.scatter(pos[~is_scaf, 0], pos[~is_scaf, 2], s=2.5, c="#ff7a1a",
                   alpha=0.35, label="staples")
        ax.axhline(0.0, color="red", ls="--", lw=1.3, alpha=0.8)
        ax.set_aspect("equal")
        ax.set_xlabel("x (nm)", fontsize=10)
        ax.set_ylabel("z (nm)", fontsize=10)
        zspan = pos[:, 2].max() - pos[:, 2].min()
        xspan = pos[:, 0].max() - pos[:, 0].min()
        ax.set_title(f"{label}\n{n_nt} nt, {n_strands} strands; "
                     f"scaffold {scaf_n} nt", fontsize=10)
        ax.text(0.03, 0.97,
                f"bbox x {xspan:.1f} nm\n     z {zspan:.1f} nm\n"
                f"equator seam (red) z=0",
                transform=ax.transAxes, fontsize=8, va="top",
                bbox=dict(boxstyle="round", fc="white", alpha=0.75))
        ax.legend(fontsize=8, loc="upper right")

    fig.tight_layout(rect=(0, 0, 1, 0.94))
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.out, dpi=150)
    print(f"figure -> {args.out}")


if __name__ == "__main__":
    main()
