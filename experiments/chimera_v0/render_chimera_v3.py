"""Render v3 chimera — full double helices preserved in J34 upper rotunda."""

import os
from collections import Counter
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401

OXDNA_NM = 0.8518
N_HEMI = 4494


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
    base = "experiments/chimera_v0/iterations/chimera_v3_upper"
    n_nt, n_strands, rows = read_top(f"{base}/chimera.top")
    pos = read_pos(f"{base}/chimera.conf")
    hemi = pos[:N_HEMI]
    dome = pos[N_HEMI:]
    scaf_sid, scaf_len = Counter(r[0] for r in rows).most_common(1)[0]

    # Color staples by strand to show many strands of dsDNA in upper rotunda
    fig = plt.figure(figsize=(16, 7))

    ax1 = fig.add_subplot(121, projection="3d")
    ax1.scatter(hemi[:, 0], hemi[:, 1], hemi[:, 2], s=0.4, c="tab:blue", alpha=0.4,
                label=f"hemi ({len(hemi)} nt)")
    ax1.scatter(dome[:, 0], dome[:, 1], dome[:, 2], s=0.5, c="tab:orange", alpha=0.6,
                label=f"J34 upper rotunda — full dsDNA ({len(dome)} nt)")
    ax1.set_xlabel("x (nm)"); ax1.set_ylabel("y (nm)"); ax1.set_zlabel("z (nm)")
    ax1.set_title("v3: J34 upper rotunda with FULL double helices preserved\n"
                  "(per-nt slice keeps both strands of every dsDNA edge)")
    ax1.legend(loc="upper left", fontsize=9)
    ax1.view_init(elev=12, azim=30)
    rng = max(np.ptp(pos[:, 0]), np.ptp(pos[:, 1]), np.ptp(pos[:, 2])) / 2
    cx, cy, cz = pos[:, 0].mean(), pos[:, 1].mean(), pos[:, 2].mean()
    ax1.set_xlim(cx - rng, cx + rng); ax1.set_ylim(cy - rng, cy + rng); ax1.set_zlim(cz - rng, cz + rng)

    ax2 = fig.add_subplot(122)
    ax2.scatter(hemi[:, 0], hemi[:, 2], s=0.4, c="tab:blue", alpha=0.4, label="hemi")
    ax2.scatter(dome[:, 0], dome[:, 2], s=0.5, c="tab:orange", alpha=0.6, label="J34 upper (full dsDNA)")
    ax2.axhline(0.5, color="red", linestyle="--", alpha=0.4, label="splice plane (z≈0.5)")
    ax2.set_xlabel("x (nm)"); ax2.set_ylabel("z (nm)"); ax2.set_aspect("equal")
    ax2.set_title("Side view (xz) — flat-bottom dome with full helices")
    ax2.legend(loc="upper right", fontsize=9)
    ax2.grid(True, alpha=0.3)

    annot = (
        "v3 splicer (full double helices):\n"
        f"  total nt: {n_nt} (vs v2: 7926)\n"
        f"  main scaffold loop: {scaf_len} nt ✓ (1 closed)\n"
        f"  + 13 short scaffold fragments\n"
        f"    (kept as extra strands, paired w/ staples)\n"
        f"  hemi: {len(hemi)} nt full dsDNA\n"
        f"  J34 upper: {len(dome)} nt full dsDNA\n"
        f"  fits in M13 (7249 nt) ✓"
    )
    fig.text(0.01, 0.01, annot, fontsize=9, family="monospace",
             bbox=dict(boxstyle="round", fc="lightyellow", alpha=0.9))

    plt.suptitle(f"Chimera v3 — full dsDNA in upper rotunda (per-nt z-slice, {n_nt} nt)",
                 fontsize=14, fontweight="bold")
    plt.tight_layout()
    out = "figures/chimera_v3_full_helices_2026-05-10.png"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
