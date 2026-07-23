"""Render NEW chimera_octa_octa -- AFK5-T1, homo-octa pure-poly.

6th pure-polyhedral chimera. Octa base (2232 nt) + octa upper (1116 nt).

Tests if SYMMETRIC homo-octa beats the heterogeneous tetra+octa combo.

Result: 5.15 nm max bond. Slightly worse than tetra_octa (4.94 nm)
because the larger octa base provides more z-flipped structure that
the splicer must reach across at the equator. Tetra base is just
shy enough to not interfere.

REINFORCES finding: octa upper consistently produces clean splices
across all bases. Pattern across pure-poly with OCTA UPPER:
  tetra_octa:  4.94 nm  (smallest base, BEST)
  octa_octa:   5.15 nm  ← NEW
  dodeca_octa: 6.05 nm  (largest base, worst-of-octa-upper but
                         still beats most non-octa-upper variants)

Implication: for a given upper cap, smaller bases produce slightly
cleaner splices (less reach distance from base to slice plane).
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
    base = Path("experiments/chimera_v0/iterations/chimera_octa_octa")
    n_nt, n_strands, rows = read_top(base / "chimera.top")
    pos = read_pos(base / "chimera.conf")
    octa_base = pos[:N_BASE]
    octa_upper = pos[N_BASE:]
    _, scaf_len = Counter(r[0] for r in rows).most_common(1)[0]
    bl = bond_lengths(rows, pos)

    fig = plt.figure(figsize=(17, 6))
    ax1 = fig.add_subplot(141, projection="3d")
    ax1.scatter(octa_base[:, 0], octa_base[:, 1], octa_base[:, 2], s=2.0, c="darkolivegreen", alpha=0.85,
                label=f"octa base ({len(octa_base)} nt, z-flipped)")
    ax1.scatter(octa_upper[:, 0], octa_upper[:, 1], octa_upper[:, 2], s=2.0, c="tab:olive", alpha=0.85,
                label=f"octa upper ({len(octa_upper)} nt)")
    ax1.set_xlabel("x"); ax1.set_ylabel("y"); ax1.set_zlabel("z")
    ax1.set_title("chimera_octa_octa -- 3D view\nsymmetric homo-octa pure-poly")
    ax1.legend(loc="upper left", fontsize=8)
    ax1.view_init(elev=12, azim=30)
    rng = max(np.ptp(pos[:, 0]), np.ptp(pos[:, 1]), np.ptp(pos[:, 2])) / 2
    cx, cy, cz = pos[:, 0].mean(), pos[:, 1].mean(), pos[:, 2].mean()
    ax1.set_xlim(cx - rng, cx + rng); ax1.set_ylim(cy - rng, cy + rng); ax1.set_zlim(cz - rng, cz + rng)

    ax2 = fig.add_subplot(142)
    ax2.scatter(octa_base[:, 0], octa_base[:, 2], s=2.0, c="darkolivegreen", alpha=0.85, label="octa base")
    ax2.scatter(octa_upper[:, 0], octa_upper[:, 2], s=2.0, c="tab:olive", alpha=0.85, label="octa upper")
    ax2.set_xlabel("x (nm)"); ax2.set_ylabel("z (nm)"); ax2.set_aspect("equal")
    ax2.set_title("Side view (xz) -- TALL stacked octahedra")
    ax2.legend(loc="upper right", fontsize=8); ax2.grid(True, alpha=0.3)

    ax3 = fig.add_subplot(143)
    ax3.hist(bl, bins=60, range=(0, 6), color="tab:olive", alpha=0.85,
             label=f"all bonds (n={len(bl)})", edgecolor="black", linewidth=0.3)
    ax3.axvline(0.4, color="black", linestyle="--", alpha=0.5, label="canonical 0.4 nm")
    ax3.axvline(1.0, color="red", linestyle="--", alpha=0.5, label="anomalous threshold")
    ax3.set_yscale("log")
    ax3.set_xlabel("bond length (nm)"); ax3.set_ylabel("count")
    ax3.set_title(f"Bond-length distribution\nmax={bl.max():.2f} nm "
                  f"({(bl>1).sum()} anomalous)")
    ax3.legend(fontsize=7); ax3.grid(alpha=0.3)

    # Octa-upper trend across bases
    ax4 = fig.add_subplot(144)
    bases = ["tetra", "octa", "dodeca"]
    base_nts = [1380, 2232, 5580]
    max_bonds = [4.94, 5.15, 6.05]
    colors = ["magenta", "tab:olive", "darkgoldenrod"]
    bars = ax4.bar(bases, max_bonds, color=colors, alpha=0.85, edgecolor="black")
    for b, mb, n in zip(bars, max_bonds, base_nts):
        ax4.text(b.get_x() + b.get_width() / 2, mb + 0.05,
                 f"{mb:.2f}\n{n}nt base", ha="center", fontsize=8)
    ax4.axhline(0.4, color="black", linestyle="--", alpha=0.5, label="canonical")
    ax4.set_ylabel("max backbone bond (nm)")
    ax4.set_title("Octa-upper across bases\n(smaller base = cleaner splice)")
    ax4.legend(fontsize=8); ax4.grid(axis="y", alpha=0.3)
    ax4.set_ylim(0, 7)

    annot = (
        f"NEW chimera_octa_octa (6th pure-poly, homo-octa):\n"
        f"  total nt:    {n_nt} (FITS M13)\n"
        f"  strands:     {n_strands}\n"
        f"  scaffold:    {scaf_len} nt 1 closed loop (v1 splicer)\n"
        f"  octa base:   {len(octa_base)} nt (z-flipped)\n"
        f"  octa upper:  {len(octa_upper)} nt\n"
        f"  bbox:        {np.ptp(pos[:, 0]):.0f} x {np.ptp(pos[:, 1]):.0f} x {np.ptp(pos[:, 2]):.0f} nm (TALL)\n"
        f"  max bond:    {bl.max():.2f} nm  ({(bl>1).sum()} > 1 nm)  ← 2nd-cleanest pure-poly\n"
        f"  median bond: {np.median(bl):.3f} nm\n"
        f"\n"
        f"  Octa-upper trend (smaller base -> cleaner):\n"
        f"   tetra_octa:  4.94 nm  (1380 nt base)\n"
        f"   octa_octa:   {bl.max():.2f} nm  (2232 nt base)  ← NEW\n"
        f"   dodeca_octa: 6.05 nm  (5580 nt base)\n"
        f"\n"
        f"  Reinforces lesson #75: octa upper is universally clean,\n"
        f"  with smaller bases producing marginally better splices."
    )
    fig.text(0.005, 0.005, annot, fontsize=8, family="monospace",
             bbox=dict(boxstyle="round", fc="lightyellow", alpha=0.9))

    plt.suptitle(f"chimera_octa_octa -- 6th pure-poly ({n_nt} nt, max {bl.max():.2f} nm)\n"
                 f"symmetric homo-octa, 2nd-cleanest pure-poly variant",
                 fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/chimera_octa_octa_2026-05-12.png")
    out.parent.mkdir(exist_ok=True)
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
