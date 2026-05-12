"""Render NEW chimera_octa_dodeca -- AFK8-T2, lesson #87.

15th pure-poly. Octa (4-fold, 6 vert) base + dodeca (5-frag) upper.
Slack = 6 - 5 = 1. BUT base.fold != upper.fold (4 vs 5), so mismatch.

Predicted: low slack but matched, regime A: ~5 nm
Or: low slack mismatched: TBD

ACTUAL: 20.89 nm — WORST hemi+poly variant in library!

Reveals NEW lesson: slack=1 with MISMATCH is catastrophic. Splicer
uses almost every base vertex (5 of 6), with no flexibility to skip
poorly-positioned ones. Combined with the 4+5 fold mismatch, the
result is 4 long bridges across the equator.

Refined regime A: only good when fold-MATCHED (slack=1 + matched).
When mismatched, low slack (<=3) is catastrophic — splicer can't
skip any vertices.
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
    base = Path("experiments/chimera_v0/iterations/chimera_octa_dodeca")
    n_nt, n_strands, rows = read_top(base / "chimera.top")
    pos = read_pos(base / "chimera.conf")
    octa = pos[:N_BASE]
    dodeca = pos[N_BASE:]
    _, scaf_len = Counter(r[0] for r in rows).most_common(1)[0]
    bl = bond_lengths(rows, pos)

    fig = plt.figure(figsize=(17, 6))
    ax1 = fig.add_subplot(141, projection="3d")
    ax1.scatter(octa[:, 0], octa[:, 1], octa[:, 2], s=1.5, c="darkolivegreen", alpha=0.85,
                label=f"octa base ({len(octa)} nt, 4-fold/6 vert)")
    ax1.scatter(dodeca[:, 0], dodeca[:, 1], dodeca[:, 2], s=1.0, c="darkgoldenrod", alpha=0.85,
                label=f"dodeca upper ({len(dodeca)} nt, 5-frag)")
    ax1.set_xlabel("x"); ax1.set_ylabel("y"); ax1.set_zlabel("z")
    ax1.set_title("chimera_octa_dodeca -- 3D view\nslack=1 + mismatch = CATASTROPHIC")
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
    ax3.hist(bl, bins=60, range=(0, 22), color="darkgoldenrod", alpha=0.85,
             label=f"all bonds (n={len(bl)})", edgecolor="black", linewidth=0.3)
    ax3.axvline(0.4, color="black", linestyle="--", alpha=0.5, label="canonical 0.4 nm")
    ax3.axvline(1.0, color="red", linestyle="--", alpha=0.5, label="anomalous threshold")
    ax3.set_yscale("log")
    ax3.set_xlabel("bond length (nm)"); ax3.set_ylabel("count")
    ax3.set_title(f"Bond-length distribution\nmax={bl.max():.2f} nm "
                  f"({(bl>1).sum()} anomalous)")
    ax3.legend(fontsize=7); ax3.grid(alpha=0.3)

    # Slack=1 regime: matched vs mismatched
    ax4 = fig.add_subplot(144)
    cases = ["tetra+tetra\nslack=1 MATCHED", "octa+dodeca\nslack=1 MISMATCH\n(NEW)"]
    max_bonds = [5.10, 20.89]
    colors = ["green", "red"]
    bars = ax4.bar([0, 1], max_bonds, color=colors, alpha=0.85, edgecolor="black")
    for i, (b, mb) in enumerate(zip(bars, max_bonds)):
        ax4.text(b.get_x() + b.get_width() / 2, mb + 0.4, f"{mb:.2f} nm",
                 ha="center", fontsize=11, fontweight="bold")
    ax4.axhline(0.4, color="black", linestyle="--", alpha=0.5, label="canonical")
    ax4.set_xticks([0, 1]); ax4.set_xticklabels(cases, fontsize=9)
    ax4.set_ylabel("max backbone bond (nm)")
    ax4.set_title("slack=1: MATCHED vs MISMATCHED\n4x penalty for low-slack mismatch")
    ax4.legend(fontsize=8); ax4.grid(axis="y", alpha=0.3)
    ax4.set_ylim(0, 23)

    annot = (
        f"NEW chimera_octa_dodeca (V7 + override, lesson #87 source):\n"
        f"  total nt:    {n_nt} (FITS M13)\n"
        f"  strands:     {n_strands}\n"
        f"  scaffold:    {scaf_len} nt 1 closed loop (V7 picked v4)\n"
        f"  octa base:   {len(octa)} nt (4-fold, 6 vert)\n"
        f"  dodeca upr:  {len(dodeca)} nt (5 fragments)\n"
        f"  slack:       6 - 5 = 1 (low + MISMATCHED 4 vs 5)\n"
        f"  bbox:        {np.ptp(pos[:, 0]):.0f} x {np.ptp(pos[:, 1]):.0f} x {np.ptp(pos[:, 2]):.0f} nm\n"
        f"  max bond:    {bl.max():.2f} nm  ← WORST hemi+poly in library\n"
        f"  median bond: {np.median(bl):.3f} nm\n"
        f"\n"
        f"  REFINES lesson #85 regime A: matched-only.\n"
        f"  When mismatched, low slack is CATASTROPHIC.\n"
        f"\n"
        f"  Slack=1 comparison:\n"
        f"   tetra+tetra MATCHED:    5.10 nm  (1:1 mapping)\n"
        f"   octa+dodeca MISMATCH:  {bl.max():.2f} nm  ← NEW (4x penalty)\n"
        f"\n"
        f"  Lesson #87 (V7 follow-up): require slack >= 3 minimum\n"
        f"  for mismatched configs."
    )
    fig.text(0.005, 0.005, annot, fontsize=8, family="monospace",
             bbox=dict(boxstyle="round", fc="lightyellow", alpha=0.9))

    plt.suptitle(f"chimera_octa_dodeca -- WORST hemi+poly variant ({n_nt} nt, max {bl.max():.2f} nm)\n"
                 f"slack=1 mismatch is catastrophic",
                 fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/chimera_octa_dodeca_2026-05-12.png")
    out.parent.mkdir(exist_ok=True)
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
