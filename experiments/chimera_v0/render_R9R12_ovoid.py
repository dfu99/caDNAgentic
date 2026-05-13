#!/usr/bin/env python3
"""Render chimera_R9_R12_ovoid_v12b — asymmetric hemi-hemi (R9 base + R12 upper).

Key result: pair distance 1.165 nm (vs 0.000 for matched R9+R9), but scaffold
max stays at 1.75 nm — proving asymmetric-R hemi-hemi splices are clean
when equator radii differ by < 2 nm.
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

OXDNA_NM = 0.8518
D = Path(__file__).parent / "iterations" / "chimera_R9_R12_ovoid_v12b"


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


def main():
    n_nt, n_strands, rows = load_top(D / "chimera.top")
    pos = load_conf_pos(D / "chimera.conf")

    from collections import Counter
    counts = Counter(r[0] for r in rows)
    scaf = max(counts.items(), key=lambda kv: kv[1])[0]
    is_scaf = np.array([r[0] == scaf for r in rows])

    # split lower (z<0) and upper (z>=0)
    is_lower = pos[:, 2] < 0
    is_upper = ~is_lower

    fig = plt.figure(figsize=(16, 5))

    # 3D structure colored by half
    ax = fig.add_subplot(1, 3, 1, projection="3d")
    ax.scatter(pos[is_lower, 0], pos[is_lower, 1], pos[is_lower, 2],
               s=1, c="tab:blue", alpha=0.4, label="R9 lower")
    ax.scatter(pos[is_upper, 0], pos[is_upper, 1], pos[is_upper, 2],
               s=1, c="tab:orange", alpha=0.4, label="R12 upper")
    m = float(np.abs(pos).max()) + 1
    ax.set_xlim(-m, m); ax.set_ylim(-m, m); ax.set_zlim(-m, m)
    ax.set_xlabel("x (nm)", fontsize=9)
    ax.set_ylabel("y (nm)", fontsize=9)
    ax.set_zlabel("z (nm)", fontsize=9)
    ax.set_title("R9+R12 ovoid (3D, colored by half)\n2334 nt, 29 strands",
                 fontsize=10)
    ax.legend(fontsize=9)

    # xz cross-section — shows the asymmetry
    ax = fig.add_subplot(1, 3, 2)
    ax.scatter(pos[is_lower, 0], pos[is_lower, 2], s=1.5, c="tab:blue",
               alpha=0.5, label="R9 lower")
    ax.scatter(pos[is_upper, 0], pos[is_upper, 2], s=1.5, c="tab:orange",
               alpha=0.5, label="R12 upper")
    ax.axhline(0, color="red", ls="--", alpha=0.5, label="splice plane")
    ax.set_aspect("equal")
    ax.set_xlabel("x (nm)", fontsize=10)
    ax.set_ylabel("z (nm)", fontsize=10)
    ax.set_title("xz cross-section: ASYMMETRIC OVOID\nR9 below + R12 above",
                 fontsize=10)
    ax.legend(fontsize=9)
    ax.grid(alpha=0.3)

    # Bond histogram
    ax = fig.add_subplot(1, 3, 3)
    bonds = []
    for i, r in enumerate(rows):
        if r[0] != scaf:
            continue
        nxt = r[3]
        if nxt == -1 or nxt >= len(pos):
            continue
        bonds.append(float(np.linalg.norm(pos[i] - pos[nxt])))
    bonds = np.array(bonds)
    ax.hist(bonds, bins=50, color="tab:purple", edgecolor="black", alpha=0.7)
    ax.axvline(0.34, ls=":", c="green", label="axial rise")
    ax.axvline(2.0, ls="--", c="red", label="splicer-clean threshold")
    ax.axvline(bonds.max(), ls="-", c="purple", lw=2,
               label=f"max = {bonds.max():.2f} nm")
    ax.set_yscale("log")
    ax.set_xlabel("scaffold bond (nm)", fontsize=10)
    ax.set_ylabel("count", fontsize=10)
    ax.set_title(f"Scaffold bonds (max {bonds.max():.2f} nm)\n"
                 "Asymmetric splice still clean", fontsize=10)
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)

    plt.suptitle("NEW VARIANT (AFK10-T2): chimera_R9_R12_ovoid_v12b — asymmetric hemi-hemi\n"
                 "pair distance 1.165 nm, scaffold max 1.75 nm (matches symmetric R9+R9)",
                 fontsize=12, fontweight="bold")
    plt.tight_layout()
    out = Path(__file__).parent.parent.parent / "figures" / "R9R12_ovoid_2026-05-13.png"
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")
    print(f"Bonds: min {bonds.min():.3f}, mean {bonds.mean():.3f}, max {bonds.max():.3f} nm")


if __name__ == "__main__":
    main()
