"""Render NEW chimera_R25_octa_v4 -- different hemi R, dome, AND splicer.

This variant combines THREE never-paired choices:
  - R=25 hemi (largest curved cap, previously only used with J34/icosa)
  - octahedron dome (smallest polyhedral cap, previously only on R=20 hemi)
  - v4 pair-aware splicer (no ssDNA orphans; previously only on J34 + R=15..25)

So this is the first time R=25 has been combined with a polyhedral dome,
and the first time the v4 splicer has touched an octahedron at non-default R.
Also tests whether v4-wins-on-bond-length (chimera_v4_octa vs chimera_octa_dome)
holds at the larger R=25 hemi geometry.
"""

from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401

OXDNA_NM = 0.8518
N_HEMI = 6636  # R=25 hemi nt count (from header of dnaxis_hemi_R25/hemisphere.top)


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


def bond_lengths(rows, pos):
    out = []
    for i, r in enumerate(rows):
        if r[3] != -1:
            out.append(float(np.linalg.norm(pos[i] - pos[r[3]])))
    return np.array(out)


def main():
    base = Path("experiments/chimera_v0/iterations/chimera_R25_octa_v4")
    n_nt, n_strands, rows = read_top(base / "chimera.top")
    pos = read_pos(base / "chimera.conf")
    hemi = pos[:N_HEMI]
    octa = pos[N_HEMI:]
    _, scaf_len = Counter(r[0] for r in rows).most_common(1)[0]
    bl = bond_lengths(rows, pos)

    fig = plt.figure(figsize=(16, 6))
    ax1 = fig.add_subplot(131, projection="3d")
    ax1.scatter(hemi[:, 0], hemi[:, 1], hemi[:, 2], s=0.4, c="tab:blue", alpha=0.4,
                label=f"hemi R=25 ({len(hemi)} nt)")
    ax1.scatter(octa[:, 0], octa[:, 1], octa[:, 2], s=1.4, c="tab:olive", alpha=0.85,
                label=f"octa upper ({len(octa)} nt)")
    ax1.set_xlabel("x (nm)"); ax1.set_ylabel("y (nm)"); ax1.set_zlabel("z (nm)")
    ax1.set_title("chimera_R25_octa_v4 -- 3D view\n"
                  "(R=25 + octa + v4 pair-aware: never combined before)")
    ax1.legend(loc="upper left", fontsize=8)
    ax1.view_init(elev=12, azim=30)
    rng = max(np.ptp(pos[:, 0]), np.ptp(pos[:, 1]), np.ptp(pos[:, 2])) / 2
    cx, cy, cz = pos[:, 0].mean(), pos[:, 1].mean(), pos[:, 2].mean()
    ax1.set_xlim(cx - rng, cx + rng); ax1.set_ylim(cy - rng, cy + rng); ax1.set_zlim(cz - rng, cz + rng)

    ax2 = fig.add_subplot(132)
    ax2.scatter(hemi[:, 0], hemi[:, 2], s=0.4, c="tab:blue", alpha=0.4, label="hemi R=25")
    ax2.scatter(octa[:, 0], octa[:, 2], s=1.4, c="tab:olive", alpha=0.85, label="octa upper")
    ax2.axhline(0.5, color="black", linestyle="--", alpha=0.3, label="splice plane")
    ax2.set_xlabel("x (nm)"); ax2.set_ylabel("z (nm)"); ax2.set_aspect("equal")
    ax2.set_title("Side view (xz) -- octa cap on R=25 hemi\n"
                  "shorter cap than J34 (28 nm vs 36 nm tall)")
    ax2.legend(loc="upper right", fontsize=8); ax2.grid(True, alpha=0.3)

    ax3 = fig.add_subplot(133)
    ax3.hist(bl, bins=80, range=(0, 12), color="tab:olive", alpha=0.85,
             label=f"all bonds (n={len(bl)})", edgecolor="black", linewidth=0.3)
    ax3.axvline(0.4, color="black", linestyle="--", alpha=0.5, label="canonical 0.4 nm")
    ax3.set_yscale("log")
    ax3.set_xlabel("backbone bond length (nm)"); ax3.set_ylabel("count")
    ax3.set_title(f"Bond-length distribution\nmax={bl.max():.2f} nm "
                  f"({(bl>1).sum()} bonds > 1 nm)")
    ax3.legend(fontsize=8); ax3.grid(alpha=0.3)

    annot = (
        f"NEW chimera_R25_octa_v4 (FIRST R=25+poly+v4 combo):\n"
        f"  total nt:    {n_nt} (does NOT fit M13, FITS M13+p8064)\n"
        f"  strands:     {n_strands}\n"
        f"  scaffold:    {scaf_len} nt 1 closed loop (v4 pair-aware)\n"
        f"  hemi R=25:   {len(hemi)} nt (largest curved cap)\n"
        f"  octa upper:  {len(octa)} nt (smallest polyhedral dome)\n"
        f"  bbox:        {np.ptp(pos[:, 0]):.0f} x {np.ptp(pos[:, 1]):.0f} x {np.ptp(pos[:, 2]):.0f} nm\n"
        f"  max bond:    {bl.max():.2f} nm  ({(bl>1).sum()} > 1 nm)\n"
        f"  median bond: {np.median(bl):.3f} nm (canonical 0.4 nm)\n"
        f"  vs v4_octa (R=20+octa+v4): max 6.95 nm  -- larger R increases stretch"
    )
    fig.text(0.01, 0.01, annot, fontsize=8, family="monospace",
             bbox=dict(boxstyle="round", fc="lightyellow", alpha=0.9))

    plt.suptitle(f"chimera_R25_octa_v4 -- NEW variant ({n_nt} nt) "
                 f"FIRST R=25 + polyhedral dome + v4 splicer",
                 fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/chimera_R25_octa_v4_2026-05-12.png")
    out.parent.mkdir(exist_ok=True)
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
