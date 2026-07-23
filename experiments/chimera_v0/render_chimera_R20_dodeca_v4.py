"""Render NEW chimera_R20_dodeca_v4 -- AFK11-T3 confirms V9 for HEMI+dodeca.

R=20 hemi base + dodeca upper, EXPLICIT v4 splicer.

Test: V9 (lesson #92) says HEMI+dodeca -> v1. Tests prediction by
forcing v4 and comparing to chimera_dodeca_dome (R20+dodeca v1: 9.40 nm).

ACTUAL v4: 16.76 nm — v4 LOSES by 7.36 nm. CONFIRMS V9 for HEMI+dodeca.

Updated HEMI+upper comparison table (v1 vs v4):
  HEMI+octa:    v1 12.84  vs v4  6.95  (v4 wins by 5.9 nm)   ← only octa wins
  HEMI+J34:     v1  7.67  vs v4 34.34  (v1 wins by 26.7 nm)
  HEMI+cube:    v1  8.39  vs v4 17.27  (v1 wins, R22)
  HEMI+dodeca:  v1  9.40  vs v4 16.76  (v1 wins by 7.36 nm)  ← NEW
  HEMI+icosa:   v1 11.68  vs v4 ?      (predicted v1 wins)
  HEMI+tetra:   v1 7.70   vs v4 18.77  (v1 wins by 11 nm)

Final V9 rule: HEMI+upper uses v4 ONLY for octa. All other uppers
use v1 even on HEMI base.
"""

from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401

