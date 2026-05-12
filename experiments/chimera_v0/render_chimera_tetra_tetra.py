"""Render NEW chimera_tetra_tetra -- AFK5-T2, smallest pure-poly possible.

7th pure-polyhedral chimera. Tetra base (1380 nt) + tetra upper-half.

NEW SMALLEST CHIMERA IN LIBRARY: 1857 nt (was 2760 with tetra_octa).
NEW SMALLEST STRAND COUNT: 15 (was 23).

Stats:
  total nt:    1857  -- LIBRARY SMALLEST
  strands:     15    -- LIBRARY SMALLEST
  scaffold:    1056 nt 1 closed loop  (v1 splicer)
  bbox:        17.3 x 20.0 x 30.9 nm
  max bond:    5.10 nm (81 anomalous > 1 nm)
  median bond: 0.364 nm

Slightly higher max bond than tetra_octa (4.94 nm). Why?
- tetra_TETRA: upper is tetra -> only 3 fragments per slice (3 triangular faces)
- tetra_OCTA: upper is octa  -> 4 EQUAL fragments per slice
The 4-equal fragments (octa) wrap the splice equator more uniformly
than 3 fragments (tetra), giving slightly cleaner splice.

Still the SMALLEST clean chimera in the library. Useful as a unit cell
for higher-order assembly or for solving the smallest possible
hemi+dome+splice DNA origami.
"""

from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401

