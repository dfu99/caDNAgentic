"""Render NEW chimera_dodeca_cube -- AFK8-T1, refines lesson #85.

14th pure-poly. Dodeca (5-fold, 20 vert) + cube (4-frag) upper.
Per lesson #85, slack=16 should be in regime C (recovery to ~7 nm).

ACTUAL: max bond 15.30 nm. Lesson #85 PARTIAL FAILURE for cube upper.

So regime C is FRAGMENT-COUNT-DEPENDENT. For tetra (3-frag) upper,
dodeca (20 vert) recovers because 3 fragments fit within one
pentagonal face (~72° each). For cube (4-frag) upper, 4 fragments
cannot fit in one face -- must cross boundaries -- penalty stays high.

Stats:
  total nt:    6704 (FITS M13)
  strands:     66
  scaffold:    2905 nt 1 closed loop
  bbox:        40.0 x 40.4 x 52.4 nm
  max bond:    15.30 nm  (290 anomalous > 1 nm)
  median bond: 0.364 nm

Refined regime C: only works when upper-fragment-count <= base-face-vertices.
Pentagon has 5 vertices, so up to 5 fragments could fit -- but actually
fragments need DISTANCE between them, so closer to 3 max.
"""

from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401

OXDNA_NM = 0.8518
N_BASE = 5580  # dodeca full nt count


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
    base = Path("experiments/chimera_v0/iterations/chimera_dodeca_cube")
    n_nt, n_strands, rows = read_top(base / "chimera.top")
    pos = read_pos(base / "chimera.conf")
    dodeca = pos[:N_BASE]
    cube = pos[N_BASE:]
    _, scaf_len = Counter(r[0] for r in rows).most_common(1)[0]
    bl = bond_lengths(rows, pos)

    fig = plt.figure(figsize=(17, 6))
    ax1 = fig.add_subplot(141, projection="3d")
    ax1.scatter(dodeca[:, 0], dodeca[:, 1], dodeca[:, 2], s=1.0, c="darkgoldenrod", alpha=0.7,
                label=f"dodeca base ({len(dodeca)} nt, 5-fold/20 vert)")
    ax1.scatter(cube[:, 0], cube[:, 1], cube[:, 2], s=2.0, c="tab:brown", alpha=0.85,
                label=f"cube upper ({len(cube)} nt, 4-frag)")
    ax1.set_xlabel("x"); ax1.set_ylabel("y"); ax1.set_zlabel("z")
    ax1.set_title("chimera_dodeca_cube -- 3D view\nslack=16 mismatch but cube upper fails recovery")
    ax1.legend(loc="upper left", fontsize=8)
    ax1.view_init(elev=12, azim=30)
    rng = max(np.ptp(pos[:, 0]), np.ptp(pos[:, 1]), np.ptp(pos[:, 2])) / 2
    cx, cy, cz = pos[:, 0].mean(), pos[:, 1].mean(), pos[:, 2].mean()
    ax1.set_xlim(cx - rng, cx + rng); ax1.set_ylim(cy - rng, cy + rng); ax1.set_zlim(cz - rng, cz + rng)

    ax2 = fig.add_subplot(142)
    ax2.scatter(dodeca[:, 0], dodeca[:, 2], s=1.0, c="darkgoldenrod", alpha=0.7, label="dodeca")
    ax2.scatter(cube[:, 0], cube[:, 2], s=2.0, c="tab:brown", alpha=0.85, label="cube")
    ax2.set_xlabel("x (nm)"); ax2.set_ylabel("z (nm)"); ax2.set_aspect("equal")
    ax2.set_title("Side view (xz)")
    ax2.legend(loc="upper right", fontsize=8); ax2.grid(True, alpha=0.3)

    ax3 = fig.add_subplot(143)
    ax3.hist(bl, bins=60, range=(0, 16), color="tab:brown", alpha=0.85,
             label=f"all bonds (n={len(bl)})", edgecolor="black", linewidth=0.3)
    ax3.axvline(0.4, color="black", linestyle="--", alpha=0.5, label="canonical 0.4 nm")
    ax3.axvline(1.0, color="red", linestyle="--", alpha=0.5, label="anomalous threshold")
    ax3.set_yscale("log")
    ax3.set_xlabel("bond length (nm)"); ax3.set_ylabel("count")
    ax3.set_title(f"Bond-length distribution\nmax={bl.max():.2f} nm "
                  f"({(bl>1).sum()} anomalous)")
    ax3.legend(fontsize=7); ax3.grid(alpha=0.3)

    # Regime C test: tetra upper recovers, cube upper does NOT
    ax4 = fig.add_subplot(144)
    cases = ["dodeca\n+tetra(3-frag)\nslack 17",
             "dodeca\n+cube(4-frag)\nslack 16\n(NEW)"]
    max_bonds = [7.71, 15.30]
    colors = ["darkgoldenrod", "tab:brown"]
    bars = ax4.bar([0, 1], max_bonds, color=colors, alpha=0.85, edgecolor="black")
    for i, (b, mb) in enumerate(zip(bars, max_bonds)):
        ax4.text(b.get_x() + b.get_width() / 2, mb + 0.3, f"{mb:.2f} nm",
                 ha="center", fontsize=10, fontweight="bold")
    ax4.axhline(0.4, color="black", linestyle="--", alpha=0.5, label="canonical")
    ax4.set_xticks([0, 1]); ax4.set_xticklabels(cases, fontsize=8)
    ax4.set_ylabel("max backbone bond (nm)")
    ax4.set_title("Regime C test on dodeca base\n(works for 3-frag, fails for 4-frag)")
    ax4.legend(fontsize=8); ax4.grid(axis="y", alpha=0.3)
    ax4.set_ylim(0, 17)

    annot = (
        f"NEW chimera_dodeca_cube (V7 + override, lesson #85 test):\n"
        f"  total nt:    {n_nt} (FITS M13)\n"
        f"  strands:     {n_strands}\n"
        f"  scaffold:    {scaf_len} nt 1 closed loop (V7 picked v4)\n"
        f"  dodeca base: {len(dodeca)} nt (5-fold, 20 vert)\n"
        f"  cube upper:  {len(cube)} nt (4 fragments)\n"
        f"  bbox:        {np.ptp(pos[:, 0]):.0f} x {np.ptp(pos[:, 1]):.0f} x {np.ptp(pos[:, 2]):.0f} nm\n"
        f"  max bond:    {bl.max():.2f} nm  ({(bl>1).sum()} > 1 nm)\n"
        f"  median bond: {np.median(bl):.3f} nm\n"
        f"\n"
        f"  REGIME C TEST FAILED for 4-frag upper:\n"
        f"   dodeca + tetra(3-frag) slack=17:  7.71 nm  ✓ regime C\n"
        f"   dodeca + cube (4-frag) slack=16: {bl.max():.2f} nm  ✗ NEW (failure)\n"
        f"\n"
        f"  Refined: regime C works only when upper-fragment-count\n"
        f"  fits within ONE base face's vertex count (~3-5 max).\n"
        f"  3 fragments fit in pentagon (5 vertices); 4 fragments\n"
        f"  must cross face boundaries."
    )
    fig.text(0.005, 0.005, annot, fontsize=8, family="monospace",
             bbox=dict(boxstyle="round", fc="lightyellow", alpha=0.9))

    plt.suptitle(f"chimera_dodeca_cube -- regime C FAILS for 4-frag upper ({n_nt} nt, max {bl.max():.2f} nm)",
                 fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/chimera_dodeca_cube_2026-05-12.png")
    out.parent.mkdir(exist_ok=True)
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
