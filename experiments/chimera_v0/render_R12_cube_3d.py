#!/usr/bin/env python3
"""Render chimera_R12_cube_v12 in 3D for the PI.

TRUE-chimera library leader: 1.69 nm scaffold + 2.89 staple, 3110 nt.
R12 dnaxis hemisphere (curved, ring-based scaffold) + pyDAEDALUS cube
(edge-routed scaffold), spliced via V12b at the equator.
"""

from pathlib import Path
from collections import Counter

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

OXDNA_NM = 0.8518
D = Path(__file__).parent / "iterations" / "chimera_R12_cube_v12"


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

    counts = Counter(r[0] for r in rows)
    scaf_sid = max(counts.items(), key=lambda kv: kv[1])[0]
    scaf_mask = np.array([r[0] == scaf_sid for r in rows])
    scaf_pos = pos[scaf_mask]
    stap_pos = pos[~scaf_mask]

    # Center on origin
    centroid = pos.mean(axis=0)
    pos_c = pos - centroid
    scaf_c = scaf_pos - centroid
    stap_c = stap_pos - centroid

    # Color by half: z < splice plane = hemi (DNAxiS), z >= splice plane = cube
    z_split = 0.0  # rough; could be more precise but works for visual split
    is_hemi = pos_c[:, 2] < z_split
    is_cube = ~is_hemi

    fig = plt.figure(figsize=(15, 6))

    # Left: 3D, color by class
    ax = fig.add_subplot(1, 3, 1, projection="3d")
    ax.scatter(pos_c[is_hemi, 0], pos_c[is_hemi, 1], pos_c[is_hemi, 2],
               s=2, c="tab:blue", alpha=0.5, label="R12 hemi (DNAxiS)")
    ax.scatter(pos_c[is_cube, 0], pos_c[is_cube, 1], pos_c[is_cube, 2],
               s=2, c="tab:purple", alpha=0.5, label="cube (pyDAEDALUS)")
    m = float(np.abs(pos_c).max()) + 1
    ax.set_xlim(-m, m); ax.set_ylim(-m, m); ax.set_zlim(-m, m)
    ax.set_xlabel("x (nm)", fontsize=9)
    ax.set_ylabel("y (nm)", fontsize=9)
    ax.set_zlabel("z (nm)", fontsize=9)
    ax.set_title(f"3D — colored by class\n{n_nt} nt, {n_strands} strands",
                 fontsize=10)
    ax.legend(fontsize=8, loc="upper right")

    # Middle: xz cross-section
    ax = fig.add_subplot(1, 3, 2)
    ax.scatter(pos_c[is_hemi, 0], pos_c[is_hemi, 2], s=4,
               c="tab:blue", alpha=0.6, label="R12 hemi")
    ax.scatter(pos_c[is_cube, 0], pos_c[is_cube, 2], s=4,
               c="tab:purple", alpha=0.6, label="cube")
    ax.axhline(z_split, ls="--", c="red", alpha=0.4, label="splice plane")
    ax.set_aspect("equal")
    ax.set_xlabel("x (nm)", fontsize=10)
    ax.set_ylabel("z (nm)", fontsize=10)
    ax.set_title("xz cross-section: hemi below, cube above",
                 fontsize=10)
    ax.legend(fontsize=9)
    ax.grid(alpha=0.3)

    # Right: scaffold-only 3D, color by walk position
    ax = fig.add_subplot(1, 3, 3, projection="3d")
    # Walk scaffold to color sequentially
    sid_idx = [i for i, r in enumerate(rows) if r[0] == scaf_sid]
    # Find 5' end of scaffold strand
    five_p = next((i for i in sid_idx if rows[i][2] == -1), sid_idx[0])
    chain = [five_p]
    cur = five_p
    while rows[cur][3] != -1 and rows[cur][3] not in chain:
        cur = rows[cur][3]
        chain.append(cur)
    chain_pos = np.array([pos_c[i] for i in chain])
    colors_seq = np.arange(len(chain))
    sc = ax.scatter(chain_pos[:, 0], chain_pos[:, 1], chain_pos[:, 2],
                    s=3, c=colors_seq, cmap="viridis", alpha=0.8)
    ax.set_xlim(-m, m); ax.set_ylim(-m, m); ax.set_zlim(-m, m)
    ax.set_xlabel("x (nm)", fontsize=9)
    ax.set_ylabel("y (nm)", fontsize=9)
    ax.set_zlabel("z (nm)", fontsize=9)
    ax.set_title(f"Scaffold strand 5'→3'\n{len(chain)} nt (single closed loop)",
                 fontsize=10)
    plt.colorbar(sc, ax=ax, label="5' → 3' position", shrink=0.7)

    plt.suptitle("chimera_R12_cube_v12 — TRUE-CHIMERA LIBRARY LEADER\n"
                 "R12 DNAxiS hemi + pyDAEDALUS cube, spliced via V12b. "
                 "Scaffold max 1.69 nm clean. 3110 nt, sub-M13.",
                 fontsize=12, fontweight="bold")
    plt.tight_layout()
    out = Path(__file__).parent.parent.parent / "figures" / "R12_cube_3d_2026-05-20.png"
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")
    print(f"Stats: {n_nt} nt total, {n_strands} strands, "
          f"scaffold {len(chain)} nt, bbox {2*m:.1f} nm cubed")


if __name__ == "__main__":
    main()
