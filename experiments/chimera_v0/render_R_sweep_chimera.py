"""Render the R-sweep chimera variants (R=15, 18, 20, 22, 25 + J34 dome) side-by-side.

Each panel shows a chimera with hemisphere bowl (blue) + J34 upper rotunda (orange)
fused into one closed scaffold loop. Annotates total nt + scaffold length.
"""

import os
from collections import Counter
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401

OXDNA_NM = 0.8518


def read_top(p):
    with open(p) as f:
        h = f.readline().strip().split()
        n_nt, n_strands = int(h[0]), int(h[1])
        rows = []
        for line in f:
            v = line.strip().split()
            if len(v) >= 4:
                rows.append([int(v[0]), v[1], int(v[2]), int(v[3])])
    return n_nt, n_strands, rows


def read_pos(p):
    pos = []
    with open(p) as f:
        for i, l in enumerate(f):
            if i < 3:
                continue
            v = l.strip().split()
            if len(v) >= 3:
                pos.append([float(v[0]), float(v[1]), float(v[2])])
    return np.array(pos) * OXDNA_NM


def hemi_count_for_R(R):
    """Map R-value to number of hemi nucleotides (counted from generated dnaxis)."""
    counts = {15: 2436, 18: 3570, 20: 4494, 22: 5124, 25: 6636}
    return counts[R]


def panel(ax, conf_path, top_path, R):
    p = read_pos(conf_path)
    n_nt, n_strands, rows = read_top(top_path)
    nh = hemi_count_for_R(R)
    hemi = p[:nh]
    dome = p[nh:]
    counts = Counter(r[0] for r in rows)
    scaf_sid, scaf_len = counts.most_common(1)[0]

    ax.scatter(hemi[:, 0], hemi[:, 1], hemi[:, 2], s=0.4, c="tab:blue", alpha=0.5)
    ax.scatter(dome[:, 0], dome[:, 1], dome[:, 2], s=0.4, c="tab:orange", alpha=0.5)
    ax.set_title(f"R={R} nm hemi + J34 dome\n"
                 f"{n_nt} nt total ({scaf_len} nt scaffold loop)",
                 fontsize=10)
    ax.set_xlabel("x (nm)"); ax.set_ylabel("y (nm)"); ax.set_zlabel("z (nm)")
    ax.view_init(elev=15, azim=30)
    rng = max(np.ptp(p[:, 0]), np.ptp(p[:, 1]), np.ptp(p[:, 2])) / 2
    cx, cy, cz = p[:, 0].mean(), p[:, 1].mean(), p[:, 2].mean()
    ax.set_xlim(cx - rng, cx + rng)
    ax.set_ylim(cy - rng, cy + rng)
    ax.set_zlim(cz - rng, cz + rng)


def main():
    Rs = [15, 18, 20, 22, 25]
    fig = plt.figure(figsize=(20, 5))
    for k, R in enumerate(Rs):
        ax = fig.add_subplot(1, 5, k + 1, projection="3d")
        if R == 20:
            conf_p = "experiments/chimera_v0/iterations/chimera_spliced/chimera.conf"
            top_p = "experiments/chimera_v0/iterations/chimera_spliced/chimera.top"
        else:
            conf_p = f"experiments/chimera_v0/iterations/chimera_R{R}/chimera.conf"
            top_p = f"experiments/chimera_v0/iterations/chimera_R{R}/chimera.top"
        panel(ax, conf_p, top_p, R)

    plt.suptitle("R-sweep chimera: dnaxis hemisphere (R=15-25 nm) + J34 upper rotunda dome\n"
                 "All 5 variants verifier-pass: single closed scaffold loop",
                 fontsize=14, fontweight="bold")
    plt.tight_layout()
    out = "figures/chimera_R_sweep_2026-05-10.png"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
