"""Render NEW chimera_R15_dodeca_v4 -- AFK4-T3 confirms fragment-uniformity rule.

Tests if R=15 breakthrough (octa: 4.94 nm) survives a much LARGER poly cap
(dodecahedron: 5580 nt full vs hemi's 2436).

ANSWER: NO -- 16.79 nm max bond, even worse than cube (14.17 nm).

R=15 + poly + v4 ranking with full fragment-shape data:

  octa:   4.94 nm  fragments [132,132,132,132]   -- 4 EQUAL (uniform)
  cube:  14.17 nm  fragments [265,89,89,89]      -- 1 LONG + 3 short
  dodeca: 16.79 nm fragments [305,305,305,135,135,135] -- pair-symmetric BIMODAL

Confirms lesson #73 with refinement: it's not fragment-SYMMETRY (dodeca
has perfect 3+3 pair symmetry); it's fragment-LENGTH-UNIFORMITY. Bimodal
lengths produce comparable-quality bridges to the asymmetric cube case.

Refined design rule (lesson #74): pick polyhedral cap whose pyDAEDALUS
upper-half slice produces all-equal arc lengths. Octa is special because
it has 4 triangular faces meeting at the equator at equal arc spans.
Tetra also wins (3 equal arcs). Higher-face polyhedra (cube/dodeca/icosa)
fragment unevenly.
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
    base = Path("experiments/chimera_v0/iterations/chimera_R15_dodeca_v4")
    n_nt, n_strands, rows = read_top(base / "chimera.top")
    pos = read_pos(base / "chimera.conf")
    hemi = pos[:N_HEMI]
    dodeca = pos[N_HEMI:]
    _, scaf_len = Counter(r[0] for r in rows).most_common(1)[0]
    bl = bond_lengths(rows, pos)

    fig = plt.figure(figsize=(17, 6))
    ax1 = fig.add_subplot(141, projection="3d")
    ax1.scatter(hemi[:, 0], hemi[:, 1], hemi[:, 2], s=0.5, c="tab:blue", alpha=0.5,
                label=f"hemi R=15 ({len(hemi)} nt)")
    ax1.scatter(dodeca[:, 0], dodeca[:, 1], dodeca[:, 2], s=1.0, c="darkgoldenrod", alpha=0.85,
                label=f"dodeca upper ({len(dodeca)} nt)")
    ax1.set_xlabel("x"); ax1.set_ylabel("y"); ax1.set_zlabel("z")
    ax1.set_title("chimera_R15_dodeca_v4 -- 3D view\ndodeca DWARFS the small R=15 hemi")
    ax1.legend(loc="upper left", fontsize=8)
    ax1.view_init(elev=12, azim=30)
    rng = max(np.ptp(pos[:, 0]), np.ptp(pos[:, 1]), np.ptp(pos[:, 2])) / 2
    cx, cy, cz = pos[:, 0].mean(), pos[:, 1].mean(), pos[:, 2].mean()
    ax1.set_xlim(cx - rng, cx + rng); ax1.set_ylim(cy - rng, cy + rng); ax1.set_zlim(cz - rng, cz + rng)

    ax2 = fig.add_subplot(142)
    ax2.scatter(hemi[:, 0], hemi[:, 2], s=0.5, c="tab:blue", alpha=0.5, label="hemi R=15")
    ax2.scatter(dodeca[:, 0], dodeca[:, 2], s=1.0, c="darkgoldenrod", alpha=0.85, label="dodeca upper")
    ax2.set_xlabel("x (nm)"); ax2.set_ylabel("z (nm)"); ax2.set_aspect("equal")
    ax2.set_title("Side view (xz) -- mismatched footprints\ndodeca extends past hemi diameter")
    ax2.legend(loc="upper right", fontsize=8); ax2.grid(True, alpha=0.3)

    ax3 = fig.add_subplot(143)
    ax3.hist(bl, bins=80, range=(0, 18), color="darkgoldenrod", alpha=0.85,
             label=f"all bonds (n={len(bl)})", edgecolor="black", linewidth=0.3)
    ax3.axvline(0.4, color="black", linestyle="--", alpha=0.5, label="canonical 0.4 nm")
    ax3.axvline(1.0, color="red", linestyle="--", alpha=0.5, label="anomalous threshold")
    ax3.set_yscale("log")
    ax3.set_xlabel("bond length (nm)"); ax3.set_ylabel("count")
    ax3.set_title(f"Bond-length distribution\nmax={bl.max():.2f} nm "
                  f"({(bl>1).sum()} anomalous)")
    ax3.legend(fontsize=7); ax3.grid(alpha=0.3)

    # R=15 + poly v4 comparison: octa vs cube vs dodeca
    ax4 = fig.add_subplot(144)
    polys = ["octa", "cube", "dodeca"]
    max_bonds = [4.94, 14.17, 16.79]
    fragments = ["[132,132,132,132]\n4 EQUAL ✓",
                 "[265,89,89,89]\n1 LONG + 3 short",
                 "[305,305,305,\n  135,135,135]\nbimodal pairs"]
    colors = ["tab:olive", "tab:brown", "darkgoldenrod"]
    x = np.arange(len(polys))
    bars = ax4.bar(x, max_bonds, color=colors, alpha=0.85, edgecolor="black")
    for b, mb, f in zip(bars, max_bonds, fragments):
        ax4.text(b.get_x() + b.get_width() / 2, mb + 0.5, f"{mb:.1f}\n{f}",
                 ha="center", fontsize=7)
    ax4.axhline(1.0, color="red", linestyle=":", alpha=0.5, label="anomalous")
    ax4.set_xticks(x); ax4.set_xticklabels(polys)
    ax4.set_ylabel("max backbone bond (nm)")
    ax4.set_title("R=15 + poly + v4 (fragment-uniformity rules)\nonly OCTA wins")
    ax4.legend(fontsize=8); ax4.grid(axis="y", alpha=0.3)
    ax4.set_ylim(0, 22)

    annot = (
        f"AFK4-T3: NEW chimera_R15_dodeca_v4 (R=15 + dodeca):\n"
        f"  total nt:    {n_nt} (FITS M13)\n"
        f"  strands:     {n_strands}\n"
        f"  scaffold:    {scaf_len} nt 1 closed loop (v4 pair-aware)\n"
        f"  hemi R=15:   {len(hemi)} nt (smaller than dome!)\n"
        f"  dodeca up:   {len(dodeca)} nt (DOME LARGER than HEMI)\n"
        f"  bbox:        {np.ptp(pos[:, 0]):.0f} x {np.ptp(pos[:, 1]):.0f} x {np.ptp(pos[:, 2]):.0f} nm\n"
        f"  max bond:    {bl.max():.2f} nm  ({(bl>1).sum()} > 1 nm)\n"
        f"  median bond: {np.median(bl):.3f} nm\n"
        f"\n"
        f"  R=15 + poly + v4 ranking (fragment-uniformity):\n"
        f"    octa:    4.94 nm  [132,132,132,132]   ← UNIFORM\n"
        f"    cube:   14.17 nm  [265,89,89,89]      ← skewed\n"
        f"    dodeca: {bl.max():.2f} nm  [305,305,305,135,135,135] ← BIMODAL\n"
        f"\n"
        f"  Lesson #74: pick poly cap by FRAGMENT-LENGTH-UNIFORMITY,\n"
        f"  not just symmetry. Bimodal pairs lose like asymmetric ones."
    )
    fig.text(0.005, 0.005, annot, fontsize=7, family="monospace",
             bbox=dict(boxstyle="round", fc="lightyellow", alpha=0.9))

    plt.suptitle(f"chimera_R15_dodeca_v4 -- bigger poly worse despite v4 ({n_nt} nt)\n"
                 f"max {bl.max():.2f} nm vs R15+octa 4.94 nm vs R15+cube 14.17 nm",
                 fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/chimera_R15_dodeca_v4_2026-05-12.png")
    out.parent.mkdir(exist_ok=True)
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
