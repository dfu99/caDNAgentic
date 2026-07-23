#!/usr/bin/env python3
"""AFK16-T1: NEW cube-saucer TRUE-chimera family.

Cube base + R hemi cap saucers. 3 NEW TRUE chimeras built via V14
--require-chimera. Cube has effective inner ring 7.14 nm — closely
matches R9 (7.21), R10 (8.15), R12 (9.10).
"""

from pathlib import Path
from collections import Counter

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

OXDNA_NM = 0.8518
ROOT = Path(__file__).parent / "iterations"
VARIANTS = [
    ("chimera_cube_R9_saucer_v12b",  "cube+R9",  "tab:blue"),
    ("chimera_cube_R10_saucer_v12b", "cube+R10", "tab:orange"),
    ("chimera_cube_R12_saucer_v12b", "cube+R12", "tab:purple"),
]


def load_top(p):
    rows = []
    with open(p) as f:
        h = f.readline().strip().split()
        n_nt = int(h[0]); n_strands = int(h[1])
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


def main():
    fig = plt.figure(figsize=(15, 5.5))

    for col, (name, label, color) in enumerate(VARIANTS):
        d = ROOT / name
        n_nt, n_strands, rows = load_top(d / "chimera.top")
        pos = load_conf_pos(d / "chimera.conf")
        pos_c = pos - pos.mean(axis=0)
        z_split = 0.0
        is_lower = pos_c[:, 2] < z_split
        is_upper = ~is_lower

        ax = fig.add_subplot(1, 3, col + 1, projection="3d")
        ax.scatter(pos_c[is_lower, 0], pos_c[is_lower, 1], pos_c[is_lower, 2],
                   s=2, c="tab:purple", alpha=0.5, label="cube base")
        ax.scatter(pos_c[is_upper, 0], pos_c[is_upper, 1], pos_c[is_upper, 2],
                   s=2, c=color, alpha=0.5, label=f"R hemi cap")
        m = float(np.abs(pos_c).max()) + 1
        ax.set_xlim(-m, m); ax.set_ylim(-m, m); ax.set_zlim(-m, m)
        ax.set_xlabel("x (nm)", fontsize=8)
        ax.set_ylabel("y (nm)", fontsize=8)
        ax.set_zlabel("z (nm)", fontsize=8)
        ax.set_title(f"{label}\n{n_nt} nt, {n_strands} strands",
                     fontsize=10)
        ax.legend(fontsize=8, loc="upper right")

    plt.suptitle("AFK16-T1 NEW: cube-saucer TRUE-chimera family\n"
                 "cube+R9 (2.19), cube+R10 (2.50), cube+R12 (2.20) — pyDAEDALUS cube base + DNAxiS hemi cap",
                 fontsize=12, fontweight="bold")
    plt.tight_layout()
    out = Path(__file__).parent.parent.parent / "figures" / "cube_saucer_family_2026-05-20.png"
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
