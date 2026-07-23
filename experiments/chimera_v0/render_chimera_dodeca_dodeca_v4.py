"""Render NEW chimera_dodeca_dodeca_v4 -- AFK9-T7, lesson #90.

18th pure-poly. Dodeca + dodeca matched homo, EXPLICIT v4 splicer
(forced via splice_chimera_v4.py, bypassing V5 autopicker).

Compare to chimera_dodeca_dodeca (v1 splicer): max bond 6.90 nm.
ACTUAL v4: 15.58 nm — 2.3x WORSE than v1.

So V5 autopicker (lesson #79) is WRONG for dodeca: classifies as
Platonic (avg staple 58.8 nt) and picks v4, but v4 loses to v1.

Why? v4 keeps both members of every base pair, then slices at z>=0.
For octa upper (4 EQ frags), this works. For dodeca upper (3+3
bimodal), v4 keeps too many nucleotides and forces long bridges.
v1's centroid-distance heuristic handles asymmetric uppers better.

REFINED SPLICER-CHOICE RULE (lesson #90):
  octa upper       -> v4 (lesson #77 confirmed)
  tetra upper      -> v4 (4 EQ-equivalent, predicted)
  cube/dodeca/icosa upper -> v1 (asymmetric, lesson #88+#89+#90)
  J34 upper        -> v1 (rotunda, lesson #77)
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
    base = Path("experiments/chimera_v0/iterations/chimera_dodeca_dodeca_v4")
    n_nt, n_strands, rows = read_top(base / "chimera.top")
    pos = read_pos(base / "chimera.conf")
    dodeca_b = pos[:N_BASE]
    dodeca_u = pos[N_BASE:]
    _, scaf_len = Counter(r[0] for r in rows).most_common(1)[0]
    bl = bond_lengths(rows, pos)

    fig = plt.figure(figsize=(17, 6))
    ax1 = fig.add_subplot(141, projection="3d")
    ax1.scatter(dodeca_b[:, 0], dodeca_b[:, 1], dodeca_b[:, 2], s=1.0, c="darkgoldenrod", alpha=0.85,
                label=f"dodeca base ({len(dodeca_b)} nt)")
    ax1.scatter(dodeca_u[:, 0], dodeca_u[:, 1], dodeca_u[:, 2], s=1.0, c="goldenrod", alpha=0.85,
                label=f"dodeca upper ({len(dodeca_u)} nt)")
    ax1.set_xlabel("x"); ax1.set_ylabel("y"); ax1.set_zlabel("z")
    ax1.set_title("chimera_dodeca_dodeca_v4 -- 3D view\nv4 fails for dodeca upper")
    ax1.legend(loc="upper left", fontsize=8)
    ax1.view_init(elev=12, azim=30)
    rng = max(np.ptp(pos[:, 0]), np.ptp(pos[:, 1]), np.ptp(pos[:, 2])) / 2
    cx, cy, cz = pos[:, 0].mean(), pos[:, 1].mean(), pos[:, 2].mean()
    ax1.set_xlim(cx - rng, cx + rng); ax1.set_ylim(cy - rng, cy + rng); ax1.set_zlim(cz - rng, cz + rng)

    ax2 = fig.add_subplot(142)
    ax2.scatter(dodeca_b[:, 0], dodeca_b[:, 2], s=1.0, c="darkgoldenrod", alpha=0.85, label="base")
    ax2.scatter(dodeca_u[:, 0], dodeca_u[:, 2], s=1.0, c="goldenrod", alpha=0.85, label="upper")
    ax2.set_xlabel("x (nm)"); ax2.set_ylabel("z (nm)"); ax2.set_aspect("equal")
    ax2.set_title("Side view (xz)")
    ax2.legend(loc="upper right", fontsize=8); ax2.grid(True, alpha=0.3)

    ax3 = fig.add_subplot(143)
    ax3.hist(bl, bins=60, range=(0, 16), color="goldenrod", alpha=0.85,
             label=f"all bonds (n={len(bl)})", edgecolor="black", linewidth=0.3)
    ax3.axvline(0.4, color="black", linestyle="--", alpha=0.5, label="canonical 0.4 nm")
    ax3.axvline(1.0, color="red", linestyle="--", alpha=0.5, label="anomalous threshold")
    ax3.set_yscale("log")
    ax3.set_xlabel("bond length (nm)"); ax3.set_ylabel("count")
    ax3.set_title(f"Bond-length distribution\nmax={bl.max():.2f} nm "
                  f"({(bl>1).sum()} anomalous)")
    ax3.legend(fontsize=7); ax3.grid(alpha=0.3)

    # v1 vs v4 comparison for dodeca + dodeca
    ax4 = fig.add_subplot(144)
    splicers = ["v1\n(centroid)", "v4\n(pair-aware)\n(NEW)"]
    max_bonds = [6.90, 15.58]
    colors = ["green", "red"]
    bars = ax4.bar([0, 1], max_bonds, color=colors, alpha=0.85, edgecolor="black")
    for i, (b, mb) in enumerate(zip(bars, max_bonds)):
        ax4.text(b.get_x() + b.get_width() / 2, mb + 0.3, f"{mb:.2f} nm",
                 ha="center", fontsize=11, fontweight="bold")
    ax4.axhline(0.4, color="black", linestyle="--", alpha=0.5, label="canonical")
    ax4.set_xticks([0, 1]); ax4.set_xticklabels(splicers, fontsize=9)
    ax4.set_ylabel("max backbone bond (nm)")
    ax4.set_title("dodeca+dodeca: v1 vs v4 splicer\nv1 WINS (V5 autopicker wrong)")
    ax4.legend(fontsize=8); ax4.grid(axis="y", alpha=0.3)
    ax4.set_ylim(0, 17)

    annot = (
        f"NEW chimera_dodeca_dodeca_v4 (18th pure-poly, lesson #90):\n"
        f"  total nt:    {n_nt} (does NOT fit M13)\n"
        f"  strands:     {n_strands}\n"
        f"  scaffold:    {scaf_len} nt 1 closed loop (forced v4)\n"
        f"  dodeca base: {len(dodeca_b)} nt (5-fold, 20 vert)\n"
        f"  dodeca upper:{len(dodeca_u)} nt (3+3 bimodal frags)\n"
        f"  bbox:        {np.ptp(pos[:, 0]):.0f} x {np.ptp(pos[:, 1]):.0f} x {np.ptp(pos[:, 2]):.0f} nm\n"
        f"  max bond:    {bl.max():.2f} nm  ({(bl>1).sum()} > 1 nm)  ← v4 LOSES\n"
        f"  median bond: {np.median(bl):.3f} nm\n"
        f"\n"
        f"  Splicer comparison for dodeca+dodeca:\n"
        f"   v1 (chimera_dodeca_dodeca):   6.90 nm  ← clean\n"
        f"   v4 (chimera_dodeca_dodeca_v4): {bl.max():.2f} nm ← NEW (2.3x worse)\n"
        f"\n"
        f"  Lesson #90: V5 autopicker (avg-staple-length) is WRONG\n"
        f"  for dodeca. Refined rule: only OCTA + TETRA upper -> v4;\n"
        f"  cube/dodeca/icosa/J34 upper -> v1.\n"
        f"\n"
        f"  V8 should add upper-cap-name to splicer-choice logic."
    )
    fig.text(0.005, 0.005, annot, fontsize=8, family="monospace",
             bbox=dict(boxstyle="round", fc="lightyellow", alpha=0.9))

    plt.suptitle(f"chimera_dodeca_dodeca_v4 -- v4 LOSES vs v1 for dodeca ({n_nt} nt, max {bl.max():.2f} nm)",
                 fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/chimera_dodeca_dodeca_v4_2026-05-12.png")
    out.parent.mkdir(exist_ok=True)
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
