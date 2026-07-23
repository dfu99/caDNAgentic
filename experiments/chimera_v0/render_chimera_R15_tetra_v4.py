"""Render NEW chimera_R15_tetra_v4 -- R+tetra+v4 sweep test at smallest R.

R=15 hemi + tetra upper (smallest poly) + v4 splicer. Tests if even
the smallest possible HEMI+tetra benefits from v4.

ANSWER: NO. Max bond 16.00 nm vs chimera_R15_tetra (v1): 7.70 nm.
v4 still loses by 8.3 nm even at smallest R. V10 rule confirmed
across full R-sweep for HEMI+tetra.

R + tetra splicer comparison:
  R=15+tetra+v1 (chimera_R15_tetra):    7.70 nm  ← winner
  R=15+tetra+v4 (chimera_R15_tetra_v4): 16.00 nm ← NEW (loses by 8.3)
  R=20+tetra+v1 (chimera_tetra):        7.70 nm  ← winner
  R=20+tetra+v4 (chimera_v4_tetra):     18.77 nm (loses by 11)

Confirms V10 rule: HEMI+tetra ALWAYS uses v1 regardless of R.
v4 only wins for HEMI+OCTA combination.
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
    base = Path("experiments/chimera_v0/iterations/chimera_R15_tetra_v4")
    n_nt, n_strands, rows = read_top(base / "chimera.top")
    pos = read_pos(base / "chimera.conf")
    hemi = pos[:N_HEMI]
    tetra = pos[N_HEMI:]
    _, scaf_len = Counter(r[0] for r in rows).most_common(1)[0]
    bl = bond_lengths(rows, pos)

    fig = plt.figure(figsize=(17, 6))
    ax1 = fig.add_subplot(141, projection="3d")
    ax1.scatter(hemi[:, 0], hemi[:, 1], hemi[:, 2], s=0.5, c="tab:blue", alpha=0.5,
                label=f"hemi R=15 ({len(hemi)} nt)")
    ax1.scatter(tetra[:, 0], tetra[:, 1], tetra[:, 2], s=2.5, c="magenta", alpha=0.85,
                label=f"tetra upper ({len(tetra)} nt)")
    ax1.set_xlabel("x"); ax1.set_ylabel("y"); ax1.set_zlabel("z")
    ax1.set_title("chimera_R15_tetra_v4 -- 3D view\nv4 LOSES even at smallest R")
    ax1.legend(loc="upper left", fontsize=8)
    ax1.view_init(elev=12, azim=30)
    rng = max(np.ptp(pos[:, 0]), np.ptp(pos[:, 1]), np.ptp(pos[:, 2])) / 2
    cx, cy, cz = pos[:, 0].mean(), pos[:, 1].mean(), pos[:, 2].mean()
    ax1.set_xlim(cx - rng, cx + rng); ax1.set_ylim(cy - rng, cy + rng); ax1.set_zlim(cz - rng, cz + rng)

    ax2 = fig.add_subplot(142)
    ax2.scatter(hemi[:, 0], hemi[:, 2], s=0.5, c="tab:blue", alpha=0.5, label="hemi R=15")
    ax2.scatter(tetra[:, 0], tetra[:, 2], s=2.5, c="magenta", alpha=0.85, label="tetra")
    ax2.set_xlabel("x (nm)"); ax2.set_ylabel("z (nm)"); ax2.set_aspect("equal")
    ax2.set_title("Side view (xz)")
    ax2.legend(loc="upper right", fontsize=8); ax2.grid(True, alpha=0.3)

    ax3 = fig.add_subplot(143)
    ax3.hist(bl, bins=60, range=(0, 17), color="magenta", alpha=0.85,
             label=f"all bonds (n={len(bl)})", edgecolor="black", linewidth=0.3)
    ax3.axvline(0.4, color="black", linestyle="--", alpha=0.5, label="canonical 0.4 nm")
    ax3.axvline(1.0, color="red", linestyle="--", alpha=0.5, label="anomalous threshold")
    ax3.set_yscale("log")
    ax3.set_xlabel("bond length (nm)"); ax3.set_ylabel("count")
    ax3.set_title(f"Bond-length distribution\nmax={bl.max():.2f} nm "
                  f"({(bl>1).sum()} anomalous)")
    ax3.legend(fontsize=7); ax3.grid(alpha=0.3)

    # R + tetra v1 vs v4 comparison
    ax4 = fig.add_subplot(144)
    cases = ["R=15+tetra\nv1", "R=15+tetra\nv4 (NEW)",
             "R=20+tetra\nv1", "R=20+tetra\nv4"]
    max_bonds = [7.70, 16.00, 7.70, 18.77]
    colors = ["green", "red", "green", "red"]
    bars = ax4.bar(range(4), max_bonds, color=colors, alpha=0.85, edgecolor="black")
    for b, mb in zip(bars, max_bonds):
        ax4.text(b.get_x() + b.get_width() / 2, mb + 0.3, f"{mb:.2f}",
                 ha="center", fontsize=10, fontweight="bold")
    ax4.axhline(0.4, color="black", linestyle="--", alpha=0.5, label="canonical")
    ax4.set_xticks(range(4)); ax4.set_xticklabels(cases, fontsize=8)
    ax4.set_ylabel("max backbone bond (nm)")
    ax4.set_title("R + tetra: v1 vs v4 across R-sweep\nv1 ALWAYS wins (V10 confirmed)")
    ax4.legend(fontsize=8); ax4.grid(axis="y", alpha=0.3)
    ax4.set_ylim(0, 21)

    annot = (
        f"NEW chimera_R15_tetra_v4 (V10 R-sweep test for tetra):\n"
        f"  total nt:    {n_nt} (FITS M13)\n"
        f"  strands:     {n_strands}\n"
        f"  scaffold:    {scaf_len} nt 1 closed loop (forced v4)\n"
        f"  hemi R=15:   {len(hemi)} nt\n"
        f"  tetra upper: {len(tetra)} nt (3 EQ frags)\n"
        f"  bbox:        {np.ptp(pos[:, 0]):.0f} x {np.ptp(pos[:, 1]):.0f} x {np.ptp(pos[:, 2]):.0f} nm\n"
        f"  max bond:    {bl.max():.2f} nm  ({(bl>1).sum()} > 1 nm)  ← v4 LOSES\n"
        f"  median bond: {np.median(bl):.3f} nm\n"
        f"\n"
        f"  R + tetra splicer comparison:\n"
        f"   R=15+tetra+v1:  7.70 nm  ← winner\n"
        f"   R=15+tetra+v4: {bl.max():.2f} nm  ← NEW (loses by 8.3 nm)\n"
        f"   R=20+tetra+v1:  7.70 nm  ← winner\n"
        f"   R=20+tetra+v4: 18.77 nm  (loses by 11 nm)\n"
        f"\n"
        f"  V10 CONFIRMED: HEMI+tetra ALWAYS uses v1.\n"
        f"  v1 baseline ~7.70 nm regardless of R (15 or 20).\n"
        f"  v4 worsens with R (16->18.77 nm)."
    )
    fig.text(0.005, 0.005, annot, fontsize=8, family="monospace",
             bbox=dict(boxstyle="round", fc="lightyellow", alpha=0.9))

    plt.suptitle(f"chimera_R15_tetra_v4 -- v4 LOSES even at smallest R ({n_nt} nt, max {bl.max():.2f} nm)",
                 fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/chimera_R15_tetra_v4_2026-05-12.png")
    out.parent.mkdir(exist_ok=True)
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
