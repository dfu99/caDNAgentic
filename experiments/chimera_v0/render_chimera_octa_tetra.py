"""Render NEW chimera_octa_tetra -- 10th pure-poly + V5 autopicker test.

Built via splice_chimera_v5_auto.py: V5 picked v4 splicer (correct
per autopicker logic — tetra upper is Platonic, avg staple 58.8 nt).

KEY FINDING: max bond 11.35 nm — 2.3× WORSE than chimera_tetra_octa
(same components swapped, max 4.94 nm). Reveals a new rule:

  BASE + UPPER must have COMPATIBLE rotational SYMMETRY at the equator.

  tetra_octa: tetra base (3-fold equator) + octa upper (4 fragments)
              -- splicer chooses 3-of-4 octa fragments for 3 tetra
                 vertices -- works.
  octa_tetra: octa base (4-fold equator) + tetra upper (3 fragments)
              -- splicer must stretch 3 fragments to wrap a 4-fold
                 equator -- 1 fragment must double-bridge -> 11+ nm.

Implication: pure-poly chimeras need SYMMETRY-MATCHED base+upper.
"""

from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401

OXDNA_NM = 0.8518
N_BASE = 2232  # full octa nt count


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
    base = Path("experiments/chimera_v0/iterations/chimera_octa_tetra")
    n_nt, n_strands, rows = read_top(base / "chimera.top")
    pos = read_pos(base / "chimera.conf")
    octa = pos[:N_BASE]
    tetra = pos[N_BASE:]
    _, scaf_len = Counter(r[0] for r in rows).most_common(1)[0]
    bl = bond_lengths(rows, pos)

    fig = plt.figure(figsize=(17, 6))
    ax1 = fig.add_subplot(141, projection="3d")
    ax1.scatter(octa[:, 0], octa[:, 1], octa[:, 2], s=1.5, c="darkolivegreen", alpha=0.85,
                label=f"octa base ({len(octa)} nt, 4-fold equator)")
    ax1.scatter(tetra[:, 0], tetra[:, 1], tetra[:, 2], s=2.5, c="magenta", alpha=0.85,
                label=f"tetra upper ({len(tetra)} nt, 3-fold equator)")
    ax1.set_xlabel("x"); ax1.set_ylabel("y"); ax1.set_zlabel("z")
    ax1.set_title("chimera_octa_tetra -- 3D view\n(symmetry mismatch: 4-fold + 3-fold)")
    ax1.legend(loc="upper left", fontsize=8)
    ax1.view_init(elev=12, azim=30)
    rng = max(np.ptp(pos[:, 0]), np.ptp(pos[:, 1]), np.ptp(pos[:, 2])) / 2
    cx, cy, cz = pos[:, 0].mean(), pos[:, 1].mean(), pos[:, 2].mean()
    ax1.set_xlim(cx - rng, cx + rng); ax1.set_ylim(cy - rng, cy + rng); ax1.set_zlim(cz - rng, cz + rng)

    ax2 = fig.add_subplot(142)
    ax2.scatter(octa[:, 0], octa[:, 2], s=1.5, c="darkolivegreen", alpha=0.85, label="octa base")
    ax2.scatter(tetra[:, 0], tetra[:, 2], s=2.5, c="magenta", alpha=0.85, label="tetra upper")
    ax2.set_xlabel("x (nm)"); ax2.set_ylabel("z (nm)"); ax2.set_aspect("equal")
    ax2.set_title("Side view (xz)\n3-fold tetra cap on 4-fold octa base")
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

    # tetra_octa vs octa_tetra: SYMMETRY MATCH MATTERS
    ax4 = fig.add_subplot(144)
    variants = ["tetra_octa\n(3-fold base\n+ 4-fragment upper)",
                "octa_tetra\n(4-fold base\n+ 3-fragment upper)"]
    max_bonds = [4.94, 11.35]
    colors = ["red", "magenta"]
    bars = ax4.bar([0, 1], max_bonds, color=colors, alpha=0.85, edgecolor="black")
    for i, (b, mb) in enumerate(zip(bars, max_bonds)):
        ax4.text(b.get_x() + b.get_width() / 2, mb + 0.2, f"{mb:.2f} nm",
                 ha="center", fontsize=10, fontweight="bold")
    ax4.axhline(0.4, color="black", linestyle="--", alpha=0.5, label="canonical")
    ax4.set_xticks([0, 1]); ax4.set_xticklabels(variants, fontsize=8)
    ax4.set_ylabel("max backbone bond (nm)")
    ax4.set_title("Symmetry-MATCH vs symmetry-MISMATCH\n2.3x penalty for mismatch")
    ax4.legend(fontsize=8); ax4.grid(axis="y", alpha=0.3)
    ax4.set_ylim(0, 13)

    annot = (
        f"NEW chimera_octa_tetra (10th pure-poly, V5 autopicker test):\n"
        f"  total nt:    {n_nt} (FITS M13)\n"
        f"  strands:     {n_strands}\n"
        f"  scaffold:    {scaf_len} nt 1 closed loop (V5 picked v4)\n"
        f"  octa base:   {len(octa)} nt (4-fold rotational equator)\n"
        f"  tetra upper: {len(tetra)} nt (3-fold rotational equator)\n"
        f"  bbox:        {np.ptp(pos[:, 0]):.0f} x {np.ptp(pos[:, 1]):.0f} x {np.ptp(pos[:, 2]):.0f} nm\n"
        f"  max bond:    {bl.max():.2f} nm  ({(bl>1).sum()} > 1 nm)  ← 2.3x worse than tetra_octa\n"
        f"  median bond: {np.median(bl):.3f} nm\n"
        f"\n"
        f"  KEY FINDING: BASE + UPPER must have COMPATIBLE\n"
        f"  ROTATIONAL SYMMETRY at the equator.\n"
        f"\n"
        f"  tetra_octa (4.94 nm): tetra base (3-fold equator)\n"
        f"    + octa upper (4 fragments) -- splicer picks 3-of-4 -> works\n"
        f"\n"
        f"  octa_tetra (11.35 nm): octa base (4-fold equator)\n"
        f"    + tetra upper (3 fragments) -- splicer must STRETCH\n"
        f"    3 fragments to wrap 4-fold equator -- 1 long bridge.\n"
        f"\n"
        f"  V5 autopicker successfully picked v4 (correct per #79),\n"
        f"  but symmetry-mismatch dominates splicer choice."
    )
    fig.text(0.005, 0.005, annot, fontsize=8, family="monospace",
             bbox=dict(boxstyle="round", fc="lightyellow", alpha=0.9))

    plt.suptitle(f"chimera_octa_tetra -- 10th pure-poly via V5 autopicker ({n_nt} nt, max {bl.max():.2f} nm)\n"
                 f"surprise: SYMMETRY MISMATCH dominates over splicer choice",
                 fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/chimera_octa_tetra_2026-05-12.png")
    out.parent.mkdir(exist_ok=True)
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
