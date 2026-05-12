"""Render NEW chimera_cube_tetra -- AFK7 mismatch curve datapoint.

13th pure-poly. Cube (4-fold, 8 vert) + tetra (3-frag) via V7 with
override. Fills slack=5 datapoint in the mismatch-vs-max-bond curve.

Stats: 2709 nt, 30 strands, max bond 12.62 nm.

REVEALS NON-MONOTONIC slack vs max-bond curve:

  base      slack   max bond
  tetra      1     5.10  ← FOLD-MATCHED (best)
  octa       3    11.35
  cube       5    12.62  ← NEW (peak penalty!)
  icosa      9    11.14
  dodeca    17     7.71  ← high-slack also good

The curve is NOT monotonic. Low slack (matched) is best, high
slack (>15) is also good, but mid-slack (3-9) is the WORST regime.

Refines lesson #82+#83: it's not just "more slack = better." There's
a worst-case in the middle where splicer has too many candidates
to find a clean mapping but not enough to find a canonical-distance
landing. Likely related to face-angular-extent: dodeca pentagonal
faces span ~72° each, allowing 3 tetra fragments to all land within
one pentagonal arc; icosa/cube smaller faces force fragments to
cross face boundaries.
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
    base = Path("experiments/chimera_v0/iterations/chimera_cube_tetra")
    n_nt, n_strands, rows = read_top(base / "chimera.top")
    pos = read_pos(base / "chimera.conf")
    cube = pos[:N_BASE]
    tetra = pos[N_BASE:]
    _, scaf_len = Counter(r[0] for r in rows).most_common(1)[0]
    bl = bond_lengths(rows, pos)

    fig = plt.figure(figsize=(17, 6))
    ax1 = fig.add_subplot(141, projection="3d")
    ax1.scatter(cube[:, 0], cube[:, 1], cube[:, 2], s=1.5, c="tab:brown", alpha=0.85,
                label=f"cube base ({len(cube)} nt, 4-fold/8 vert)")
    ax1.scatter(tetra[:, 0], tetra[:, 1], tetra[:, 2], s=2.5, c="magenta", alpha=0.85,
                label=f"tetra upper ({len(tetra)} nt, 3-frag)")
    ax1.set_xlabel("x"); ax1.set_ylabel("y"); ax1.set_zlabel("z")
    ax1.set_title("chimera_cube_tetra -- 3D view\nslack=5 datapoint (4-fold + 3-frag)")
    ax1.legend(loc="upper left", fontsize=8)
    ax1.view_init(elev=12, azim=30)
    rng = max(np.ptp(pos[:, 0]), np.ptp(pos[:, 1]), np.ptp(pos[:, 2])) / 2
    cx, cy, cz = pos[:, 0].mean(), pos[:, 1].mean(), pos[:, 2].mean()
    ax1.set_xlim(cx - rng, cx + rng); ax1.set_ylim(cy - rng, cy + rng); ax1.set_zlim(cz - rng, cz + rng)

    ax2 = fig.add_subplot(142)
    ax2.scatter(cube[:, 0], cube[:, 2], s=1.5, c="tab:brown", alpha=0.85, label="cube")
    ax2.scatter(tetra[:, 0], tetra[:, 2], s=2.5, c="magenta", alpha=0.85, label="tetra")
    ax2.set_xlabel("x (nm)"); ax2.set_ylabel("z (nm)"); ax2.set_aspect("equal")
    ax2.set_title("Side view (xz)")
    ax2.legend(loc="upper right", fontsize=8); ax2.grid(True, alpha=0.3)

    ax3 = fig.add_subplot(143)
    ax3.hist(bl, bins=60, range=(0, 13.5), color="magenta", alpha=0.85,
             label=f"all bonds (n={len(bl)})", edgecolor="black", linewidth=0.3)
    ax3.axvline(0.4, color="black", linestyle="--", alpha=0.5, label="canonical 0.4 nm")
    ax3.axvline(1.0, color="red", linestyle="--", alpha=0.5, label="anomalous threshold")
    ax3.set_yscale("log")
    ax3.set_xlabel("bond length (nm)"); ax3.set_ylabel("count")
    ax3.set_title(f"Bond-length distribution\nmax={bl.max():.2f} nm "
                  f"({(bl>1).sum()} anomalous)")
    ax3.legend(fontsize=7); ax3.grid(alpha=0.3)

    # SLACK vs MAX-BOND curve (with all 5 points, NEW cube_tetra fills middle)
    ax4 = fig.add_subplot(144)
    bases = ["tetra", "octa", "cube", "icosa", "dodeca"]
    slacks = [1, 3, 5, 9, 17]
    max_bonds = [5.10, 11.35, 12.62, 11.14, 7.71]
    matched = ["MATCHED", "", "NEW", "", ""]
    colors = ["green", "tab:olive", "tab:brown", "tab:cyan", "darkgoldenrod"]
    for s, mb, b, m, c in zip(slacks, max_bonds, bases, matched, colors):
        ax4.scatter(s, mb, s=200, c=c, alpha=0.85, edgecolor="black", linewidth=1.5)
        suffix = f"\n({m})" if m else ""
        ax4.annotate(f"  {b}{suffix}\n  {mb:.2f} nm", (s, mb), fontsize=8)
    ax4.plot(slacks, max_bonds, "-", color="grey", lw=1, alpha=0.5)
    ax4.axhline(0.4, color="black", linestyle="--", alpha=0.5, label="canonical")
    ax4.set_xlabel("vertex slack (verts - upper-fragments)")
    ax4.set_ylabel("max backbone bond (nm)")
    ax4.set_title("Mismatch curve: slack vs max bond\nNON-MONOTONIC (peak at slack=5)")
    ax4.legend(fontsize=8); ax4.grid(alpha=0.3)
    ax4.set_xticks([1, 3, 5, 9, 17])

    annot = (
        f"NEW chimera_cube_tetra (V7 + override, slack=5 datapoint):\n"
        f"  total nt:    {n_nt} (FITS M13)\n"
        f"  strands:     {n_strands}\n"
        f"  scaffold:    {scaf_len} nt 1 closed loop (V7 picked v4)\n"
        f"  cube base:   {len(cube)} nt (4-fold equator, 8 vertices)\n"
        f"  tetra upper: {len(tetra)} nt (3 fragments)\n"
        f"  bbox:        {np.ptp(pos[:, 0]):.0f} x {np.ptp(pos[:, 1]):.0f} x {np.ptp(pos[:, 2]):.0f} nm\n"
        f"  max bond:    {bl.max():.2f} nm  ({(bl>1).sum()} > 1 nm)\n"
        f"  median bond: {np.median(bl):.3f} nm\n"
        f"\n"
        f"  REVEALS NON-MONOTONIC mismatch curve:\n"
        f"   slack=1  (tetra+tetra MATCH):  5.10 nm  ← best\n"
        f"   slack=3  (octa+tetra):         11.35 nm\n"
        f"   slack=5  (cube+tetra):         {bl.max():.2f} nm  ← NEW peak penalty\n"
        f"   slack=9  (icosa+tetra):        11.14 nm\n"
        f"   slack=17 (dodeca+tetra):       7.71 nm  ← high-slack also good\n"
        f"\n"
        f"  Refines lesson #82+#83: 'more slack = better' is wrong.\n"
        f"  Worst-case in the middle (slack 3-9). Dodeca recovers via\n"
        f"  large pentagonal faces (~72° angular extent each)."
    )
    fig.text(0.005, 0.005, annot, fontsize=8, family="monospace",
             bbox=dict(boxstyle="round", fc="lightyellow", alpha=0.9))

    plt.suptitle(f"chimera_cube_tetra -- slack=5 PEAK PENALTY ({n_nt} nt, max {bl.max():.2f} nm)\n"
                 f"reveals NON-MONOTONIC mismatch curve",
                 fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/chimera_cube_tetra_2026-05-12.png")
    out.parent.mkdir(exist_ok=True)
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
