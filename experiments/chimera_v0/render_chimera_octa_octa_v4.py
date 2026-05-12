"""Render NEW chimera_octa_octa_v4 -- AFK10-T2, lesson #92.

19th pure-poly. Octa+octa matched homo, EXPLICIT v4 splicer.
Compare to chimera_octa_octa (v1): 5.15 nm.

ACTUAL v4: 6.28 nm — v4 LOSES by 1.13 nm. So V8's "octa upper -> v4"
rule is NOT universal. Discovered the underlying split:

  HEMI base + octa upper: v4 wins (e.g. chimera_v4_octa: 6.95 vs v1: 12.84)
  POLY base + octa upper: v1 wins (e.g. chimera_octa_octa: 5.15 vs v4: 6.28)

So v4's pair-aware advantage applies to HEMI+POLY combos but reverses
for PURE-POLY combos. V9 splicer should detect base type and pick:

  base = hemisphere + upper = octa/tetra: v4 (chimera_v4_octa, 6.95 nm)
  base = polyhedron + upper = octa/tetra: v1 (chimera_octa_octa, 5.15 nm)
  base = anything + upper = cube/dodeca/icosa/J34: v1 (lessons #88-#90)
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
    base = Path("experiments/chimera_v0/iterations/chimera_octa_octa_v4")
    n_nt, n_strands, rows = read_top(base / "chimera.top")
    pos = read_pos(base / "chimera.conf")
    octa_b = pos[:N_BASE]
    octa_u = pos[N_BASE:]
    _, scaf_len = Counter(r[0] for r in rows).most_common(1)[0]
    bl = bond_lengths(rows, pos)

    fig = plt.figure(figsize=(17, 6))
    ax1 = fig.add_subplot(141, projection="3d")
    ax1.scatter(octa_b[:, 0], octa_b[:, 1], octa_b[:, 2], s=1.5, c="darkolivegreen", alpha=0.85,
                label=f"octa base ({len(octa_b)} nt)")
    ax1.scatter(octa_u[:, 0], octa_u[:, 1], octa_u[:, 2], s=2.0, c="tab:olive", alpha=0.85,
                label=f"octa upper ({len(octa_u)} nt)")
    ax1.set_xlabel("x"); ax1.set_ylabel("y"); ax1.set_zlabel("z")
    ax1.set_title("chimera_octa_octa_v4 -- 3D view\nv4 LOSES vs v1 for pure-poly base")
    ax1.legend(loc="upper left", fontsize=8)
    ax1.view_init(elev=12, azim=30)
    rng = max(np.ptp(pos[:, 0]), np.ptp(pos[:, 1]), np.ptp(pos[:, 2])) / 2
    cx, cy, cz = pos[:, 0].mean(), pos[:, 1].mean(), pos[:, 2].mean()
    ax1.set_xlim(cx - rng, cx + rng); ax1.set_ylim(cy - rng, cy + rng); ax1.set_zlim(cz - rng, cz + rng)

    ax2 = fig.add_subplot(142)
    ax2.scatter(octa_b[:, 0], octa_b[:, 2], s=1.5, c="darkolivegreen", alpha=0.85, label="base")
    ax2.scatter(octa_u[:, 0], octa_u[:, 2], s=2.0, c="tab:olive", alpha=0.85, label="upper")
    ax2.set_xlabel("x (nm)"); ax2.set_ylabel("z (nm)"); ax2.set_aspect("equal")
    ax2.set_title("Side view (xz)")
    ax2.legend(loc="upper right", fontsize=8); ax2.grid(True, alpha=0.3)

    ax3 = fig.add_subplot(143)
    ax3.hist(bl, bins=60, range=(0, 7), color="tab:olive", alpha=0.85,
             label=f"all bonds (n={len(bl)})", edgecolor="black", linewidth=0.3)
    ax3.axvline(0.4, color="black", linestyle="--", alpha=0.5, label="canonical 0.4 nm")
    ax3.axvline(1.0, color="red", linestyle="--", alpha=0.5, label="anomalous threshold")
    ax3.set_yscale("log")
    ax3.set_xlabel("bond length (nm)"); ax3.set_ylabel("count")
    ax3.set_title(f"Bond-length distribution\nmax={bl.max():.2f} nm "
                  f"({(bl>1).sum()} anomalous)")
    ax3.legend(fontsize=7); ax3.grid(alpha=0.3)

    # Final splicer-choice rule: hemi vs poly base
    ax4 = fig.add_subplot(144)
    cases = ["chimera_octa_dome\nHEMI+octa, v1",
             "chimera_v4_octa\nHEMI+octa, v4\n(WIN)",
             "chimera_octa_octa\nPOLY+octa, v1\n(WIN)",
             "chimera_octa_octa_v4\nPOLY+octa, v4\n(NEW LOSS)"]
    max_bonds = [12.84, 6.95, 5.15, 6.28]
    colors = ["red", "green", "green", "red"]
    bars = ax4.bar(range(4), max_bonds, color=colors, alpha=0.85, edgecolor="black")
    for b, mb in zip(bars, max_bonds):
        ax4.text(b.get_x() + b.get_width() / 2, mb + 0.2, f"{mb:.2f} nm",
                 ha="center", fontsize=9, fontweight="bold")
    ax4.axhline(0.4, color="black", linestyle="--", alpha=0.5, label="canonical")
    ax4.set_xticks(range(4)); ax4.set_xticklabels(cases, fontsize=7)
    ax4.set_ylabel("max backbone bond (nm)")
    ax4.set_title("HEMI base vs POLY base + octa upper\nv4 wins for HEMI; v1 wins for POLY")
    ax4.legend(fontsize=8); ax4.grid(axis="y", alpha=0.3)
    ax4.set_ylim(0, 14)

    annot = (
        f"NEW chimera_octa_octa_v4 (19th pure-poly, lesson #92):\n"
        f"  total nt:    {n_nt} (FITS M13)\n"
        f"  strands:     {n_strands}\n"
        f"  scaffold:    {scaf_len} nt 1 closed loop (forced v4)\n"
        f"  octa base:   {len(octa_b)} nt\n"
        f"  octa upper:  {len(octa_u)} nt\n"
        f"  bbox:        {np.ptp(pos[:, 0]):.0f} x {np.ptp(pos[:, 1]):.0f} x {np.ptp(pos[:, 2]):.0f} nm\n"
        f"  max bond:    {bl.max():.2f} nm  ({(bl>1).sum()} > 1 nm)  ← v4 LOSES\n"
        f"  median bond: {np.median(bl):.3f} nm\n"
        f"\n"
        f"  V8 rule was wrong: octa+octa matched homo:\n"
        f"   v1 (chimera_octa_octa):    5.15 nm  ← clean\n"
        f"   v4 (chimera_octa_octa_v4): {bl.max():.2f} nm  ← NEW (loses)\n"
        f"\n"
        f"  FINAL rule (lesson #92):\n"
        f"   HEMI base + octa/tetra upper -> v4\n"
        f"   POLY base + octa/tetra upper -> v1\n"
        f"   * + cube/dodeca/icosa/J34 upper -> v1"
    )
    fig.text(0.005, 0.005, annot, fontsize=8, family="monospace",
             bbox=dict(boxstyle="round", fc="lightyellow", alpha=0.9))

    plt.suptitle(f"chimera_octa_octa_v4 -- v4 LOSES for pure-poly base ({n_nt} nt, max {bl.max():.2f} nm)",
                 fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/chimera_octa_octa_v4_2026-05-12.png")
    out.parent.mkdir(exist_ok=True)
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
