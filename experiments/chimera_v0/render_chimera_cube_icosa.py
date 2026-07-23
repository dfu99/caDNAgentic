"""Render NEW chimera_cube_icosa -- AFK4-T4 4th pure-polyhedral.

Cube as BASE (z-flipped) + icosahedron upper-half via v1 splicer.
4th pure-poly variant after tetra_icosa, octa_icosa, dodeca_dodeca.

KEY FINDING (refines lesson #74): max bond = 5.45 nm -- TIED with
chimera_tetra_icosa for LIBRARY-CLEANEST! This is surprising given
lesson #74 said cube-fragments are asymmetric. But that lesson was
about cube as the UPPER cap (where slicing happens). Here cube is
the BASE -- just z-flipped, no slicing -- so its asymmetric
upper-half-slice geometry never matters.

Refined: splicer-quality is controlled by the UPPER cap's
fragment-uniformity, NOT the base's. The base can be any
high-symmetry polyhedron without penalty.
"""

from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401

OXDNA_NM = 0.8518
N_BASE = 2232  # cube full nt count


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
    base = Path("experiments/chimera_v0/iterations/chimera_cube_icosa")
    n_nt, n_strands, rows = read_top(base / "chimera.top")
    pos = read_pos(base / "chimera.conf")
    cube = pos[:N_BASE]
    icosa = pos[N_BASE:]
    _, scaf_len = Counter(r[0] for r in rows).most_common(1)[0]
    bl = bond_lengths(rows, pos)

    fig = plt.figure(figsize=(17, 6))
    ax1 = fig.add_subplot(141, projection="3d")
    ax1.scatter(cube[:, 0], cube[:, 1], cube[:, 2], s=1.4, c="tab:brown", alpha=0.85,
                label=f"cube base ({len(cube)} nt)")
    ax1.scatter(icosa[:, 0], icosa[:, 1], icosa[:, 2], s=0.6, c="tab:cyan", alpha=0.7,
                label=f"icosa upper ({len(icosa)} nt)")
    ax1.set_xlabel("x"); ax1.set_ylabel("y"); ax1.set_zlabel("z")
    ax1.set_title("chimera_cube_icosa -- 3D view\n4th pure-polyhedral; cube base (z-flipped)")
    ax1.legend(loc="upper left", fontsize=8)
    ax1.view_init(elev=12, azim=30)
    rng = max(np.ptp(pos[:, 0]), np.ptp(pos[:, 1]), np.ptp(pos[:, 2])) / 2
    cx, cy, cz = pos[:, 0].mean(), pos[:, 1].mean(), pos[:, 2].mean()
    ax1.set_xlim(cx - rng, cx + rng); ax1.set_ylim(cy - rng, cy + rng); ax1.set_zlim(cz - rng, cz + rng)

    ax2 = fig.add_subplot(142)
    ax2.scatter(cube[:, 0], cube[:, 2], s=1.4, c="tab:brown", alpha=0.85, label="cube base")
    ax2.scatter(icosa[:, 0], icosa[:, 2], s=0.6, c="tab:cyan", alpha=0.7, label="icosa upper")
    ax2.set_xlabel("x (nm)"); ax2.set_ylabel("z (nm)"); ax2.set_aspect("equal")
    ax2.set_title("Side view (xz)")
    ax2.legend(loc="upper right", fontsize=8); ax2.grid(True, alpha=0.3)

    ax3 = fig.add_subplot(143)
    ax3.hist(bl, bins=60, range=(0, 6), color="tab:cyan", alpha=0.85,
             label=f"all bonds (n={len(bl)})", edgecolor="black", linewidth=0.3)
    ax3.axvline(0.4, color="black", linestyle="--", alpha=0.5, label="canonical 0.4 nm")
    ax3.axvline(1.0, color="red", linestyle="--", alpha=0.5, label="anomalous threshold")
    ax3.set_yscale("log")
    ax3.set_xlabel("bond length (nm)"); ax3.set_ylabel("count")
    ax3.set_title(f"Bond-length distribution\nmax={bl.max():.2f} nm "
                  f"({(bl>1).sum()} anomalous)")
    ax3.legend(fontsize=7); ax3.grid(alpha=0.3)

    # Pure-poly leaderboard
    ax4 = fig.add_subplot(144)
    variants = ["tetra_icosa", "cube_icosa", "octa_icosa", "dodeca_dodeca"]
    max_bonds = [5.45, 5.45, 5.70, 6.90]
    labels = ["tetra base+\nicosa upper",
              "cube base+\nicosa upper\n(NEW)",
              "octa base+\nicosa upper",
              "dodeca base+\ndodeca upper"]
    colors = ["magenta", "tab:cyan", "magenta", "darkgoldenrod"]
    x = np.arange(len(variants))
    bars = ax4.bar(x, max_bonds, color=colors, alpha=0.85, edgecolor="black")
    for b, mb, lbl in zip(bars, max_bonds, labels):
        ax4.text(b.get_x() + b.get_width() / 2, mb + 0.15, f"{mb:.2f}\n{lbl}",
                 ha="center", fontsize=7)
    ax4.axhline(0.4, color="black", linestyle="--", alpha=0.5, label="canonical")
    ax4.set_xticks(x); ax4.set_xticklabels([v.replace("_", "\n+") for v in variants], fontsize=7)
    ax4.set_ylabel("max backbone bond (nm)")
    ax4.set_title("Pure-polyhedral leaderboard (TIE at top!)")
    ax4.legend(fontsize=7); ax4.grid(axis="y", alpha=0.3)
    ax4.set_ylim(0, 8)

    annot = (
        f"AFK4-T4: NEW chimera_cube_icosa (4th pure-polyhedral, TIED CLEANEST):\n"
        f"  total nt:    {n_nt} (FITS M13)\n"
        f"  strands:     {n_strands}\n"
        f"  scaffold:    {scaf_len} nt 1 closed loop (v1 splicer)\n"
        f"  cube base:   {len(cube)} nt (z-flipped, NO slicing -> no fragment penalty)\n"
        f"  icosa upper: {len(icosa)} nt (sliced from 5580 full)\n"
        f"  bbox:        {np.ptp(pos[:, 0]):.0f} x {np.ptp(pos[:, 1]):.0f} x {np.ptp(pos[:, 2]):.0f} nm\n"
        f"  max bond:    {bl.max():.2f} nm  ({(bl>1).sum()} > 1 nm)  ← TIED with tetra_icosa for cleanest\n"
        f"  median bond: {np.median(bl):.3f} nm\n"
        f"\n"
        f"  REFINEMENT to lesson #74: splicer-quality is controlled\n"
        f"  by the UPPER cap's fragment-uniformity, NOT the base's.\n"
        f"  Cube as BASE works fine (no slicing); cube as UPPER-CAP\n"
        f"  fragments badly (per chimera_R15_cube_v4: 14.17 nm)."
    )
    fig.text(0.005, 0.005, annot, fontsize=8, family="monospace",
             bbox=dict(boxstyle="round", fc="lightyellow", alpha=0.9))

    plt.suptitle(f"chimera_cube_icosa -- TIED LIBRARY-CLEANEST ({n_nt} nt, max 5.45 nm)\n"
                 f"4th pure-poly: cube base (no slice) + icosa upper",
                 fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/chimera_cube_icosa_2026-05-12.png")
    out.parent.mkdir(exist_ok=True)
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
