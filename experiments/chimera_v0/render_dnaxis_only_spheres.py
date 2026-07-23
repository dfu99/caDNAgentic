#!/usr/bin/env python3
"""Render: dnaxis-only era spheres. Compare R9+R9, R12+R12 (and any
asymmetric variants like R9+R12) by 3D shape and bond cleanliness.

Each row: structure 3D + xz profile + scaffold bond histogram.
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

OXDNA_NM = 0.8518
ROOT = Path(__file__).parent / "iterations"
OUT = Path(__file__).parent.parent.parent / "figures" / "dnaxis_only_spheres_2026-05-13.png"

VARIANTS = [
    ("chimera_R9_R9_sphere_v12b",  "R9+R9 sphere",   "tab:blue"),
    ("chimera_R12_R12_sphere_v12b", "R12+R12 sphere", "tab:orange"),
]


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
    fig = plt.figure(figsize=(16, 4.5 * len(VARIANTS)))

    summary = []
    for vi, (name, label, color) in enumerate(VARIANTS):
        d = ROOT / name
        if not (d / "chimera.top").exists():
            continue
        n_nt, n_strands, rows = load_top(d / "chimera.top")
        pos = load_conf_pos(d / "chimera.conf")

        # scaffold = longest strand
        from collections import Counter
        counts = Counter(r[0] for r in rows)
        scaf = max(counts.items(), key=lambda kv: kv[1])[0]

        scaf_bonds = []
        scaf_max = 0.0
        for i, r in enumerate(rows):
            nxt = r[3]
            if r[0] != scaf or nxt == -1 or nxt >= len(pos):
                continue
            d_nm = float(np.linalg.norm(pos[i] - pos[nxt]))
            scaf_bonds.append(d_nm)
            scaf_max = max(scaf_max, d_nm)

        # 3D
        ax = fig.add_subplot(len(VARIANTS), 3, vi * 3 + 1, projection="3d")
        ax.scatter(pos[:, 0], pos[:, 1], pos[:, 2], s=0.8, c=color, alpha=0.4)
        m = float(np.abs(pos).max()) + 1
        ax.set_xlim(-m, m); ax.set_ylim(-m, m); ax.set_zlim(-m, m)
        ax.set_title(f"{label} (3D)\n{n_nt} nt, {n_strands} strands",
                     fontsize=10)
        ax.set_xlabel("x (nm)", fontsize=8)
        ax.set_ylabel("y (nm)", fontsize=8)
        ax.set_zlabel("z (nm)", fontsize=8)

        # xz
        ax = fig.add_subplot(len(VARIANTS), 3, vi * 3 + 2)
        ax.scatter(pos[:, 0], pos[:, 2], s=1, c=color, alpha=0.4)
        ax.axhline(0, color="red", ls="--", alpha=0.5)
        ax.set_aspect("equal")
        ax.set_xlabel("x (nm)", fontsize=10)
        ax.set_ylabel("z (nm)", fontsize=10)
        ax.set_title(f"{label} xz profile", fontsize=10)
        ax.grid(alpha=0.3)

        # bond hist
        ax = fig.add_subplot(len(VARIANTS), 3, vi * 3 + 3)
        ax.hist(scaf_bonds, bins=50, color=color, edgecolor="black", alpha=0.7)
        ax.axvline(0.34, ls=":", c="green", label="axial rise")
        ax.axvline(2.0, ls="--", c="red", label="splicer-clean")
        ax.axvline(scaf_max, ls="-", c="purple", lw=2,
                   label=f"max = {scaf_max:.2f} nm")
        ax.set_yscale("log")
        ax.set_xlabel("scaffold bond (nm)", fontsize=10)
        ax.set_ylabel("count", fontsize=10)
        ax.set_title(f"{label} scaffold bonds (max {scaf_max:.2f} nm)",
                     fontsize=10)
        ax.legend(fontsize=8)
        ax.grid(alpha=0.3)
        summary.append((label, scaf_max, n_nt))

    plt.suptitle("Dnaxis-only era: full DNA spheres via dual-hemi splice\n"
                 + "  |  ".join(f"{lbl}: {mb:.2f} nm, {nt} nt"
                               for lbl, mb, nt in summary),
                 fontsize=12, fontweight="bold")
    plt.tight_layout()
    plt.savefig(OUT, dpi=130, bbox_inches="tight")
    print(f"Saved: {OUT}")
    for lbl, mb, nt in summary:
        print(f"  {lbl}: max scaffold bond {mb:.2f} nm, {nt} nt")


if __name__ == "__main__":
    main()
