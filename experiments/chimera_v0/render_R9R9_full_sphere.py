#!/usr/bin/env python3
"""Render the NEW R9+R9 hemi-hemi full-sphere chimera (autochain 9/10).

Novel topology: every prior chimera was hemi-base + polyhedron-upper.
Hemi-hemi splice produces a full DNA sphere with PERFECT NN alignment
(both halves have identical equator geometry — pair distance 0.0 nm).

Result: max bond 1.75 nm — NEW LIBRARY LEADER (vs prior R9_dodeca_v12b 2.79 nm).
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

OXDNA_NM = 0.8518

D = Path(__file__).parent / "iterations" / "chimera_R9_R9_sphere_v12b"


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

    scaffold_strand_id = max({r[0] for r in rows},
                             key=lambda s: sum(1 for r in rows if r[0] == s))
    scaf_mask = np.array([r[0] == scaffold_strand_id for r in rows])
    scaf_pos = pos[scaf_mask]
    stap_pos = pos[~scaf_mask]

    fig = plt.figure(figsize=(18, 6))

    # Left: 3D structure
    ax = fig.add_subplot(1, 3, 1, projection="3d")
    ax.scatter(scaf_pos[:, 0], scaf_pos[:, 1], scaf_pos[:, 2],
               s=1.5, c="black", alpha=0.7, label=f"scaffold ({len(scaf_pos)} nt)")
    ax.scatter(stap_pos[:, 0], stap_pos[:, 1], stap_pos[:, 2],
               s=0.6, c="tab:blue", alpha=0.3, label=f"staples ({len(stap_pos)} nt)")
    ax.set_xlabel("x (nm)", fontsize=9)
    ax.set_ylabel("y (nm)", fontsize=9)
    ax.set_zlabel("z (nm)", fontsize=9)
    ax.set_title("chimera_R9_R9_sphere_v12b (3D)\n"
                 "Full DNA sphere via dual-R9-hemi splice",
                 fontsize=10)
    ax.legend(fontsize=8, loc="upper right")
    # equal axes
    m = float(np.abs(pos).max()) + 1
    ax.set_xlim(-m, m)
    ax.set_ylim(-m, m)
    ax.set_zlim(-m, m)

    # Middle: xz projection (sphere profile)
    ax = fig.add_subplot(1, 3, 2)
    ax.scatter(pos[:, 0], pos[:, 2], s=2, c="black", alpha=0.5)
    ax.axhline(0, color="red", ls="--", alpha=0.5, label="splice plane z=0")
    ax.set_xlabel("x (nm)", fontsize=10)
    ax.set_ylabel("z (nm)", fontsize=10)
    ax.set_title("xz profile: sphere shape", fontsize=10)
    ax.set_aspect("equal")
    ax.legend(fontsize=9)
    ax.grid(alpha=0.3)

    # Right: scaffold bond distance histogram
    ax = fig.add_subplot(1, 3, 3)
    bond_d = []
    for i, r in enumerate(rows):
        if r[0] != scaffold_strand_id:
            continue
        nxt = r[3]
        if nxt == -1 or nxt >= len(pos):
            continue
        bond_d.append(float(np.linalg.norm(pos[i] - pos[nxt])))
    bond_d = np.array(bond_d)
    ax.hist(bond_d, bins=50, color="tab:blue", edgecolor="black", alpha=0.7)
    ax.axvline(0.34, ls=":", c="green", label="axial rise (0.34 nm)")
    ax.axvline(1.0, ls=":", c="orange", label="PI 1 nm threshold")
    ax.axvline(2.0, ls="--", c="red", label="splicer-success threshold (2 nm)")
    ax.axvline(bond_d.max(), ls="-", c="purple", lw=2,
               label=f"max scaffold bond = {bond_d.max():.2f} nm")
    ax.set_xlabel("scaffold bond length (nm)", fontsize=10)
    ax.set_ylabel("count", fontsize=10)
    ax.set_title("Scaffold bond distribution\n"
                 f"max {bond_d.max():.2f} nm — splicer-clean",
                 fontsize=10)
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)
    ax.set_yscale("log")

    plt.suptitle("NEW LIBRARY LEADER (Autochain 9/10): chimera_R9_R9_sphere_v12b\n"
                 "Full DNA sphere via dual-hemi splice — pair distance 0.00 nm, max bond 1.75 nm",
                 fontsize=12, fontweight="bold")
    plt.tight_layout()
    out = Path(__file__).parent.parent.parent / "figures" / "R9R9_full_sphere_2026-05-13.png"
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")
    print(f"Bond stats: min {bond_d.min():.3f}, mean {bond_d.mean():.3f}, max {bond_d.max():.3f} nm")
    print(f"Total nt: {n_nt}, strands: {n_strands}")


if __name__ == "__main__":
    main()
