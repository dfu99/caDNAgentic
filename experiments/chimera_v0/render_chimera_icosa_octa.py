"""Render NEW chimera_icosa_octa -- AFK6-T1, tests lesson #78.

Icosa base (5580 nt, 20 triangular faces) + octa upper (1116 nt) via v1
splicer. Tests lesson #78 prediction: triangular-faced base produces
cleaner splice than square/pentagonal.

Result: max bond 5.88 nm. Beats dodeca_octa (6.05 nm, pentagonal) and
cube_octa (6.08 nm, square). Confirms triangular > non-triangular bases.

But icosa loses to tetra_octa (4.94) and octa_octa (5.15) -- both also
triangular-faced. So lesson #78 needs refinement: triangular face shape
helps, but smaller bases also help (less z-flipped structure to bridge).

Updated rule: prefer SMALL TRIANGULAR-FACED bases. tetra > octa > icosa.
For non-triangular bases, dodeca (pent) > cube (square).
"""

from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401

OXDNA_NM = 0.8518
N_BASE = 5580  # full icosa nt count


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
    base = Path("experiments/chimera_v0/iterations/chimera_icosa_octa")
    n_nt, n_strands, rows = read_top(base / "chimera.top")
    pos = read_pos(base / "chimera.conf")
    icosa = pos[:N_BASE]
    octa = pos[N_BASE:]
    _, scaf_len = Counter(r[0] for r in rows).most_common(1)[0]
    bl = bond_lengths(rows, pos)

    fig = plt.figure(figsize=(17, 6))
    ax1 = fig.add_subplot(141, projection="3d")
    ax1.scatter(icosa[:, 0], icosa[:, 1], icosa[:, 2], s=1.0, c="tab:cyan", alpha=0.7,
                label=f"icosa base ({len(icosa)} nt, 20 tri faces)")
    ax1.scatter(octa[:, 0], octa[:, 1], octa[:, 2], s=2.5, c="tab:olive", alpha=0.85,
                label=f"octa upper ({len(octa)} nt, 8 tri faces)")
    ax1.set_xlabel("x"); ax1.set_ylabel("y"); ax1.set_zlabel("z")
    ax1.set_title("chimera_icosa_octa -- 3D view\nicosa base + octa upper (both tri-faced)")
    ax1.legend(loc="upper left", fontsize=8)
    ax1.view_init(elev=12, azim=30)
    rng = max(np.ptp(pos[:, 0]), np.ptp(pos[:, 1]), np.ptp(pos[:, 2])) / 2
    cx, cy, cz = pos[:, 0].mean(), pos[:, 1].mean(), pos[:, 2].mean()
    ax1.set_xlim(cx - rng, cx + rng); ax1.set_ylim(cy - rng, cy + rng); ax1.set_zlim(cz - rng, cz + rng)

    ax2 = fig.add_subplot(142)
    ax2.scatter(icosa[:, 0], icosa[:, 2], s=1.0, c="tab:cyan", alpha=0.7, label="icosa base")
    ax2.scatter(octa[:, 0], octa[:, 2], s=2.5, c="tab:olive", alpha=0.85, label="octa upper")
    ax2.set_xlabel("x (nm)"); ax2.set_ylabel("z (nm)"); ax2.set_aspect("equal")
    ax2.set_title("Side view (xz) -- big icosa + small octa cap")
    ax2.legend(loc="upper right", fontsize=8); ax2.grid(True, alpha=0.3)

    ax3 = fig.add_subplot(143)
    ax3.hist(bl, bins=60, range=(0, 6.5), color="tab:olive", alpha=0.85,
             label=f"all bonds (n={len(bl)})", edgecolor="black", linewidth=0.3)
    ax3.axvline(0.4, color="black", linestyle="--", alpha=0.5, label="canonical 0.4 nm")
    ax3.axvline(1.0, color="red", linestyle="--", alpha=0.5, label="anomalous threshold")
    ax3.set_yscale("log")
    ax3.set_xlabel("bond length (nm)"); ax3.set_ylabel("count")
    ax3.set_title(f"Bond-length distribution\nmax={bl.max():.2f} nm "
                  f"({(bl>1).sum()} anomalous)")
    ax3.legend(fontsize=7); ax3.grid(alpha=0.3)

    # All bases-with-octa-upper updated
    ax4 = fig.add_subplot(144)
    bases = ["tetra", "octa", "icosa", "dodeca", "cube"]
    base_nts = [1380, 2232, 5580, 5580, 2232]
    max_bonds = [4.94, 5.15, 5.88, 6.05, 6.08]
    base_faces = ["tri", "tri", "tri", "pent", "sq"]
    colors = ["magenta", "tab:olive", "tab:cyan", "darkgoldenrod", "tab:brown"]
    bars = ax4.bar(bases, max_bonds, color=colors, alpha=0.85, edgecolor="black")
    for b, mb, n, f in zip(bars, max_bonds, base_nts, base_faces):
        ax4.text(b.get_x() + b.get_width() / 2, mb + 0.05,
                 f"{mb:.2f}\n{n}nt\n{f}", ha="center", fontsize=7)
    ax4.axhline(0.4, color="black", linestyle="--", alpha=0.5, label="canonical")
    ax4.set_ylabel("max backbone bond (nm)")
    ax4.set_title("Bases-with-octa-upper RANKING\nicosa (NEW): tri-faced WINS over square/pent")
    ax4.legend(fontsize=8); ax4.grid(axis="y", alpha=0.3)
    ax4.set_ylim(0, 7)

    annot = (
        f"NEW chimera_icosa_octa (9th pure-poly, tests lesson #78):\n"
        f"  total nt:    {n_nt} (FITS M13 with 25 nt to spare)\n"
        f"  strands:     {n_strands}\n"
        f"  scaffold:    {scaf_len} nt 1 closed loop (v1 splicer)\n"
        f"  icosa base:  {len(icosa)} nt (20 triangular faces)\n"
        f"  octa upper:  {len(octa)} nt (8 triangular faces)\n"
        f"  bbox:        {np.ptp(pos[:, 0]):.0f} x {np.ptp(pos[:, 1]):.0f} x {np.ptp(pos[:, 2]):.0f} nm\n"
        f"  max bond:    {bl.max():.2f} nm  ({(bl>1).sum()} > 1 nm)\n"
        f"  median bond: {np.median(bl):.3f} nm\n"
        f"\n"
        f"  REFINED bases-with-octa ranking (lesson #78 + size effect):\n"
        f"   tetra  (1380 nt tri)  4.94 nm  ← WINNER\n"
        f"   octa   (2232 nt tri)  5.15 nm\n"
        f"   icosa  (5580 nt tri)  {bl.max():.2f} nm  ← NEW (tri beats square+pent)\n"
        f"   dodeca (5580 nt pent) 6.05 nm\n"
        f"   cube   (2232 nt sq)   6.08 nm  (smallest non-tri = WORST)\n"
        f"\n"
        f"  Refined rule: SMALL TRIANGULAR-FACED bases are best.\n"
        f"  Triangular face shape > non-triangular even at large size."
    )
    fig.text(0.005, 0.005, annot, fontsize=8, family="monospace",
             bbox=dict(boxstyle="round", fc="lightyellow", alpha=0.9))

    plt.suptitle(f"chimera_icosa_octa -- tests lesson #78 ({n_nt} nt, max {bl.max():.2f} nm)\n"
                 f"icosa (triangular) BEATS cube (square) and dodeca (pentagonal)",
                 fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/chimera_icosa_octa_2026-05-12.png")
    out.parent.mkdir(exist_ok=True)
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
