#!/usr/bin/env python3
"""Compare R12+R9 dome-cap vs R9+R12 ovoid.

Two NEW chimera shapes with same |dR_eq|=1.89 but inverted asymmetry:
  - R9+R12 ovoid: pointed-down pear (small bottom + large dome on top)
  - R12+R9 dome-cap: large dome base + small cap (architectural cupola)

Both have identical splice quality (pair 1.165 nm, scaffold max 1.75)
because the V12b NN-pair search is symmetric in lower/upper.

But the topological "shape category" differs — the apex of the larger
hemi ends up on opposite sides.
"""

from pathlib import Path
from collections import Counter

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

OXDNA_NM = 0.8518
ROOT = Path(__file__).parent / "iterations"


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
    fig = plt.figure(figsize=(16, 8))

    for col, (name, label, color) in enumerate([
        ("chimera_R9_R12_ovoid_v12b",   "R9 base + R12 upper\n= pointed-down pear", "tab:blue"),
        ("chimera_R12_R9_domecap_v12b", "R12 base + R9 upper\n= architectural dome-cap", "tab:orange"),
    ]):
        d = ROOT / name
        n_nt, n_strands, rows = load_top(d / "chimera.top")
        pos = load_conf_pos(d / "chimera.conf")

        # 3D
        ax = fig.add_subplot(2, 2, col + 1, projection="3d")
        ax.scatter(pos[:, 0], pos[:, 1], pos[:, 2], s=0.8, c=color, alpha=0.4)
        m = float(np.abs(pos).max()) + 1
        ax.set_xlim(-m, m); ax.set_ylim(-m, m); ax.set_zlim(-m, m)
        ax.set_xlabel("x (nm)", fontsize=9)
        ax.set_ylabel("y (nm)", fontsize=9)
        ax.set_zlabel("z (nm)", fontsize=9)
        ax.set_title(f"{label}\n{n_nt} nt, {n_strands} strands",
                     fontsize=10)

        # xz cross-section
        ax = fig.add_subplot(2, 2, 2 + col + 1)
        ax.scatter(pos[:, 0], pos[:, 2], s=1.5, c=color, alpha=0.5)
        ax.axhline(0, color="red", ls="--", alpha=0.5, label="splice plane")
        ax.set_aspect("equal")
        ax.set_xlabel("x (nm)", fontsize=10)
        ax.set_ylabel("z (nm)", fontsize=10)
        ax.set_title(f"{label} (xz cross-section)", fontsize=10)
        ax.legend(fontsize=8)
        ax.grid(alpha=0.3)

    plt.suptitle("NEW NOVEL CHIMERA: chimera_R12_R9_domecap_v12b (architectural dome-cap)\n"
                 "Inverted asymmetry of R9+R12 ovoid — same splice quality (1.75 nm), different shape category",
                 fontsize=12, fontweight="bold")
    plt.tight_layout()
    out = Path(__file__).parent.parent.parent / "figures" / "domecap_vs_ovoid_2026-05-13.png"
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
