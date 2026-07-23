"""Render v6 R-sweep — Phase 2/3 unified routing across R={15,18,20,22,25}."""

import os
from collections import Counter
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401

OXDNA_NM = 0.8518
HEMI_COUNTS = {15: 2436, 18: 3570, 20: 4494, 22: 5124, 25: 6636}


def read_top(p):
    with open(p) as f:
        h = f.readline().strip().split()
        n_nt, n_strands = int(h[0]), int(h[1])
        rows = [l.strip().split() for l in f if l.strip()]
    return n_nt, n_strands, [[int(r[0]), r[1], int(r[2]), int(r[3])] for r in rows]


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


def max_bond(rows, pos):
    seen, lens = set(), []
    for i, r in enumerate(rows):
        nxt = r[3]
        if nxt == -1:
            continue
        key = (min(i, nxt), max(i, nxt))
        if key in seen:
            continue
        seen.add(key)
        lens.append(float(np.linalg.norm(pos[i] - pos[nxt])))
    return max(lens)


def panel(ax, conf_path, top_path, R):
    pos = read_pos(conf_path)
    n_nt, _, rows = read_top(top_path)
    nh = HEMI_COUNTS[R]
    hemi = pos[:nh]
    dome = pos[nh:]
    scaf_sid, scaf_len = Counter(r[0] for r in rows).most_common(1)[0]
    mb = max_bond(rows, pos)
    ax.scatter(hemi[:, 0], hemi[:, 1], hemi[:, 2], s=0.4, c="tab:blue", alpha=0.4)
    ax.scatter(dome[:, 0], dome[:, 1], dome[:, 2], s=0.5, c="tab:purple", alpha=0.6)
    ax.set_title(f"v6 R={R} K=1\n{n_nt} nt ({scaf_len} scaf, max bond {mb:.1f} nm)",
                 fontsize=10)
    ax.set_xlabel("x"); ax.set_ylabel("y"); ax.set_zlabel("z")
    ax.view_init(elev=12, azim=30)
    rng = max(np.ptp(pos[:, 0]), np.ptp(pos[:, 1]), np.ptp(pos[:, 2])) / 2
    cx, cy, cz = pos[:, 0].mean(), pos[:, 1].mean(), pos[:, 2].mean()
    ax.set_xlim(cx - rng, cx + rng); ax.set_ylim(cy - rng, cy + rng); ax.set_zlim(cz - rng, cz + rng)


def main():
    Rs = [15, 18, 20, 22, 25]
    fig = plt.figure(figsize=(20, 5))
    for k, R in enumerate(Rs):
        ax = fig.add_subplot(1, 5, k + 1, projection="3d")
        cdir = (f"experiments/chimera_v0/iterations/chimera_v6_K1" if R == 20
                else f"experiments/chimera_v0/iterations/chimera_v6_R{R}_K1")
        panel(ax, f"{cdir}/chimera.conf", f"{cdir}/chimera.top", R)

    plt.suptitle("v6 R-sweep — Phase 2/3 unified routing across R={15..25}\n"
                 "Single closed scaffold; max bond varies with rim contact density",
                 fontsize=14, fontweight="bold")
    plt.tight_layout()
    out = "figures/chimera_v6_R_sweep_2026-05-11.png"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
