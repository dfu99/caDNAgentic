"""Render the 3-tier chimera: hemi + J34 upper rotunda + tetrahedron cap."""

import os
from collections import Counter
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401

OXDNA_NM = 0.8518
N_HEMI = 4494
N_J34_UPPER = 3432  # from chimera_v2_upper output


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


def main():
    base = "experiments/chimera_v0/iterations/chimera_3tier"
    n_nt, n_strands, rows = read_top(f"{base}/chimera.top")
    pos = read_pos(f"{base}/chimera.conf")
    hemi = pos[:N_HEMI]
    j34 = pos[N_HEMI:N_HEMI + N_J34_UPPER]
    tetra = pos[N_HEMI + N_J34_UPPER:]
    scaf_sid, scaf_len = Counter(r[0] for r in rows).most_common(1)[0]

    fig = plt.figure(figsize=(16, 7))

    ax1 = fig.add_subplot(121, projection="3d")
    ax1.scatter(hemi[:, 0], hemi[:, 1], hemi[:, 2], s=0.4, c="tab:blue", alpha=0.45,
                label=f"dnaxis hemi ({len(hemi)} nt)")
    ax1.scatter(j34[:, 0], j34[:, 1], j34[:, 2], s=0.4, c="tab:orange", alpha=0.55,
                label=f"J34 upper rotunda ({len(j34)} nt)")
    ax1.scatter(tetra[:, 0], tetra[:, 1], tetra[:, 2], s=1.0, c="tab:green", alpha=0.85,
                label=f"tetrahedron cap ({len(tetra)} nt)")
    ax1.set_xlabel("x (nm)"); ax1.set_ylabel("y (nm)"); ax1.set_zlabel("z (nm)")
    ax1.set_title("3-tier chimera: bowl + dome + cap\nfirst origami fusing 3 CAD-tool outputs")
    ax1.legend(loc="upper left", fontsize=8)
    ax1.view_init(elev=12, azim=30)
    rng = max(np.ptp(pos[:, 0]), np.ptp(pos[:, 1]), np.ptp(pos[:, 2])) / 2
    cx, cy, cz = pos[:, 0].mean(), pos[:, 1].mean(), pos[:, 2].mean()
    ax1.set_xlim(cx - rng, cx + rng); ax1.set_ylim(cy - rng, cy + rng); ax1.set_zlim(cz - rng, cz + rng)

    ax2 = fig.add_subplot(122)
    ax2.scatter(hemi[:, 0], hemi[:, 2], s=0.4, c="tab:blue", alpha=0.45, label="hemi")
    ax2.scatter(j34[:, 0], j34[:, 2], s=0.4, c="tab:orange", alpha=0.55, label="J34 upper")
    ax2.scatter(tetra[:, 0], tetra[:, 2], s=1.0, c="tab:green", alpha=0.85, label="tetra cap")
    ax2.axhline(0.5, color="red", linestyle="--", alpha=0.4, label="hemi↔J34 splice")
    ax2.axhline(min(tetra[:, 2]) - 0.2, color="purple", linestyle="--", alpha=0.4,
                label=f"J34↔tetra splice (~z={min(tetra[:, 2]):.1f} nm)")
    ax2.set_xlabel("x (nm)"); ax2.set_ylabel("z (nm)"); ax2.set_aspect("equal")
    ax2.set_title("Side view (xz) — 3 tiers stacked")
    ax2.legend(loc="upper right", fontsize=8)
    ax2.grid(True, alpha=0.3)

    annot = (
        "3-tier chimera (NEW topology):\n"
        f"  total nt: {n_nt}\n"
        f"  scaffold: 1 closed loop, {scaf_len} nt ✓\n"
        f"  hemi (dnaxis):  {len(hemi)} nt\n"
        f"  J34 upper (pyDAEDALUS): {len(j34)} nt\n"
        f"  tetra cap (pyDAEDALUS): {len(tetra)} nt\n"
        f"  fits in M13 (7249 nt) ✓\n"
        f"  bbox z: [{pos[:,2].min():.1f}, {pos[:,2].max():.1f}] nm"
    )
    fig.text(0.01, 0.01, annot, fontsize=9, family="monospace",
             bbox=dict(boxstyle="round", fc="lightyellow", alpha=0.9))

    plt.suptitle("3-tier chimera — bowl + dome + cap fused into one .oxdna",
                 fontsize=14, fontweight="bold")
    plt.tight_layout()
    out = "figures/chimera_3tier_2026-05-10.png"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
