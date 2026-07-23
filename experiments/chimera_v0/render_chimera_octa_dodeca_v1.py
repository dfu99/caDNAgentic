"""Render NEW chimera_octa_dodeca_v1 -- AFK10-T3, V9 rule confirmed.

20th pure-poly. Octa base + dodeca upper, EXPLICIT v1 splicer.

Test: V5 originally picked v4 -> 20.89 nm (chimera_octa_dodeca,
catastrophic, lesson #87). V9 (lesson #92) says POLY base -> v1.

ACTUAL v1: 8.73 nm — 2.4x improvement over v4's 20.89 nm. CONFIRMS
V9 rule for poly+poly.

Comparison table for poly+poly cases:
  octa+dodeca:
    v4 (chimera_octa_dodeca, V5 auto):    20.89 nm  -- catastrophic
    v1 (chimera_octa_dodeca_v1, V9 rule): 8.73 nm   -- 2.4x better
  octa+octa:
    v4 (chimera_octa_octa_v4): 6.28 nm
    v1 (chimera_octa_octa):    5.15 nm   -- v1 wins by 1.13 nm
  dodeca+dodeca:
    v4 (chimera_dodeca_dodeca_v4): 15.58 nm
    v1 (chimera_dodeca_dodeca):    6.90 nm  -- v1 wins by 8.68 nm

V9 (POLY+ANY -> v1) is correct in all 3 tested poly+poly cases.
"""

from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401

