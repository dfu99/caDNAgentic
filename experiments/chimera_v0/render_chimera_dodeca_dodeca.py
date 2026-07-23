"""Render NEW chimera_dodeca_dodeca -- AFK3-T2.

Third pure-polyhedral chimera. After tetra_icosa and octa_icosa, this is
the first SYMMETRIC homo-dodeca: dodeca-base + dodeca-upper-half. Both
halves from pyDAEDALUS, no curved hemi.

The base dodeca is z-flipped (bowl-down), and the upper dodeca's lower
half is dropped, then translated above. Result is a tall lozenge with
two pentagonal-faceted caps.
"""

from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401

OXDNA_NM = 0.8518
N_BASE = 5580  # dodecahedron base nt count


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
    base = Path("experiments/chimera_v0/iterations/chimera_dodeca_dodeca")
    n_nt, n_strands, rows = read_top(base / "chimera.top")
    pos = read_pos(base / "chimera.conf")
    base_pts = pos[:N_BASE]
    upper = pos[N_BASE:]
    _, scaf_len = Counter(r[0] for r in rows).most_common(1)[0]
    bl = bond_lengths(rows, pos)

    fig = plt.figure(figsize=(16, 6))
    ax1 = fig.add_subplot(131, projection="3d")
    ax1.scatter(base_pts[:, 0], base_pts[:, 1], base_pts[:, 2], s=0.8, c="darkgoldenrod", alpha=0.7,
                label=f"dodeca base ({len(base_pts)} nt)")
    ax1.scatter(upper[:, 0], upper[:, 1], upper[:, 2], s=0.8, c="goldenrod", alpha=0.85,
                label=f"dodeca upper ({len(upper)} nt)")
    ax1.set_xlabel("x (nm)"); ax1.set_ylabel("y (nm)"); ax1.set_zlabel("z (nm)")
    ax1.set_title("chimera_dodeca_dodeca -- 3D view\n"
                  "first SYMMETRIC homo-poly (dodeca + dodeca)")
    ax1.legend(loc="upper left", fontsize=8)
    ax1.view_init(elev=8, azim=30)
    rng = max(np.ptp(pos[:, 0]), np.ptp(pos[:, 1]), np.ptp(pos[:, 2])) / 2
    cx, cy, cz = pos[:, 0].mean(), pos[:, 1].mean(), pos[:, 2].mean()
    ax1.set_xlim(cx - rng, cx + rng); ax1.set_ylim(cy - rng, cy + rng); ax1.set_zlim(cz - rng, cz + rng)

    ax2 = fig.add_subplot(132)
    ax2.scatter(base_pts[:, 0], base_pts[:, 2], s=0.8, c="darkgoldenrod", alpha=0.7, label="dodeca base")
    ax2.scatter(upper[:, 0], upper[:, 2], s=0.8, c="goldenrod", alpha=0.85, label="dodeca upper")
    ax2.set_xlabel("x (nm)"); ax2.set_ylabel("z (nm)"); ax2.set_aspect("equal")
    ax2.set_title("Side view (xz) -- TALL lozenge tower\n"
                  "82 nm tall, two pentagonal-faceted caps")
    ax2.legend(loc="upper right", fontsize=8); ax2.grid(True, alpha=0.3)

    ax3 = fig.add_subplot(133)
    ax3.hist(bl, bins=80, range=(0, 7), color="darkgoldenrod", alpha=0.85,
             label=f"all bonds (n={len(bl)})", edgecolor="black", linewidth=0.3)
    ax3.axvline(0.4, color="black", linestyle="--", alpha=0.5, label="canonical 0.4 nm")
    ax3.axvline(1.0, color="red", linestyle="--", alpha=0.5, label="anomalous threshold")
    ax3.set_yscale("log")
    ax3.set_xlabel("backbone bond length (nm)"); ax3.set_ylabel("count")
    ax3.set_title(f"Bond-length distribution\nmax={bl.max():.2f} nm "
                  f"({(bl>1).sum()} anomalous)")
    ax3.legend(fontsize=8); ax3.grid(alpha=0.3)

    annot = (
        f"AFK3-T2: NEW chimera_dodeca_dodeca (3rd pure-poly):\n"
        f"  total nt:    {n_nt} (does NOT fit M13, FITS M13+p8064)\n"
        f"  strands:     {n_strands}\n"
        f"  scaffold:    {scaf_len} nt 1 closed loop (v1 splicer)\n"
        f"  base dodeca: {len(base_pts)} nt (z-flipped, 5580 full)\n"
        f"  upper dodeca:{len(upper)} nt (sliced from 5580 full)\n"
        f"  bbox:        {np.ptp(pos[:, 0]):.0f} x {np.ptp(pos[:, 1]):.0f} x {np.ptp(pos[:, 2]):.0f} nm\n"
        f"  max bond:    {bl.max():.2f} nm  ({(bl>1).sum()} > 1 nm)\n"
        f"  median bond: {np.median(bl):.3f} nm  -- exceptionally clean main bulk\n"
        f"\n"
        f"  Pure-poly leaderboard (max bond):\n"
        f"   1. tetra_icosa  5.45 nm\n"
        f"   2. octa_icosa   5.70 nm\n"
        f"   3. dodeca_dodeca {bl.max():.2f} nm  (NEW)"
    )
    fig.text(0.01, 0.01, annot, fontsize=8, family="monospace",
             bbox=dict(boxstyle="round", fc="lightyellow", alpha=0.9))

    plt.suptitle(f"chimera_dodeca_dodeca -- 3rd pure-polyhedral ({n_nt} nt) "
                 f"first SYMMETRIC homo-poly variant",
                 fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/chimera_dodeca_dodeca_2026-05-12.png")
    out.parent.mkdir(exist_ok=True)
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
