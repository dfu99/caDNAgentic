"""Render NEW chimera_cube_octa -- 8th pure-poly, surprise finding.

Cube base (2232 nt) + octa upper (1116 nt) via v1 splicer.

PREDICTED (per lesson #75): cube as BASE = no slicing penalty, octa
as UPPER = 4 EQUAL fragments at equator -> should be very clean.

ACTUAL: max bond 6.08 nm. WORSE than:
  - cube_icosa: 5.45 nm (cube as base, icosa upper)
  - octa_octa:  5.15 nm (octa as base, octa upper)
  - tetra_octa: 4.94 nm (tetra as base, octa upper)

So lesson #75 is INCOMPLETE. The base DOES affect splice quality
even when there's no slicing of the base. Two factors not yet
captured:

1. SIZE-MATCH: the base and upper fragments should have similar
   reach distance at the splice plane. tetra_octa (1380 + 1116, ratio
   1.24) is best. cube_octa (2232 + 1116, ratio 2.0) creates a
   reach mismatch.

2. BASE-EQUATOR-GEOMETRY: cube's z-flipped bottom has square faces
   meeting at edges (not vertices). The splice plane lands on a
   corner of one face. This produces local stretching that octa's
   triangular faces don't.

Refines lesson #75: base does matter for splice quality, but only
through the geometry it presents AT THE SPLICE PLANE, not through
its own internal slicing.
"""

from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401

OXDNA_NM = 0.8518
N_BASE = 2232  # full cube nt count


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
    base = Path("experiments/chimera_v0/iterations/chimera_cube_octa")
    n_nt, n_strands, rows = read_top(base / "chimera.top")
    pos = read_pos(base / "chimera.conf")
    cube = pos[:N_BASE]
    octa = pos[N_BASE:]
    _, scaf_len = Counter(r[0] for r in rows).most_common(1)[0]
    bl = bond_lengths(rows, pos)

    fig = plt.figure(figsize=(17, 6))
    ax1 = fig.add_subplot(141, projection="3d")
    ax1.scatter(cube[:, 0], cube[:, 1], cube[:, 2], s=2.0, c="tab:brown", alpha=0.85,
                label=f"cube base ({len(cube)} nt, z-flipped)")
    ax1.scatter(octa[:, 0], octa[:, 1], octa[:, 2], s=2.5, c="tab:olive", alpha=0.85,
                label=f"octa upper ({len(octa)} nt)")
    ax1.set_xlabel("x"); ax1.set_ylabel("y"); ax1.set_zlabel("z")
    ax1.set_title("chimera_cube_octa -- 3D view\n8th pure-poly, surprise finding")
    ax1.legend(loc="upper left", fontsize=8)
    ax1.view_init(elev=12, azim=30)
    rng = max(np.ptp(pos[:, 0]), np.ptp(pos[:, 1]), np.ptp(pos[:, 2])) / 2
    cx, cy, cz = pos[:, 0].mean(), pos[:, 1].mean(), pos[:, 2].mean()
    ax1.set_xlim(cx - rng, cx + rng); ax1.set_ylim(cy - rng, cy + rng); ax1.set_zlim(cz - rng, cz + rng)

    ax2 = fig.add_subplot(142)
    ax2.scatter(cube[:, 0], cube[:, 2], s=2.0, c="tab:brown", alpha=0.85, label="cube base")
    ax2.scatter(octa[:, 0], octa[:, 2], s=2.5, c="tab:olive", alpha=0.85, label="octa upper")
    ax2.set_xlabel("x (nm)"); ax2.set_ylabel("z (nm)"); ax2.set_aspect("equal")
    ax2.set_title("Side view (xz) -- cube + octa stacked")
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

    # Bases-with-octa-upper trend
    ax4 = fig.add_subplot(144)
    bases = ["tetra", "octa", "cube", "dodeca"]
    base_nts = [1380, 2232, 2232, 5580]
    max_bonds = [4.94, 5.15, 6.08, 6.05]
    colors = ["magenta", "tab:olive", "tab:brown", "darkgoldenrod"]
    bars = ax4.bar(bases, max_bonds, color=colors, alpha=0.85, edgecolor="black")
    for b, mb, n in zip(bars, max_bonds, base_nts):
        ax4.text(b.get_x() + b.get_width() / 2, mb + 0.05,
                 f"{mb:.2f}\n{n}nt", ha="center", fontsize=8)
    ax4.axhline(0.4, color="black", linestyle="--", alpha=0.5, label="canonical")
    ax4.set_ylabel("max backbone bond (nm)")
    ax4.set_title("Bases with octa upper\n(cube unexpectedly worse than dodeca!)")
    ax4.legend(fontsize=8); ax4.grid(axis="y", alpha=0.3)
    ax4.set_ylim(0, 7)

    annot = (
        f"NEW chimera_cube_octa (8th pure-poly, surprise finding):\n"
        f"  total nt:    {n_nt} (FITS M13)\n"
        f"  strands:     {n_strands}\n"
        f"  scaffold:    {scaf_len} nt 1 closed loop (v1 splicer)\n"
        f"  cube base:   {len(cube)} nt (z-flipped)\n"
        f"  octa upper:  {len(octa)} nt\n"
        f"  bbox:        {np.ptp(pos[:, 0]):.0f} x {np.ptp(pos[:, 1]):.0f} x {np.ptp(pos[:, 2]):.0f} nm\n"
        f"  max bond:    {bl.max():.2f} nm  ({(bl>1).sum()} > 1 nm)\n"
        f"  median bond: {np.median(bl):.3f} nm\n"
        f"\n"
        f"  REFINEMENT to lesson #75:\n"
        f"  Base does affect splice quality even without slicing,\n"
        f"  through the GEOMETRY IT PRESENTS AT THE SPLICE PLANE.\n"
        f"\n"
        f"  Bases with octa upper (max bond):\n"
        f"   tetra:  4.94 nm  (1380 nt, triangular faces -> clean)\n"
        f"   octa:   5.15 nm  (2232 nt, triangular faces -> clean)\n"
        f"   cube:   {bl.max():.2f} nm  (2232 nt, square faces -> stretching!) NEW\n"
        f"   dodeca: 6.05 nm  (5580 nt, pentagonal faces)"
    )
    fig.text(0.005, 0.005, annot, fontsize=8, family="monospace",
             bbox=dict(boxstyle="round", fc="lightyellow", alpha=0.9))

    plt.suptitle(f"chimera_cube_octa -- surprise: cube base WORSE than dodeca base ({n_nt} nt)\n"
                 f"max {bl.max():.2f} nm refines lesson #75",
                 fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/chimera_cube_octa_2026-05-12.png")
    out.parent.mkdir(exist_ok=True)
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
