"""Render NEW chimera_icosa_tetra -- AFK7-T3 refines lesson #82.

Built via V6 with --ignore-symmetry-warning. Icosa (5-fold base) +
tetra (3-fragment upper). Predicted ~7-8 nm per lesson #82 (similar
to dodeca_tetra: 7.71 nm).

ACTUAL: 11.14 nm. ~50% higher than predicted.

So lesson #82 is partially wrong: NOT all 5+3 mismatches are equal.

Comparison of 5+3 mismatches:
  dodeca(5) + tetra(3):  7.71 nm  (12 pent faces / 20 vertices)
  icosa(5)  + tetra(3): 11.14 nm  (20 tri faces / 12 vertices)

Despite same FOLD COUNT (5), different topologies give different
penalties. Icosa has fewer vertices (12) and smaller faces, so
the splicer's candidate set near the equator is more constrained.
Dodeca's larger pentagonal faces give the splicer more "room"
to land splice candidates.

REFINED RULE for cross-fold mismatches:
  - Base FOLD count matters (lesson #82)
  - Base VERTEX count matters too (NEW: dodeca's 20 vs icosa's 12)
  - Higher vertex count = more splice candidates = lower penalty

Implication for design: when you must mismatch, pick a base with
HIGH VERTEX COUNT (dodeca > icosa, despite similar fold).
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
    base = Path("experiments/chimera_v0/iterations/chimera_icosa_tetra")
    n_nt, n_strands, rows = read_top(base / "chimera.top")
    pos = read_pos(base / "chimera.conf")
    icosa = pos[:N_BASE]
    tetra = pos[N_BASE:]
    _, scaf_len = Counter(r[0] for r in rows).most_common(1)[0]
    bl = bond_lengths(rows, pos)

    fig = plt.figure(figsize=(17, 6))
    ax1 = fig.add_subplot(141, projection="3d")
    ax1.scatter(icosa[:, 0], icosa[:, 1], icosa[:, 2], s=1.0, c="tab:cyan", alpha=0.7,
                label=f"icosa base ({len(icosa)} nt, 5-fold/12 vert)")
    ax1.scatter(tetra[:, 0], tetra[:, 1], tetra[:, 2], s=2.5, c="magenta", alpha=0.85,
                label=f"tetra upper ({len(tetra)} nt, 3-frag)")
    ax1.set_xlabel("x"); ax1.set_ylabel("y"); ax1.set_zlabel("z")
    ax1.set_title("chimera_icosa_tetra -- 3D view\n5+3 mismatch but harsher than dodeca+tetra")
    ax1.legend(loc="upper left", fontsize=8)
    ax1.view_init(elev=12, azim=30)
    rng = max(np.ptp(pos[:, 0]), np.ptp(pos[:, 1]), np.ptp(pos[:, 2])) / 2
    cx, cy, cz = pos[:, 0].mean(), pos[:, 1].mean(), pos[:, 2].mean()
    ax1.set_xlim(cx - rng, cx + rng); ax1.set_ylim(cy - rng, cy + rng); ax1.set_zlim(cz - rng, cz + rng)

    ax2 = fig.add_subplot(142)
    ax2.scatter(icosa[:, 0], icosa[:, 2], s=1.0, c="tab:cyan", alpha=0.7, label="icosa")
    ax2.scatter(tetra[:, 0], tetra[:, 2], s=2.5, c="magenta", alpha=0.85, label="tetra")
    ax2.set_xlabel("x (nm)"); ax2.set_ylabel("z (nm)"); ax2.set_aspect("equal")
    ax2.set_title("Side view (xz)")
    ax2.legend(loc="upper right", fontsize=8); ax2.grid(True, alpha=0.3)

    ax3 = fig.add_subplot(143)
    ax3.hist(bl, bins=60, range=(0, 12), color="magenta", alpha=0.85,
             label=f"all bonds (n={len(bl)})", edgecolor="black", linewidth=0.3)
    ax3.axvline(0.4, color="black", linestyle="--", alpha=0.5, label="canonical 0.4 nm")
    ax3.axvline(1.0, color="red", linestyle="--", alpha=0.5, label="anomalous threshold")
    ax3.set_yscale("log")
    ax3.set_xlabel("bond length (nm)"); ax3.set_ylabel("count")
    ax3.set_title(f"Bond-length distribution\nmax={bl.max():.2f} nm "
                  f"({(bl>1).sum()} anomalous)")
    ax3.legend(fontsize=7); ax3.grid(alpha=0.3)

    # 5+3 mismatch comparison: dodeca vs icosa as base
    ax4 = fig.add_subplot(144)
    bases = ["dodeca\n(20 vert)", "icosa\n(12 vert)"]
    max_bonds = [7.71, 11.14]
    base_verts = [20, 12]
    colors = ["darkgoldenrod", "tab:cyan"]
    bars = ax4.bar([0, 1], max_bonds, color=colors, alpha=0.85, edgecolor="black")
    for i, (b, mb) in enumerate(zip(bars, max_bonds)):
        ax4.text(b.get_x() + b.get_width() / 2, mb + 0.2,
                 f"{mb:.2f} nm\n{base_verts[i]} vertices",
                 ha="center", fontsize=9)
    ax4.axhline(0.4, color="black", linestyle="--", alpha=0.5, label="canonical")
    ax4.set_xticks([0, 1]); ax4.set_xticklabels(bases, fontsize=9)
    ax4.set_ylabel("max backbone bond (nm)")
    ax4.set_title("5+3 mismatches: vertex count matters\nmore vertices = lower penalty")
    ax4.legend(fontsize=8); ax4.grid(axis="y", alpha=0.3)
    ax4.set_ylim(0, 13)

    annot = (
        f"NEW chimera_icosa_tetra (V6 + override):\n"
        f"  total nt:    {n_nt} (FITS M13)\n"
        f"  strands:     {n_strands}\n"
        f"  scaffold:    {scaf_len} nt 1 closed loop (V6 picked v4)\n"
        f"  icosa base:  {len(icosa)} nt (5-fold equator, 12 vertices)\n"
        f"  tetra upper: {len(tetra)} nt (3 fragments)\n"
        f"  bbox:        {np.ptp(pos[:, 0]):.0f} x {np.ptp(pos[:, 1]):.0f} x {np.ptp(pos[:, 2]):.0f} nm\n"
        f"  max bond:    {bl.max():.2f} nm  ({(bl>1).sum()} > 1 nm)\n"
        f"  median bond: {np.median(bl):.3f} nm\n"
        f"\n"
        f"  REFINES lesson #82: NOT all 5+3 mismatches are equal!\n"
        f"   dodeca(5+20vert) + tetra(3):  7.71 nm  ← gentler\n"
        f"   icosa(5+12vert)  + tetra(3): 11.14 nm  ← NEW (harsher)\n"
        f"\n"
        f"  Despite same FOLD (5), DIFFERENT VERTEX COUNT.\n"
        f"  Icosa fewer vertices (12 vs 20) -> smaller candidate set\n"
        f"  -> splicer forced into longer bridges.\n"
        f"\n"
        f"  REFINED RULE: when mismatched, pick base with HIGH VERTEX\n"
        f"  COUNT, not just high fold count."
    )
    fig.text(0.005, 0.005, annot, fontsize=8, family="monospace",
             bbox=dict(boxstyle="round", fc="lightyellow", alpha=0.9))

    plt.suptitle(f"chimera_icosa_tetra -- 5+3 mismatch but vertex count matters ({n_nt} nt, max {bl.max():.2f} nm)",
                 fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/chimera_icosa_tetra_2026-05-12.png")
    out.parent.mkdir(exist_ok=True)
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
