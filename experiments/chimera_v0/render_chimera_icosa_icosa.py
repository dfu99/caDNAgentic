"""Render NEW chimera_icosa_icosa -- AFK9-T2, lesson #89.

17th pure-poly. Icosa + icosa symmetric homo (matched 5+5).

Per #87+#88 prediction: matched-fold + uniform upper -> ~6-7 nm
(similar to dodeca_dodeca 6.90 nm).

ACTUAL: 20.30 nm — TERRIBLE!

So icosa upper FAILS the uniform-fragment test, unlike dodeca's
3+3-pair-bimodal which still works at low slack. Reveals that
ONLY TETRA AND OCTA have uniform pyDAEDALUS upper-slice fragments.

Updated upper-cap suitability after lesson #89:
  tetra (3 EQ frags):  CLEAN as upper
  octa  (4 EQ frags):  CLEAN as upper (BEST)
  cube  (1L+3sh):      AVOID as upper (lesson #88)
  icosa (asymmetric):  AVOID as upper (NEW lesson #89)
  dodeca (3+3 bimod):  OK only for matched-base + regime A

So the uniformly-clean upper caps are restricted to tetra and octa.
"""

from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401

OXDNA_NM = 0.8518
N_BASE = 5580  # icosa full nt count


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
    base = Path("experiments/chimera_v0/iterations/chimera_icosa_icosa")
    n_nt, n_strands, rows = read_top(base / "chimera.top")
    pos = read_pos(base / "chimera.conf")
    icosa_b = pos[:N_BASE]
    icosa_u = pos[N_BASE:]
    _, scaf_len = Counter(r[0] for r in rows).most_common(1)[0]
    bl = bond_lengths(rows, pos)

    fig = plt.figure(figsize=(17, 6))
    ax1 = fig.add_subplot(141, projection="3d")
    ax1.scatter(icosa_b[:, 0], icosa_b[:, 1], icosa_b[:, 2], s=1.0, c="darkcyan", alpha=0.85,
                label=f"icosa base ({len(icosa_b)} nt)")
    ax1.scatter(icosa_u[:, 0], icosa_u[:, 1], icosa_u[:, 2], s=1.0, c="tab:cyan", alpha=0.85,
                label=f"icosa upper ({len(icosa_u)} nt)")
    ax1.set_xlabel("x"); ax1.set_ylabel("y"); ax1.set_zlabel("z")
    ax1.set_title("chimera_icosa_icosa -- 3D view\nmatched 5+5 BUT terrible (20.30 nm)")
    ax1.legend(loc="upper left", fontsize=8)
    ax1.view_init(elev=12, azim=30)
    rng = max(np.ptp(pos[:, 0]), np.ptp(pos[:, 1]), np.ptp(pos[:, 2])) / 2
    cx, cy, cz = pos[:, 0].mean(), pos[:, 1].mean(), pos[:, 2].mean()
    ax1.set_xlim(cx - rng, cx + rng); ax1.set_ylim(cy - rng, cy + rng); ax1.set_zlim(cz - rng, cz + rng)

    ax2 = fig.add_subplot(142)
    ax2.scatter(icosa_b[:, 0], icosa_b[:, 2], s=1.0, c="darkcyan", alpha=0.85, label="base")
    ax2.scatter(icosa_u[:, 0], icosa_u[:, 2], s=1.0, c="tab:cyan", alpha=0.85, label="upper")
    ax2.set_xlabel("x (nm)"); ax2.set_ylabel("z (nm)"); ax2.set_aspect("equal")
    ax2.set_title("Side view (xz)")
    ax2.legend(loc="upper right", fontsize=8); ax2.grid(True, alpha=0.3)

    ax3 = fig.add_subplot(143)
    ax3.hist(bl, bins=60, range=(0, 22), color="tab:cyan", alpha=0.85,
             label=f"all bonds (n={len(bl)})", edgecolor="black", linewidth=0.3)
    ax3.axvline(0.4, color="black", linestyle="--", alpha=0.5, label="canonical 0.4 nm")
    ax3.axvline(1.0, color="red", linestyle="--", alpha=0.5, label="anomalous threshold")
    ax3.set_yscale("log")
    ax3.set_xlabel("bond length (nm)"); ax3.set_ylabel("count")
    ax3.set_title(f"Bond-length distribution\nmax={bl.max():.2f} nm "
                  f"({(bl>1).sum()} anomalous)")
    ax3.legend(fontsize=7); ax3.grid(alpha=0.3)

    # Upper-cap suitability table (UPDATED)
    ax4 = fig.add_subplot(144)
    upper_caps = ["octa", "tetra", "icosa", "cube", "dodeca"]
    avg_match_bond = [5.15, 5.10, 20.30, 12.15, 6.90]
    suitability = ["BEST", "GOOD", "AVOID", "AVOID", "OK only-A"]
    colors = ["green", "limegreen", "red", "tab:brown", "darkgoldenrod"]
    bars = ax4.bar(upper_caps, avg_match_bond, color=colors, alpha=0.85, edgecolor="black")
    for b, mb, s in zip(bars, avg_match_bond, suitability):
        ax4.text(b.get_x() + b.get_width() / 2, mb + 0.3,
                 f"{mb:.2f}\n{s}", ha="center", fontsize=8)
    ax4.axhline(0.4, color="black", linestyle="--", alpha=0.5, label="canonical")
    ax4.set_ylabel("matched-homo max bond (nm)")
    ax4.set_title("Upper-cap suitability ranking (lessons #74,#88,#89)\nonly TETRA + OCTA have uniform upper-slice")
    ax4.legend(fontsize=8); ax4.grid(axis="y", alpha=0.3)
    ax4.set_ylim(0, 22)

    annot = (
        f"NEW chimera_icosa_icosa (17th pure-poly, lesson #89):\n"
        f"  total nt:    {n_nt} (does NOT fit M13)\n"
        f"  strands:     {n_strands}\n"
        f"  scaffold:    {scaf_len} nt 1 closed loop (V7 picked v4)\n"
        f"  icosa base:  {len(icosa_b)} nt (5-fold, 12 vert)\n"
        f"  icosa upper: {len(icosa_u)} nt\n"
        f"  bbox:        {np.ptp(pos[:, 0]):.0f} x {np.ptp(pos[:, 1]):.0f} x {np.ptp(pos[:, 2]):.0f} nm\n"
        f"  max bond:    {bl.max():.2f} nm  ({(bl>1).sum()} > 1 nm)  ← TERRIBLE\n"
        f"  median bond: {np.median(bl):.3f} nm\n"
        f"\n"
        f"  Matched homo-poly results:\n"
        f"   tetra+tetra (3+3 EQ):       5.10 nm  ✓\n"
        f"   octa+octa   (4+4 EQ):       5.15 nm  ✓\n"
        f"   cube+cube   (4+4 1L+3sh):  12.15 nm ✗ (lesson #88)\n"
        f"   icosa+icosa (5+5 asym):    {bl.max():.2f} nm ✗ NEW (lesson #89)\n"
        f"   dodeca+dodeca(5+5 3+3):     6.90 nm  ✓ (lower with v1)\n"
        f"\n"
        f"  Lesson #89: ONLY TETRA + OCTA have uniform pyDAEDALUS\n"
        f"  upper-half slice. Icosa/cube/dodeca all asymmetric."
    )
    fig.text(0.005, 0.005, annot, fontsize=8, family="monospace",
             bbox=dict(boxstyle="round", fc="lightyellow", alpha=0.9))

    plt.suptitle(f"chimera_icosa_icosa -- matched 5+5 BUT icosa upper fails ({n_nt} nt, max {bl.max():.2f} nm)\n"
                 f"only TETRA + OCTA work as upper caps",
                 fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/chimera_icosa_icosa_2026-05-12.png")
    out.parent.mkdir(exist_ok=True)
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
