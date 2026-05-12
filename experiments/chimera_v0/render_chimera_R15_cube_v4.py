"""Render NEW chimera_R15_cube_v4 -- AFK4-T2 reveals fragment-symmetry matters.

Tests whether the R=15 BREAKTHROUGH (chimera_R15_octa_v4: max bond 4.94 nm)
generalizes from octahedron to cube as the upper poly cap.

ANSWER: NO. chimera_R15_cube_v4 has max bond 14.17 nm -- 2.9x worse.

Reason (hypothesized): pyDAEDALUS upper-half-slice fragment lengths:
  octa upper: [132, 132, 132, 132]  (4 EQUAL fragments)
  cube upper: [265,  89,  89,  89]  (1 LONG + 3 short -- ASYMMETRIC)

The asymmetric long fragment in cube forces a long bridge because the
splicer must connect the 265-nt arc to the hemi at one side, leaving
the splice region stretched. Octa's equal fragments wrap the equator
symmetrically and leave no over-long arc.

Implication: small-hemi splicer quality depends on POLY-FRAGMENT
SYMMETRY at the splice plane, not just face count or topology.
"""

from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401

OXDNA_NM = 0.8518
N_HEMI = 2436  # R=15 hemi nt count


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
    base = Path("experiments/chimera_v0/iterations/chimera_R15_cube_v4")
    n_nt, n_strands, rows = read_top(base / "chimera.top")
    pos = read_pos(base / "chimera.conf")
    hemi = pos[:N_HEMI]
    cube = pos[N_HEMI:]
    _, scaf_len = Counter(r[0] for r in rows).most_common(1)[0]
    bl = bond_lengths(rows, pos)

    fig = plt.figure(figsize=(17, 6))
    ax1 = fig.add_subplot(141, projection="3d")
    ax1.scatter(hemi[:, 0], hemi[:, 1], hemi[:, 2], s=0.6, c="tab:blue", alpha=0.5,
                label=f"hemi R=15 ({len(hemi)} nt)")
    ax1.scatter(cube[:, 0], cube[:, 1], cube[:, 2], s=2.0, c="tab:brown", alpha=0.85,
                label=f"cube upper ({len(cube)} nt)")
    ax1.set_xlabel("x"); ax1.set_ylabel("y"); ax1.set_zlabel("z")
    ax1.set_title("chimera_R15_cube_v4 -- 3D view")
    ax1.legend(loc="upper left", fontsize=8)
    ax1.view_init(elev=12, azim=30)
    rng = max(np.ptp(pos[:, 0]), np.ptp(pos[:, 1]), np.ptp(pos[:, 2])) / 2
    cx, cy, cz = pos[:, 0].mean(), pos[:, 1].mean(), pos[:, 2].mean()
    ax1.set_xlim(cx - rng, cx + rng); ax1.set_ylim(cy - rng, cy + rng); ax1.set_zlim(cz - rng, cz + rng)

    ax2 = fig.add_subplot(142)
    ax2.scatter(hemi[:, 0], hemi[:, 2], s=0.6, c="tab:blue", alpha=0.5, label="hemi R=15")
    ax2.scatter(cube[:, 0], cube[:, 2], s=2.0, c="tab:brown", alpha=0.85, label="cube upper")
    ax2.set_xlabel("x (nm)"); ax2.set_ylabel("z (nm)"); ax2.set_aspect("equal")
    ax2.set_title("Side view (xz) -- TINY chimera (25 nm cubed)")
    ax2.legend(loc="upper right", fontsize=8); ax2.grid(True, alpha=0.3)

    ax3 = fig.add_subplot(143)
    ax3.hist(bl, bins=80, range=(0, 15), color="tab:brown", alpha=0.85,
             label=f"all bonds (n={len(bl)})", edgecolor="black", linewidth=0.3)
    ax3.axvline(0.4, color="black", linestyle="--", alpha=0.5, label="canonical 0.4 nm")
    ax3.axvline(1.0, color="red", linestyle="--", alpha=0.5, label="anomalous threshold")
    ax3.set_yscale("log")
    ax3.set_xlabel("bond length (nm)"); ax3.set_ylabel("count")
    ax3.set_title(f"Bond-length distribution\nmax={bl.max():.2f} nm "
                  f"({(bl>1).sum()} anomalous)")
    ax3.legend(fontsize=7); ax3.grid(alpha=0.3)

    # R=15 + poly comparison
    ax4 = fig.add_subplot(144)
    polys = ["octa", "cube"]
    max_bonds = [4.94, 14.17]
    fragments = ["[132,132,132,132]\n4 EQUAL", "[265,89,89,89]\n1 LONG + 3 short"]
    colors = ["tab:olive", "tab:brown"]
    x = np.arange(len(polys))
    bars = ax4.bar(x, max_bonds, color=colors, alpha=0.85, edgecolor="black")
    for i, (b, mb, f) in enumerate(zip(bars, max_bonds, fragments)):
        ax4.text(b.get_x() + b.get_width() / 2, mb + 0.5, f"{mb:.2f} nm\n{f}",
                 ha="center", fontsize=8)
    ax4.axhline(0.4, color="black", linestyle="--", alpha=0.5, label="canonical")
    ax4.axhline(1.0, color="red", linestyle=":", alpha=0.5, label="anomalous")
    ax4.set_xticks(x); ax4.set_xticklabels(polys)
    ax4.set_ylabel("max backbone bond (nm)")
    ax4.set_title("R=15 + poly + v4 comparison\nFragment SYMMETRY matters!")
    ax4.legend(fontsize=8); ax4.grid(axis="y", alpha=0.3)
    ax4.set_ylim(0, 18)

    annot = (
        f"AFK4-T2: NEW chimera_R15_cube_v4 (R=15 breakthrough -- DOES IT GENERALIZE?):\n"
        f"  total nt:    {n_nt} (FITS M13)\n"
        f"  strands:     {n_strands}\n"
        f"  scaffold:    {scaf_len} nt 1 closed loop (v4 pair-aware)\n"
        f"  hemi R=15:   {len(hemi)} nt\n"
        f"  cube upper:  {len(cube)} nt\n"
        f"  bbox:        {np.ptp(pos[:, 0]):.0f} x {np.ptp(pos[:, 1]):.0f} x {np.ptp(pos[:, 2]):.0f} nm (TINY)\n"
        f"  max bond:    {bl.max():.2f} nm  ({(bl>1).sum()} > 1 nm)  ← 2.9x worse than R15+octa\n"
        f"  median bond: {np.median(bl):.3f} nm\n"
        f"\n"
        f"  R=15 breakthrough does NOT generalize to cube.\n"
        f"  Reason: pyDAEDALUS upper-half-slice fragment lengths:\n"
        f"    octa: [132, 132, 132, 132]  -- 4 EQUAL\n"
        f"    cube: [265,  89,  89,  89]  -- 1 LONG + 3 short\n"
        f"  Asymmetric long arc forces a long splice bridge."
    )
    fig.text(0.005, 0.005, annot, fontsize=8, family="monospace",
             bbox=dict(boxstyle="round", fc="lightyellow", alpha=0.9))

    plt.suptitle(f"chimera_R15_cube_v4 -- R=15 breakthrough does NOT generalize to cube\n"
                 f"({n_nt} nt, max {bl.max():.2f} nm vs R15+octa 4.94 nm)",
                 fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/chimera_R15_cube_v4_2026-05-12.png")
    out.parent.mkdir(exist_ok=True)
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
