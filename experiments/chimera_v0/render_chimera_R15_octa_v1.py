"""Render NEW chimera_R15_octa_v1 -- AFK13-T2, V10 confirmed at smallest R.

R=15 hemi + octa upper + EXPLICIT v1 splicer (forced to test V10 at
smallest R).

Test: V10 says HEMI+octa -> v4. Compare:
  chimera_R15_octa_v4 (V10 default): 4.94 nm  (BREAKTHROUGH)
  chimera_R15_octa_v1 (forced v1):   8.51 nm  ← NEW (loses by 3.57 nm)

CONFIRMS V10 at smallest R. R + octa + {v1, v4} now has 2 paired
data points (R=15 and R=20):

  R=15 + octa + v1:  8.51 nm  ← NEW
  R=15 + octa + v4:  4.94 nm  (v4 wins by 3.57)
  R=20 + octa + v1: 12.84 nm  (chimera_octa_dome)
  R=20 + octa + v4:  6.95 nm  (v4 wins by 5.89)

v4 wins consistently for HEMI+octa. The v4 advantage GROWS with R:
  R=15: 3.57 nm gap
  R=20: 5.89 nm gap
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
    base = Path("experiments/chimera_v0/iterations/chimera_R15_octa_v1")
    n_nt, n_strands, rows = read_top(base / "chimera.top")
    pos = read_pos(base / "chimera.conf")
    hemi = pos[:N_HEMI]
    octa = pos[N_HEMI:]
    _, scaf_len = Counter(r[0] for r in rows).most_common(1)[0]
    bl = bond_lengths(rows, pos)

    fig = plt.figure(figsize=(17, 6))
    ax1 = fig.add_subplot(141, projection="3d")
    ax1.scatter(hemi[:, 0], hemi[:, 1], hemi[:, 2], s=0.5, c="tab:blue", alpha=0.5,
                label=f"hemi R=15 ({len(hemi)} nt)")
    ax1.scatter(octa[:, 0], octa[:, 1], octa[:, 2], s=2.0, c="tab:olive", alpha=0.85,
                label=f"octa upper ({len(octa)} nt)")
    ax1.set_xlabel("x"); ax1.set_ylabel("y"); ax1.set_zlabel("z")
    ax1.set_title("chimera_R15_octa_v1 -- 3D view\nv1 LOSES vs v4 even at smallest R")
    ax1.legend(loc="upper left", fontsize=8)
    ax1.view_init(elev=12, azim=30)
    rng = max(np.ptp(pos[:, 0]), np.ptp(pos[:, 1]), np.ptp(pos[:, 2])) / 2
    cx, cy, cz = pos[:, 0].mean(), pos[:, 1].mean(), pos[:, 2].mean()
    ax1.set_xlim(cx - rng, cx + rng); ax1.set_ylim(cy - rng, cy + rng); ax1.set_zlim(cz - rng, cz + rng)

    ax2 = fig.add_subplot(142)
    ax2.scatter(hemi[:, 0], hemi[:, 2], s=0.5, c="tab:blue", alpha=0.5, label="hemi R=15")
    ax2.scatter(octa[:, 0], octa[:, 2], s=2.0, c="tab:olive", alpha=0.85, label="octa")
    ax2.set_xlabel("x (nm)"); ax2.set_ylabel("z (nm)"); ax2.set_aspect("equal")
    ax2.set_title("Side view (xz)")
    ax2.legend(loc="upper right", fontsize=8); ax2.grid(True, alpha=0.3)

    ax3 = fig.add_subplot(143)
    ax3.hist(bl, bins=60, range=(0, 9.5), color="tab:olive", alpha=0.85,
             label=f"all bonds (n={len(bl)})", edgecolor="black", linewidth=0.3)
    ax3.axvline(0.4, color="black", linestyle="--", alpha=0.5, label="canonical 0.4 nm")
    ax3.axvline(1.0, color="red", linestyle="--", alpha=0.5, label="anomalous threshold")
    ax3.set_yscale("log")
    ax3.set_xlabel("bond length (nm)"); ax3.set_ylabel("count")
    ax3.set_title(f"Bond-length distribution\nmax={bl.max():.2f} nm "
                  f"({(bl>1).sum()} anomalous)")
    ax3.legend(fontsize=7); ax3.grid(alpha=0.3)

    # R + octa: v1 vs v4 across R=15 and R=20
    ax4 = fig.add_subplot(144)
    cases = ["R=15 v1\n(NEW)", "R=15 v4", "R=20 v1\n(octa_dome)", "R=20 v4\n(v4_octa)"]
    max_bonds = [8.51, 4.94, 12.84, 6.95]
    colors = ["red", "green", "red", "green"]
    bars = ax4.bar(range(4), max_bonds, color=colors, alpha=0.85, edgecolor="black")
    for b, mb in zip(bars, max_bonds):
        ax4.text(b.get_x() + b.get_width() / 2, mb + 0.3, f"{mb:.2f}",
                 ha="center", fontsize=10, fontweight="bold")
    # Add gap annotations
    ax4.annotate('v4 wins by 3.57', xy=(0.5, 6.7), ha='center', fontsize=9, color='green')
    ax4.annotate('v4 wins by 5.89', xy=(2.5, 9.9), ha='center', fontsize=9, color='green')
    ax4.axhline(0.4, color="black", linestyle="--", alpha=0.5, label="canonical")
    ax4.set_xticks(range(4)); ax4.set_xticklabels(cases, fontsize=8)
    ax4.set_ylabel("max backbone bond (nm)")
    ax4.set_title("R + octa: v1 vs v4 (V10 confirmed at R=15+R=20)")
    ax4.legend(fontsize=8); ax4.grid(axis="y", alpha=0.3)
    ax4.set_ylim(0, 14)

    annot = (
        f"NEW chimera_R15_octa_v1 (V10 HEMI+octa test at smallest R):\n"
        f"  total nt:    {n_nt} (FITS M13)\n"
        f"  strands:     {n_strands}\n"
        f"  scaffold:    {scaf_len} nt 1 closed loop (forced v1)\n"
        f"  hemi R=15:   {len(hemi)} nt\n"
        f"  octa upper:  {len(octa)} nt\n"
        f"  bbox:        {np.ptp(pos[:, 0]):.0f} x {np.ptp(pos[:, 1]):.0f} x {np.ptp(pos[:, 2]):.0f} nm\n"
        f"  max bond:    {bl.max():.2f} nm  ({(bl>1).sum()} > 1 nm)  ← v1 LOSES\n"
        f"  median bond: {np.median(bl):.3f} nm\n"
        f"\n"
        f"  V10 CONFIRMED at smallest R:\n"
        f"   R=15 + octa + v1: {bl.max():.2f} nm  ← NEW\n"
        f"   R=15 + octa + v4:  4.94 nm  (v4 wins by 3.57)\n"
        f"   R=20 + octa + v1: 12.84 nm\n"
        f"   R=20 + octa + v4:  6.95 nm  (v4 wins by 5.89)\n"
        f"\n"
        f"  v4 advantage GROWS with R for HEMI+octa:\n"
        f"   R=15: 3.57 nm gap\n"
        f"   R=20: 5.89 nm gap\n"
        f"\n"
        f"  Confirms V10 rule -- v4 is the right choice for HEMI+octa\n"
        f"  at all measured R values."
    )
    fig.text(0.005, 0.005, annot, fontsize=8, family="monospace",
             bbox=dict(boxstyle="round", fc="lightyellow", alpha=0.9))

    plt.suptitle(f"chimera_R15_octa_v1 -- V10 confirmed at smallest R ({n_nt} nt, max {bl.max():.2f} nm)",
                 fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/chimera_R15_octa_v1_2026-05-12.png")
    out.parent.mkdir(exist_ok=True)
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
