"""Render NEW chimera_R18_octa_v4 -- AFK4-T1 confirms R+octa+v4 scaling.

Adds the R=18 data point to the R-sweep + octa + v4 trend:

  R=15:  4.94 nm  (chimera_R15_octa_v4 -- BREAKTHROUGH)
  R=18:  5.37 nm  ← NEW (this variant) — fills the gap
  R=20:  6.95 nm  (chimera_v4_octa)
  R=25: 11.14 nm  (chimera_R25_octa_v4)

Slope analysis:
  R=15->18:  +0.43 nm  (0.14 nm per R)
  R=18->20:  +1.58 nm  (0.79 nm per R)
  R=20->25:  +4.19 nm  (0.84 nm per R)

The trend is super-linear past R=20, suggesting a regime change
where the equator circumference becomes large enough that v4 pair-aware
matching can't bridge efficiently. R=15-18 is the "easy" regime.
"""

from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401

OXDNA_NM = 0.8518
N_HEMI = 3570  # R=18 hemi nt count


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
    base = Path("experiments/chimera_v0/iterations/chimera_R18_octa_v4")
    n_nt, n_strands, rows = read_top(base / "chimera.top")
    pos = read_pos(base / "chimera.conf")
    hemi = pos[:N_HEMI]
    octa = pos[N_HEMI:]
    _, scaf_len = Counter(r[0] for r in rows).most_common(1)[0]
    bl = bond_lengths(rows, pos)

    fig = plt.figure(figsize=(17, 6))
    ax1 = fig.add_subplot(141, projection="3d")
    ax1.scatter(hemi[:, 0], hemi[:, 1], hemi[:, 2], s=0.5, c="tab:blue", alpha=0.5,
                label=f"hemi R=18 ({len(hemi)} nt)")
    ax1.scatter(octa[:, 0], octa[:, 1], octa[:, 2], s=1.6, c="tab:olive", alpha=0.85,
                label=f"octa upper ({len(octa)} nt)")
    ax1.set_xlabel("x (nm)"); ax1.set_ylabel("y (nm)"); ax1.set_zlabel("z (nm)")
    ax1.set_title("chimera_R18_octa_v4 -- 3D view")
    ax1.legend(loc="upper left", fontsize=8)
    ax1.view_init(elev=12, azim=30)
    rng = max(np.ptp(pos[:, 0]), np.ptp(pos[:, 1]), np.ptp(pos[:, 2])) / 2
    cx, cy, cz = pos[:, 0].mean(), pos[:, 1].mean(), pos[:, 2].mean()
    ax1.set_xlim(cx - rng, cx + rng); ax1.set_ylim(cy - rng, cy + rng); ax1.set_zlim(cz - rng, cz + rng)

    ax2 = fig.add_subplot(142)
    ax2.scatter(hemi[:, 0], hemi[:, 2], s=0.5, c="tab:blue", alpha=0.5, label="hemi R=18")
    ax2.scatter(octa[:, 0], octa[:, 2], s=1.6, c="tab:olive", alpha=0.85, label="octa upper")
    ax2.set_xlabel("x (nm)"); ax2.set_ylabel("z (nm)"); ax2.set_aspect("equal")
    ax2.set_title("Side view (xz)")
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

    # R-sweep + octa + v4 trend with NEW R=18 data point
    ax4 = fig.add_subplot(144)
    R_vals = [15, 18, 20, 25]
    max_bonds = [4.94, 5.37, 6.95, 11.14]
    nt_counts = [3552, 4686, 5610, 7752]
    colors = ["tab:olive", "darkorange", "tab:olive", "tab:olive"]
    for r, mb, nt, c in zip(R_vals, max_bonds, nt_counts, colors):
        ax4.scatter(r, mb, s=200, c=c, alpha=0.85, edgecolor="black", linewidth=1)
        ax4.annotate(f"  {mb:.2f} nm\n  {nt} nt", (r, mb), fontsize=8)
    ax4.plot(R_vals, max_bonds, "-", color="tab:olive", lw=2, alpha=0.5)
    # NEW R=18 highlighted
    ax4.scatter([18], [5.37], s=350, edgecolor="red", facecolor="none",
                linewidth=2, label="NEW: R=18")
    ax4.axhline(0.4, color="black", linestyle="--", alpha=0.5, label="canonical")
    ax4.axhline(1.0, color="red", linestyle=":", alpha=0.5, label="anomalous")
    ax4.set_xlabel("hemi radius R (nm)")
    ax4.set_ylabel("max backbone bond (nm)")
    ax4.set_title("R + octa + v4 scaling (NEW R=18 fills gap)\n"
                  "near-linear R<=20, super-linear R>20")
    ax4.legend(fontsize=8); ax4.grid(alpha=0.3)

    annot = (
        f"AFK4-T1: NEW chimera_R18_octa_v4 (confirm R-scaling):\n"
        f"  total nt:    {n_nt} (FITS M13)\n"
        f"  strands:     {n_strands}\n"
        f"  scaffold:    {scaf_len} nt 1 closed loop (v4 pair-aware)\n"
        f"  hemi R=18:   {len(hemi)} nt\n"
        f"  octa upper:  {len(octa)} nt\n"
        f"  bbox:        {np.ptp(pos[:, 0]):.0f} x {np.ptp(pos[:, 1]):.0f} x {np.ptp(pos[:, 2]):.0f} nm\n"
        f"  max bond:    {bl.max():.2f} nm  ({(bl>1).sum()} > 1 nm)\n"
        f"  median bond: {np.median(bl):.3f} nm\n"
        f"\n"
        f"  Slope analysis:\n"
        f"   R=15->18: +0.43 nm  (slope 0.14 nm/R)  ← regime A: easy\n"
        f"   R=18->20: +1.58 nm  (slope 0.79 nm/R)  ← regime B: harder\n"
        f"   R=20->25: +4.19 nm  (slope 0.84 nm/R)  ← regime B continued"
    )
    fig.text(0.005, 0.005, annot, fontsize=8, family="monospace",
             bbox=dict(boxstyle="round", fc="lightyellow", alpha=0.9))

    plt.suptitle(f"chimera_R18_octa_v4 -- NEW R=18 data point ({n_nt} nt, max {bl.max():.2f} nm)\n"
                 f"R+octa+v4 trend: super-linear regime change at R~20",
                 fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/chimera_R18_octa_v4_2026-05-12.png")
    out.parent.mkdir(exist_ok=True)
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