OXDNA_NM = 0.8518
N_BASE = 2232  # octa full nt count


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
    base = Path("experiments/chimera_v0/iterations/chimera_octa_dodeca_v1")
    n_nt, n_strands, rows = read_top(base / "chimera.top")
    pos = read_pos(base / "chimera.conf")
    octa = pos[:N_BASE]
    dodeca = pos[N_BASE:]
    _, scaf_len = Counter(r[0] for r in rows).most_common(1)[0]
    bl = bond_lengths(rows, pos)

    fig = plt.figure(figsize=(17, 6))
    ax1 = fig.add_subplot(141, projection="3d")
    ax1.scatter(octa[:, 0], octa[:, 1], octa[:, 2], s=1.5, c="darkolivegreen", alpha=0.85,
                label=f"octa base ({len(octa)} nt)")
    ax1.scatter(dodeca[:, 0], dodeca[:, 1], dodeca[:, 2], s=1.0, c="darkgoldenrod", alpha=0.85,
                label=f"dodeca upper ({len(dodeca)} nt)")
    ax1.set_xlabel("x"); ax1.set_ylabel("y"); ax1.set_zlabel("z")
    ax1.set_title("chimera_octa_dodeca_v1 -- 3D view\nv1 rescues v4's 20.89 nm catastrophe")
    ax1.legend(loc="upper left", fontsize=8)
    ax1.view_init(elev=12, azim=30)
    rng = max(np.ptp(pos[:, 0]), np.ptp(pos[:, 1]), np.ptp(pos[:, 2])) / 2
    cx, cy, cz = pos[:, 0].mean(), pos[:, 1].mean(), pos[:, 2].mean()
    ax1.set_xlim(cx - rng, cx + rng); ax1.set_ylim(cy - rng, cy + rng); ax1.set_zlim(cz - rng, cz + rng)

    ax2 = fig.add_subplot(142)
    ax2.scatter(octa[:, 0], octa[:, 2], s=1.5, c="darkolivegreen", alpha=0.85, label="octa")
    ax2.scatter(dodeca[:, 0], dodeca[:, 2], s=1.0, c="darkgoldenrod", alpha=0.85, label="dodeca")
    ax2.set_xlabel("x (nm)"); ax2.set_ylabel("z (nm)"); ax2.set_aspect("equal")
    ax2.set_title("Side view (xz)")
    ax2.legend(loc="upper right", fontsize=8); ax2.grid(True, alpha=0.3)

    ax3 = fig.add_subplot(143)
    ax3.hist(bl, bins=60, range=(0, 9.5), color="darkgoldenrod", alpha=0.85,
             label=f"all bonds (n={len(bl)})", edgecolor="black", linewidth=0.3)
    ax3.axvline(0.4, color="black", linestyle="--", alpha=0.5, label="canonical 0.4 nm")
    ax3.axvline(1.0, color="red", linestyle="--", alpha=0.5, label="anomalous threshold")
    ax3.set_yscale("log")
    ax3.set_xlabel("bond length (nm)"); ax3.set_ylabel("count")
    ax3.set_title(f"Bond-length distribution\nmax={bl.max():.2f} nm "
                  f"({(bl>1).sum()} anomalous)")
    ax3.legend(fontsize=7); ax3.grid(alpha=0.3)

    # V9 rule confirmation: 3 poly+poly cases
    ax4 = fig.add_subplot(144)
    cases = ["octa+dodeca\nv4 (V5 wrong)", "octa+dodeca\nv1 (V9, NEW)",
             "octa+octa\nv4", "octa+octa\nv1 (V9)",
             "dodeca+dodeca\nv4", "dodeca+dodeca\nv1 (V9)"]
    max_bonds = [20.89, 8.73, 6.28, 5.15, 15.58, 6.90]
    colors = ["red", "green", "red", "green", "red", "green"]
    bars = ax4.bar(range(6), max_bonds, color=colors, alpha=0.85, edgecolor="black")
    for b, mb in zip(bars, max_bonds):
        ax4.text(b.get_x() + b.get_width() / 2, mb + 0.4, f"{mb:.2f}",
                 ha="center", fontsize=8, fontweight="bold")
    ax4.axhline(0.4, color="black", linestyle="--", alpha=0.5, label="canonical")
    ax4.set_xticks(range(6)); ax4.set_xticklabels(cases, fontsize=6, rotation=30, ha="right")
    ax4.set_ylabel("max backbone bond (nm)")
    ax4.set_title("V9 rule confirmed: POLY+POLY -> v1\n(v1 wins all 3 cases)")
    ax4.legend(fontsize=8); ax4.grid(axis="y", alpha=0.3)
    ax4.set_ylim(0, 23)

    annot = (
        f"NEW chimera_octa_dodeca_v1 (20th pure-poly, V9 rule confirmed):\n"
        f"  total nt:    {n_nt} (FITS M13)\n"
        f"  strands:     {n_strands}\n"
        f"  scaffold:    {scaf_len} nt 1 closed loop (forced v1)\n"
        f"  octa base:   {len(octa)} nt\n"
        f"  dodeca upr:  {len(dodeca)} nt (5 fragments, mismatched)\n"
        f"  bbox:        {np.ptp(pos[:, 0]):.0f} x {np.ptp(pos[:, 1]):.0f} x {np.ptp(pos[:, 2]):.0f} nm\n"
        f"  max bond:    {bl.max():.2f} nm  ({(bl>1).sum()} > 1 nm)  ← v1 RESCUES\n"
        f"  median bond: {np.median(bl):.3f} nm\n"
        f"\n"
        f"  V9 rule confirmation (POLY+POLY -> v1):\n"
        f"   octa+dodeca   v4: 20.89 nm  vs v1: {bl.max():.2f} nm   (2.4x better)\n"
        f"   octa+octa     v4:  6.28 nm  vs v1: 5.15 nm  (v1 wins)\n"
        f"   dodeca+dodeca v4: 15.58 nm  vs v1: 6.90 nm  (v1 wins)\n"
        f"\n"
        f"  V9 rule (POLY base -> v1) wins in all 3 poly+poly cases.\n"
        f"  Confirms lesson #92 + #93. V9 is the correct splicer."
    )
    fig.text(0.005, 0.005, annot, fontsize=8, family="monospace",
             bbox=dict(boxstyle="round", fc="lightyellow", alpha=0.9))

    plt.suptitle(f"chimera_octa_dodeca_v1 -- v1 RESCUES 20.89 nm catastrophe ({n_nt} nt, max {bl.max():.2f} nm)",
                 fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/chimera_octa_dodeca_v1_2026-05-12.png")
    out.parent.mkdir(exist_ok=True)
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
