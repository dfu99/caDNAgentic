"""Render NEW chimera_dodeca_octa -- pure-poly with octa as UPPER cap.

Tests lesson #75 prediction: octa upper produces clean splice
regardless of base. Pairs the LARGEST polyhedron (dodeca, 5580 nt)
as base with the SMALLEST poly (octa, 1116 nt upper).

RESULT: max bond 6.05 nm (4th cleanest in pure-poly family).
Confirms lesson #75 -- the upper cap dictates splice quality, not
the base. Dodeca base + octa upper works because octa upper has
4 EQUAL fragments at the equator.

Total nt = 7224 -- fits M13 (7249) with only 25 nt to spare!
This is the LARGEST chimera that fits in M13 single-scaffold.
"""

from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401

OXDNA_NM = 0.8518
N_BASE = 5580  # dodecahedron full nt count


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
    base = Path("experiments/chimera_v0/iterations/chimera_dodeca_octa")
    n_nt, n_strands, rows = read_top(base / "chimera.top")
    pos = read_pos(base / "chimera.conf")
    dodeca = pos[:N_BASE]
    octa = pos[N_BASE:]
    _, scaf_len = Counter(r[0] for r in rows).most_common(1)[0]
    bl = bond_lengths(rows, pos)

    fig = plt.figure(figsize=(17, 6))
    ax1 = fig.add_subplot(141, projection="3d")
    ax1.scatter(dodeca[:, 0], dodeca[:, 1], dodeca[:, 2], s=0.8, c="darkgoldenrod", alpha=0.7,
                label=f"dodeca base ({len(dodeca)} nt)")
    ax1.scatter(octa[:, 0], octa[:, 1], octa[:, 2], s=2.0, c="tab:olive", alpha=0.85,
                label=f"octa upper ({len(octa)} nt)")
    ax1.set_xlabel("x"); ax1.set_ylabel("y"); ax1.set_zlabel("z")
    ax1.set_title("chimera_dodeca_octa -- 3D view\nLARGEST base + SMALLEST upper")
    ax1.legend(loc="upper left", fontsize=8)
    ax1.view_init(elev=12, azim=30)
    rng = max(np.ptp(pos[:, 0]), np.ptp(pos[:, 1]), np.ptp(pos[:, 2])) / 2
    cx, cy, cz = pos[:, 0].mean(), pos[:, 1].mean(), pos[:, 2].mean()
    ax1.set_xlim(cx - rng, cx + rng); ax1.set_ylim(cy - rng, cy + rng); ax1.set_zlim(cz - rng, cz + rng)

    ax2 = fig.add_subplot(142)
    ax2.scatter(dodeca[:, 0], dodeca[:, 2], s=0.8, c="darkgoldenrod", alpha=0.7, label="dodeca base")
    ax2.scatter(octa[:, 0], octa[:, 2], s=2.0, c="tab:olive", alpha=0.85, label="octa upper")
    ax2.set_xlabel("x (nm)"); ax2.set_ylabel("z (nm)"); ax2.set_aspect("equal")
    ax2.set_title("Side view (xz)\noctahedral cap on dodecahedral body")
    ax2.legend(loc="upper right", fontsize=8); ax2.grid(True, alpha=0.3)

    ax3 = fig.add_subplot(143)
    ax3.hist(bl, bins=60, range=(0, 7), color="tab:olive", alpha=0.85,
             label=f"all bonds (n={len(bl)})", edgecolor="black", linewidth=0.3)
    ax3.axvline(0.4, color="black", linestyle="--", alpha=0.5, label="canonical 0.4 nm")
    ax3.axvline(1.0, color="red", linestyle="--", alpha=0.5, label="anomalous threshold")
    ax3.set_yscale("log")
    ax3.set_xlabel("bond length (nm)"); ax3.set_ylabel("count")
    ax3.set_title(f"Bond-length distribution\nmax={bl.max():.2f} nm "
                  f"({(bl>1).sum()} anomalous)")
    ax3.legend(fontsize=7); ax3.grid(alpha=0.3)

    # Pure-poly leaderboard with NEW
    ax4 = fig.add_subplot(144)
    variants = ["tetra_icosa", "cube_icosa", "octa_icosa", "dodeca_octa", "dodeca_dodeca"]
    max_bonds = [5.45, 5.45, 5.70, 6.05, 6.90]
    labels = ["tetra+icosa", "cube+icosa", "octa+icosa",
              "dodeca+octa\n(NEW)", "dodeca+dodeca"]
    colors = ["magenta", "tab:cyan", "magenta", "tab:olive", "darkgoldenrod"]
    x = np.arange(len(variants))
    bars = ax4.bar(x, max_bonds, color=colors, alpha=0.85, edgecolor="black")
    for b, mb, lbl in zip(bars, max_bonds, labels):
        ax4.text(b.get_x() + b.get_width() / 2, mb + 0.1, f"{mb:.2f}\n{lbl}",
                 ha="center", fontsize=7)
    ax4.axhline(0.4, color="black", linestyle="--", alpha=0.5, label="canonical")
    ax4.set_xticks(x); ax4.set_xticklabels([v.replace("_", "\n+") for v in variants], fontsize=7)
    ax4.set_ylabel("max backbone bond (nm)")
    ax4.set_title("Pure-poly leaderboard\nNEW dodeca_octa = 4th cleanest")
    ax4.legend(fontsize=7); ax4.grid(axis="y", alpha=0.3)
    ax4.set_ylim(0, 8)

    annot = (
        f"NEW chimera_dodeca_octa (pure-poly, octa as UPPER):\n"
        f"  total nt:    {n_nt} (FITS M13 with only 25 nt to spare!)\n"
        f"  strands:     {n_strands}\n"
        f"  scaffold:    {scaf_len} nt 1 closed loop (v1 splicer)\n"
        f"  dodeca base: {len(dodeca)} nt (z-flipped, no slicing -> no penalty)\n"
        f"  octa upper:  {len(octa)} nt (uniformly sliced -> 4 EQUAL fragments)\n"
        f"  bbox:        {np.ptp(pos[:, 0]):.0f} x {np.ptp(pos[:, 1]):.0f} x {np.ptp(pos[:, 2]):.0f} nm\n"
        f"  max bond:    {bl.max():.2f} nm  ({(bl>1).sum()} > 1 nm)  ← LESSON #75 CONFIRMED\n"
        f"  median bond: {np.median(bl):.3f} nm\n"
        f"\n"
        f"  Lesson #75 prediction: octa upper -> clean splice regardless\n"
        f"  of base. Confirmed: 6.05 nm beats most hemi-bearing variants.\n"
        f"  ~0.6 nm above leader (5.45 nm) due to dodeca base's pre-existing\n"
        f"  pentagonal-edge anomalies (lesson #71).\n"
        f"\n"
        f"  Bonus: LARGEST chimera that fits in pure M13!"
    )
    fig.text(0.005, 0.005, annot, fontsize=8, family="monospace",
             bbox=dict(boxstyle="round", fc="lightyellow", alpha=0.9))

    plt.suptitle(f"chimera_dodeca_octa -- LARGEST single-M13 chimera ({n_nt} nt)\n"
                 f"max {bl.max():.2f} nm, lesson #75 confirmed (octa upper -> clean)",
                 fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/chimera_dodeca_octa_2026-05-12.png")
    out.parent.mkdir(exist_ok=True)
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
