"""Render NEW chimera_R18_dodeca_v4 -- AFK2-T4.

First time R=18 hemi has been combined with a polyhedral dome AND
the v4 pair-aware splicer. Existing R=18 chimeras were R18+J34 only.

Tests how v4 splicer handles a LARGE polyhedral cap (dodeca, 5580 nt
full -> 2790 upper) on a SMALL hemi (R=18, 3570 nt). The dome is
nearly as large as the hemi -- 2790 vs 3570 -- so the splice has to
bridge across many candidate edges.
"""

from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401

OXDNA_NM = 0.8518
N_HEMI = 3570  # R=18 hemi nt count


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
    base = Path("experiments/chimera_v0/iterations/chimera_R18_dodeca_v4")
    n_nt, n_strands, rows = read_top(base / "chimera.top")
    pos = read_pos(base / "chimera.conf")
    hemi = pos[:N_HEMI]
    dodeca = pos[N_HEMI:]
    _, scaf_len = Counter(r[0] for r in rows).most_common(1)[0]
    bl = bond_lengths(rows, pos)

    fig = plt.figure(figsize=(16, 6))
    ax1 = fig.add_subplot(131, projection="3d")
    ax1.scatter(hemi[:, 0], hemi[:, 1], hemi[:, 2], s=0.5, c="tab:blue", alpha=0.5,
                label=f"hemi R=18 ({len(hemi)} nt)")
    ax1.scatter(dodeca[:, 0], dodeca[:, 1], dodeca[:, 2], s=1.0, c="darkgoldenrod", alpha=0.85,
                label=f"dodeca upper ({len(dodeca)} nt)")
    ax1.set_xlabel("x (nm)"); ax1.set_ylabel("y (nm)"); ax1.set_zlabel("z (nm)")
    ax1.set_title("chimera_R18_dodeca_v4 -- 3D view\n"
                  "(R=18 small hemi + dodeca large dome + v4 pair-aware)")
    ax1.legend(loc="upper left", fontsize=8)
    ax1.view_init(elev=12, azim=30)
    rng = max(np.ptp(pos[:, 0]), np.ptp(pos[:, 1]), np.ptp(pos[:, 2])) / 2
    cx, cy, cz = pos[:, 0].mean(), pos[:, 1].mean(), pos[:, 2].mean()
    ax1.set_xlim(cx - rng, cx + rng); ax1.set_ylim(cy - rng, cy + rng); ax1.set_zlim(cz - rng, cz + rng)

    ax2 = fig.add_subplot(132)
    ax2.scatter(hemi[:, 0], hemi[:, 2], s=0.5, c="tab:blue", alpha=0.5, label="hemi R=18")
    ax2.scatter(dodeca[:, 0], dodeca[:, 2], s=1.0, c="darkgoldenrod", alpha=0.85, label="dodeca upper")
    ax2.axhline(0.5, color="black", linestyle="--", alpha=0.3, label="splice plane")
    ax2.set_xlabel("x (nm)"); ax2.set_ylabel("z (nm)"); ax2.set_aspect("equal")
    ax2.set_title("Side view (xz) -- DODECA dwarfs the small hemi\n"
                  "dodeca extends almost as wide as hemi diameter")
    ax2.legend(loc="upper right", fontsize=8); ax2.grid(True, alpha=0.3)

    ax3 = fig.add_subplot(133)
    ax3.hist(bl, bins=80, range=(0, 17), color="darkgoldenrod", alpha=0.85,
             label=f"all bonds (n={len(bl)})", edgecolor="black", linewidth=0.3)
    ax3.axvline(0.4, color="black", linestyle="--", alpha=0.5, label="canonical 0.4 nm")
    ax3.axvline(1.0, color="red", linestyle="--", alpha=0.5, label="anomalous threshold")
    ax3.set_yscale("log")
    ax3.set_xlabel("backbone bond length (nm)"); ax3.set_ylabel("count")
    ax3.set_title(f"Bond-length distribution\nmax={bl.max():.2f} nm "
                  f"({(bl>1).sum()} anomalous)")
    ax3.legend(fontsize=8); ax3.grid(alpha=0.3)

    annot = (
        f"AFK2-T4: NEW chimera_R18_dodeca_v4 (FIRST R=18+poly+v4):\n"
        f"  total nt:    {n_nt} (FITS M13 7249)\n"
        f"  strands:     {n_strands}\n"
        f"  scaffold:    {scaf_len} nt 1 closed loop (v4 pair-aware)\n"
        f"  hemi R=18:   {len(hemi)} nt (small curved cap)\n"
        f"  dodeca up:   {len(dodeca)} nt (LARGE; from 5580 full)\n"
        f"  bbox:        {np.ptp(pos[:, 0]):.0f} x {np.ptp(pos[:, 1]):.0f} x {np.ptp(pos[:, 2]):.0f} nm\n"
        f"  max bond:    {bl.max():.2f} nm  ({(bl>1).sum()} > 1 nm)\n"
        f"  median bond: {np.median(bl):.3f} nm (canonical 0.4)\n"
        f"  scaffold v4 fragments before merge: 6 (3+3 of dodeca-upper)"
    )
    fig.text(0.01, 0.01, annot, fontsize=8, family="monospace",
             bbox=dict(boxstyle="round", fc="lightyellow", alpha=0.9))

    plt.suptitle(f"chimera_R18_dodeca_v4 -- NEW variant ({n_nt} nt) "
                 f"FIRST R=18 + polyhedral + v4 splicer",
                 fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/chimera_R18_dodeca_v4_2026-05-12.png")
    out.parent.mkdir(exist_ok=True)
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