OXDNA_NM = 0.8518
N_BASE = 1380  # full tetra nt count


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
    base = Path("experiments/chimera_v0/iterations/chimera_tetra_tetra")
    n_nt, n_strands, rows = read_top(base / "chimera.top")
    pos = read_pos(base / "chimera.conf")
    tetra_base = pos[:N_BASE]
    tetra_upper = pos[N_BASE:]
    _, scaf_len = Counter(r[0] for r in rows).most_common(1)[0]
    bl = bond_lengths(rows, pos)

    fig = plt.figure(figsize=(17, 6))
    ax1 = fig.add_subplot(141, projection="3d")
    ax1.scatter(tetra_base[:, 0], tetra_base[:, 1], tetra_base[:, 2], s=2.5, c="darkmagenta", alpha=0.85,
                label=f"tetra base ({len(tetra_base)} nt, z-flipped)")
    ax1.scatter(tetra_upper[:, 0], tetra_upper[:, 1], tetra_upper[:, 2], s=2.5, c="magenta", alpha=0.85,
                label=f"tetra upper ({len(tetra_upper)} nt)")
    ax1.set_xlabel("x"); ax1.set_ylabel("y"); ax1.set_zlabel("z")
    ax1.set_title("chimera_tetra_tetra -- 3D view\nLIBRARY SMALLEST chimera (1857 nt)")
    ax1.legend(loc="upper left", fontsize=8)
    ax1.view_init(elev=12, azim=30)
    rng = max(np.ptp(pos[:, 0]), np.ptp(pos[:, 1]), np.ptp(pos[:, 2])) / 2
    cx, cy, cz = pos[:, 0].mean(), pos[:, 1].mean(), pos[:, 2].mean()
    ax1.set_xlim(cx - rng, cx + rng); ax1.set_ylim(cy - rng, cy + rng); ax1.set_zlim(cz - rng, cz + rng)

    ax2 = fig.add_subplot(142)
    ax2.scatter(tetra_base[:, 0], tetra_base[:, 2], s=2.5, c="darkmagenta", alpha=0.85, label="tetra base")
    ax2.scatter(tetra_upper[:, 0], tetra_upper[:, 2], s=2.5, c="magenta", alpha=0.85, label="tetra upper")
    ax2.set_xlabel("x (nm)"); ax2.set_ylabel("z (nm)"); ax2.set_aspect("equal")
    ax2.set_title("Side view (xz) -- TINIEST chimera ever\n17 x 20 x 31 nm")
    ax2.legend(loc="upper right", fontsize=8); ax2.grid(True, alpha=0.3)

    ax3 = fig.add_subplot(143)
    ax3.hist(bl, bins=60, range=(0, 5.5), color="magenta", alpha=0.85,
             label=f"all bonds (n={len(bl)})", edgecolor="black", linewidth=0.3)
    ax3.axvline(0.4, color="black", linestyle="--", alpha=0.5, label="canonical 0.4 nm")
    ax3.axvline(1.0, color="red", linestyle="--", alpha=0.5, label="anomalous threshold")
    ax3.set_yscale("log")
    ax3.set_xlabel("bond length (nm)"); ax3.set_ylabel("count")
    ax3.set_title(f"Bond-length distribution\nmax={bl.max():.2f} nm "
                  f"({(bl>1).sum()} anomalous)")
    ax3.legend(fontsize=7); ax3.grid(alpha=0.3)

    # Updated pure-poly leaderboard with NEW
    ax4 = fig.add_subplot(144)
    variants = ["tetra_octa", "tetra_tetra", "octa_octa", "tetra_icosa",
                "octa_icosa", "dodeca_octa", "dodeca_dodeca"]
    max_bonds = [4.94, 5.10, 5.15, 5.45, 5.70, 6.05, 6.90]
    nts = [2760, 1857, 3876, 5138, 6254, 7224, 9690]
    colors = ["red", "magenta", "tab:olive", "magenta", "magenta", "tab:olive", "darkgoldenrod"]
    x = np.arange(len(variants))
    bars = ax4.bar(x, max_bonds, color=colors, alpha=0.85, edgecolor="black")
    for b, mb, nt in zip(bars, max_bonds, nts):
        ax4.text(b.get_x() + b.get_width() / 2, mb + 0.05, f"{mb:.2f}\n{nt}",
                 ha="center", fontsize=6)
    ax4.axhline(0.4, color="black", linestyle="--", alpha=0.5, label="canonical")
    ax4.set_xticks(x)
    ax4.set_xticklabels([v.replace("_", "\n+") for v in variants], fontsize=6, rotation=0)
    ax4.set_ylabel("max backbone bond (nm)")
    ax4.set_title("Pure-poly leaderboard\ntetra_tetra = SMALLEST + 2nd-cleanest")
    ax4.legend(fontsize=7); ax4.grid(axis="y", alpha=0.3)
    ax4.set_ylim(0, 8)

    annot = (
        f"NEW chimera_tetra_tetra (7th pure-poly, smallest possible):\n"
        f"  total nt:    {n_nt}  -- NEW LIBRARY SMALLEST\n"
        f"  strands:     {n_strands}    -- NEW LIBRARY SMALLEST\n"
        f"  scaffold:    {scaf_len} nt 1 closed loop (v1 splicer)\n"
        f"  bbox:        {np.ptp(pos[:, 0]):.0f} x {np.ptp(pos[:, 1]):.0f} x {np.ptp(pos[:, 2]):.0f} nm\n"
        f"  max bond:    {bl.max():.2f} nm  ({(bl>1).sum()} > 1 nm)\n"
        f"  median bond: {np.median(bl):.3f} nm\n"
        f"\n"
        f"  Why slightly higher than tetra_octa (4.94 nm)?\n"
        f"   tetra UPPER produces only 3 fragments per slice\n"
        f"   octa UPPER produces 4 EQUAL fragments per slice\n"
        f"   4-equal arcs wrap equator more uniformly than 3.\n"
        f"\n"
        f"  Still the smallest CLEAN chimera in the library.\n"
        f"  Useful: unit cell for higher-order assembly,\n"
        f"  or for solving the minimal hemi+dome+splice problem."
    )
    fig.text(0.005, 0.005, annot, fontsize=8, family="monospace",
             bbox=dict(boxstyle="round", fc="lightyellow", alpha=0.9))

    plt.suptitle(f"chimera_tetra_tetra -- LIBRARY SMALLEST ({n_nt} nt, max {bl.max():.2f} nm)\n"
                 f"7th pure-poly, homo-tetra symmetric",
                 fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/chimera_tetra_tetra_2026-05-12.png")
    out.parent.mkdir(exist_ok=True)
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
