"""Render NEW chimera_cube_cube -- AFK9-T1, lesson #88.

16th pure-poly. Cube + cube symmetric homo (matched 4+4).

Per lesson #87, matched-fold should give regime A (~5 nm). ACTUAL: 12.15 nm.

Reveals cube's asymmetric upper-half slice [265, 89, 89, 89] (lesson #74)
still causes splice penalty even when MATCHED to 4-fold cube base.

Comparison of matched homo-poly:
  tetra_tetra  (3+3): 5.10 nm  ✓ regime A clean
  octa_octa    (4+4): 5.15 nm  ✓ regime A clean
  cube_cube    (4+4): 12.15 nm ✗ NEW (cube upper fragments asymmetric)
  dodeca_dodeca(5+5): 6.90 nm  ✓ regime A clean

Refines lesson #87: matched-fold is necessary but NOT SUFFICIENT.
Upper-cap fragment-length-uniformity (lesson #74) still applies.
Cube upper has bimodal fragments [1 long + 3 short] -- the long
arc forces a long bridge regardless of base fold.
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
    base = Path("experiments/chimera_v0/iterations/chimera_cube_cube")
    n_nt, n_strands, rows = read_top(base / "chimera.top")
    pos = read_pos(base / "chimera.conf")
    cube_b = pos[:N_BASE]
    cube_u = pos[N_BASE:]
    _, scaf_len = Counter(r[0] for r in rows).most_common(1)[0]
    bl = bond_lengths(rows, pos)

    fig = plt.figure(figsize=(17, 6))
    ax1 = fig.add_subplot(141, projection="3d")
    ax1.scatter(cube_b[:, 0], cube_b[:, 1], cube_b[:, 2], s=1.5, c="saddlebrown", alpha=0.85,
                label=f"cube base ({len(cube_b)} nt)")
    ax1.scatter(cube_u[:, 0], cube_u[:, 1], cube_u[:, 2], s=1.5, c="tab:brown", alpha=0.85,
                label=f"cube upper ({len(cube_u)} nt)")
    ax1.set_xlabel("x"); ax1.set_ylabel("y"); ax1.set_zlabel("z")
    ax1.set_title("chimera_cube_cube -- 3D view\nmatched 4+4 BUT asymmetric fragments")
    ax1.legend(loc="upper left", fontsize=8)
    ax1.view_init(elev=12, azim=30)
    rng = max(np.ptp(pos[:, 0]), np.ptp(pos[:, 1]), np.ptp(pos[:, 2])) / 2
    cx, cy, cz = pos[:, 0].mean(), pos[:, 1].mean(), pos[:, 2].mean()
    ax1.set_xlim(cx - rng, cx + rng); ax1.set_ylim(cy - rng, cy + rng); ax1.set_zlim(cz - rng, cz + rng)

    ax2 = fig.add_subplot(142)
    ax2.scatter(cube_b[:, 0], cube_b[:, 2], s=1.5, c="saddlebrown", alpha=0.85, label="base")
    ax2.scatter(cube_u[:, 0], cube_u[:, 2], s=1.5, c="tab:brown", alpha=0.85, label="upper")
    ax2.set_xlabel("x (nm)"); ax2.set_ylabel("z (nm)"); ax2.set_aspect("equal")
    ax2.set_title("Side view (xz)")
    ax2.legend(loc="upper right", fontsize=8); ax2.grid(True, alpha=0.3)

    ax3 = fig.add_subplot(143)
    ax3.hist(bl, bins=60, range=(0, 13), color="tab:brown", alpha=0.85,
             label=f"all bonds (n={len(bl)})", edgecolor="black", linewidth=0.3)
    ax3.axvline(0.4, color="black", linestyle="--", alpha=0.5, label="canonical 0.4 nm")
    ax3.axvline(1.0, color="red", linestyle="--", alpha=0.5, label="anomalous threshold")
    ax3.set_yscale("log")
    ax3.set_xlabel("bond length (nm)"); ax3.set_ylabel("count")
    ax3.set_title(f"Bond-length distribution\nmax={bl.max():.2f} nm "
                  f"({(bl>1).sum()} anomalous)")
    ax3.legend(fontsize=7); ax3.grid(alpha=0.3)

    # Matched homo-poly comparison
    ax4 = fig.add_subplot(144)
    cases = ["tetra+tetra\n(3+3 tri)", "octa+octa\n(4+4 tri)",
             "cube+cube\n(4+4 SQ)\n(NEW)", "dodeca+dodeca\n(5+5 pent)"]
    max_bonds = [5.10, 5.15, 12.15, 6.90]
    upper_frags = ["[3 EQ]", "[4 EQ]", "[1L+3sh]", "[3+3 bimodal]"]
    colors = ["magenta", "tab:olive", "tab:brown", "darkgoldenrod"]
    bars = ax4.bar(range(4), max_bonds, color=colors, alpha=0.85, edgecolor="black")
    for b, mb, fr in zip(bars, max_bonds, upper_frags):
        ax4.text(b.get_x() + b.get_width() / 2, mb + 0.2,
                 f"{mb:.2f}\n{fr}", ha="center", fontsize=8)
    ax4.axhline(0.4, color="black", linestyle="--", alpha=0.5, label="canonical")
    ax4.set_xticks(range(4)); ax4.set_xticklabels(cases, fontsize=8)
    ax4.set_ylabel("max backbone bond (nm)")
    ax4.set_title("Matched homo-poly: fragment uniformity matters\n(cube fails despite matched 4+4)")
    ax4.legend(fontsize=8); ax4.grid(axis="y", alpha=0.3)
    ax4.set_ylim(0, 14)

    annot = (
        f"NEW chimera_cube_cube (16th pure-poly, lesson #88):\n"
        f"  total nt:    {n_nt} (FITS M13)\n"
        f"  strands:     {n_strands}\n"
        f"  scaffold:    {scaf_len} nt 1 closed loop (V7 picked v4)\n"
        f"  cube base:   {len(cube_b)} nt (4-fold, 8 vert)\n"
        f"  cube upper:  {len(cube_u)} nt (4 fragments [265,89,89,89])\n"
        f"  bbox:        {np.ptp(pos[:, 0]):.0f} x {np.ptp(pos[:, 1]):.0f} x {np.ptp(pos[:, 2]):.0f} nm\n"
        f"  max bond:    {bl.max():.2f} nm  ({(bl>1).sum()} > 1 nm)\n"
        f"  median bond: {np.median(bl):.3f} nm\n"
        f"\n"
        f"  Matched homo-poly comparison:\n"
        f"   tetra+tetra (3+3): 5.10 nm  ← regime A works\n"
        f"   octa+octa   (4+4): 5.15 nm  ← regime A works\n"
        f"   cube+cube   (4+4): {bl.max():.2f} nm  ← NEW (regime A FAILS)\n"
        f"   dodeca+dodeca(5+5): 6.90 nm  ← regime A works\n"
        f"\n"
        f"  Lesson #88: matched-fold is NOT SUFFICIENT.\n"
        f"  Cube's bimodal upper-fragments [1L+3sh] (lesson #74) still\n"
        f"  cause penalty even when base is matched."
    )
    fig.text(0.005, 0.005, annot, fontsize=8, family="monospace",
             bbox=dict(boxstyle="round", fc="lightyellow", alpha=0.9))

    plt.suptitle(f"chimera_cube_cube -- matched 4+4 BUT cube fails ({n_nt} nt, max {bl.max():.2f} nm)\n"
                 f"fragment-uniformity overrides fold-match",
                 fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/chimera_cube_cube_2026-05-12.png")
    out.parent.mkdir(exist_ok=True)
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