OXDNA_NM = 0.8518
N_HEMI = 4494  # R=20 hemi nt count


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
    base = Path("experiments/chimera_v0/iterations/chimera_R20_dodeca_v4")
    n_nt, n_strands, rows = read_top(base / "chimera.top")
    pos = read_pos(base / "chimera.conf")
    hemi = pos[:N_HEMI]
    dodeca = pos[N_HEMI:]
    _, scaf_len = Counter(r[0] for r in rows).most_common(1)[0]
    bl = bond_lengths(rows, pos)

    fig = plt.figure(figsize=(17, 6))
    ax1 = fig.add_subplot(141, projection="3d")
    ax1.scatter(hemi[:, 0], hemi[:, 1], hemi[:, 2], s=0.4, c="tab:blue", alpha=0.5,
                label=f"hemi R=20 ({len(hemi)} nt)")
    ax1.scatter(dodeca[:, 0], dodeca[:, 1], dodeca[:, 2], s=1.0, c="darkgoldenrod", alpha=0.85,
                label=f"dodeca upper ({len(dodeca)} nt)")
    ax1.set_xlabel("x"); ax1.set_ylabel("y"); ax1.set_zlabel("z")
    ax1.set_title("chimera_R20_dodeca_v4 -- 3D view\nv4 LOSES vs v1 for HEMI+dodeca")
    ax1.legend(loc="upper left", fontsize=8)
    ax1.view_init(elev=12, azim=30)
    rng = max(np.ptp(pos[:, 0]), np.ptp(pos[:, 1]), np.ptp(pos[:, 2])) / 2
    cx, cy, cz = pos[:, 0].mean(), pos[:, 1].mean(), pos[:, 2].mean()
    ax1.set_xlim(cx - rng, cx + rng); ax1.set_ylim(cy - rng, cy + rng); ax1.set_zlim(cz - rng, cz + rng)

    ax2 = fig.add_subplot(142)
    ax2.scatter(hemi[:, 0], hemi[:, 2], s=0.4, c="tab:blue", alpha=0.5, label="hemi R=20")
    ax2.scatter(dodeca[:, 0], dodeca[:, 2], s=1.0, c="darkgoldenrod", alpha=0.85, label="dodeca")
    ax2.set_xlabel("x (nm)"); ax2.set_ylabel("z (nm)"); ax2.set_aspect("equal")
    ax2.set_title("Side view (xz)")
    ax2.legend(loc="upper right", fontsize=8); ax2.grid(True, alpha=0.3)

    ax3 = fig.add_subplot(143)
    ax3.hist(bl, bins=60, range=(0, 18), color="darkgoldenrod", alpha=0.85,
             label=f"all bonds (n={len(bl)})", edgecolor="black", linewidth=0.3)
    ax3.axvline(0.4, color="black", linestyle="--", alpha=0.5, label="canonical 0.4 nm")
    ax3.axvline(1.0, color="red", linestyle="--", alpha=0.5, label="anomalous threshold")
    ax3.set_yscale("log")
    ax3.set_xlabel("bond length (nm)"); ax3.set_ylabel("count")
    ax3.set_title(f"Bond-length distribution\nmax={bl.max():.2f} nm "
                  f"({(bl>1).sum()} anomalous)")
    ax3.legend(fontsize=7); ax3.grid(alpha=0.3)

    # HEMI+upper: v1 vs v4 final table
    ax4 = fig.add_subplot(144)
    cases = ["HEMI+octa", "HEMI+J34", "HEMI+cube", "HEMI+dodeca\n(NEW)", "HEMI+tetra"]
    v1_bonds = [12.84, 7.67, 8.39, 9.40, 7.70]
    v4_bonds = [6.95, 34.34, 17.27, 16.76, 18.77]
    x = np.arange(len(cases))
    w = 0.35
    ax4.bar(x - w/2, v1_bonds, w, color="green", alpha=0.85, label="v1", edgecolor="black")
    ax4.bar(x + w/2, v4_bonds, w, color="red", alpha=0.85, label="v4", edgecolor="black")
    for i, (v1, v4) in enumerate(zip(v1_bonds, v4_bonds)):
        ax4.text(i - w/2, v1 + 0.5, f"{v1:.1f}", ha="center", fontsize=7)
        ax4.text(i + w/2, v4 + 0.5, f"{v4:.1f}", ha="center", fontsize=7)
    ax4.axhline(0.4, color="black", linestyle="--", alpha=0.5)
    ax4.set_xticks(x); ax4.set_xticklabels(cases, fontsize=7, rotation=0)
    ax4.set_ylabel("max backbone bond (nm)")
    ax4.set_title("HEMI base + upper: v1 vs v4\nONLY octa upper benefits from v4")
    ax4.legend(fontsize=8); ax4.grid(axis="y", alpha=0.3)
    ax4.set_ylim(0, 38)

    annot = (
        f"NEW chimera_R20_dodeca_v4 (V9 hemi+dodeca test):\n"
        f"  total nt:    {n_nt} (does NOT fit M13)\n"
        f"  strands:     {n_strands}\n"
        f"  scaffold:    {scaf_len} nt 1 closed loop (forced v4)\n"
        f"  hemi R=20:   {len(hemi)} nt\n"
        f"  dodeca upr:  {len(dodeca)} nt (3+3 bimodal frags)\n"
        f"  bbox:        {np.ptp(pos[:, 0]):.0f} x {np.ptp(pos[:, 1]):.0f} x {np.ptp(pos[:, 2]):.0f} nm\n"
        f"  max bond:    {bl.max():.2f} nm  ({(bl>1).sum()} > 1 nm)  ← v4 LOSES\n"
        f"  median bond: {np.median(bl):.3f} nm\n"
        f"\n"
        f"  V9 rule confirmed for HEMI+dodeca:\n"
        f"   v1 (chimera_dodeca_dome):     9.40 nm  ← winner\n"
        f"   v4 (chimera_R20_dodeca_v4):  {bl.max():.2f} nm  ← NEW (loses by 7.4 nm)\n"
        f"\n"
        f"  Final HEMI+upper rule:\n"
        f"   only HEMI+OCTA benefits from v4 (12.84 -> 6.95 nm)\n"
        f"   all other HEMI+UPPER pairs use v1"
    )
    fig.text(0.005, 0.005, annot, fontsize=8, family="monospace",
             bbox=dict(boxstyle="round", fc="lightyellow", alpha=0.9))

    plt.suptitle(f"chimera_R20_dodeca_v4 -- v4 LOSES vs v1 for HEMI+dodeca ({n_nt} nt, max {bl.max():.2f} nm)",
                 fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/chimera_R20_dodeca_v4_2026-05-12.png")
    out.parent.mkdir(exist_ok=True)
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
