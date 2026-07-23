"""Render NEW chimera_R22_octa_v4 -- AFK12 R-sweep gap fill.

Fills the R=22 data point in the R+octa+v4 sweep curve. Now have
all 5 R values measured: R=15, 18, 20, 22, 25.

R + octa + v4 sweep (max bond):
  R=15:  4.94 nm  (regime A: easy)
  R=18:  5.37 nm  (regime A)
  R=20:  6.95 nm  (regime B begins)
  R=22:  8.31 nm  ← NEW
  R=25: 11.14 nm  (regime B continues)

Slope analysis:
  R=15->18: 0.14 nm/R  (regime A)
  R=18->20: 0.79 nm/R  (regime B onset)
  R=20->22: 0.68 nm/R  (regime B)
  R=22->25: 0.94 nm/R  (regime B continues)

The regime change at R~18-20 (lesson #72) is now well-quantified
with all 5 data points. R<=18 regime A averages 0.14 nm/R; R>=20
regime B averages 0.80 nm/R.
"""

from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401

OXDNA_NM = 0.8518
N_HEMI = 5124  # R=22 hemi nt count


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
    base = Path("experiments/chimera_v0/iterations/chimera_R22_octa_v4")
    n_nt, n_strands, rows = read_top(base / "chimera.top")
    pos = read_pos(base / "chimera.conf")
    hemi = pos[:N_HEMI]
    octa = pos[N_HEMI:]
    _, scaf_len = Counter(r[0] for r in rows).most_common(1)[0]
    bl = bond_lengths(rows, pos)

    fig = plt.figure(figsize=(17, 6))
    ax1 = fig.add_subplot(141, projection="3d")
    ax1.scatter(hemi[:, 0], hemi[:, 1], hemi[:, 2], s=0.4, c="tab:blue", alpha=0.5,
                label=f"hemi R=22 ({len(hemi)} nt)")
    ax1.scatter(octa[:, 0], octa[:, 1], octa[:, 2], s=1.4, c="tab:olive", alpha=0.85,
                label=f"octa upper ({len(octa)} nt)")
    ax1.set_xlabel("x"); ax1.set_ylabel("y"); ax1.set_zlabel("z")
    ax1.set_title("chimera_R22_octa_v4 -- 3D view\nfills R=22 gap in R+octa+v4 sweep")
    ax1.legend(loc="upper left", fontsize=8)
    ax1.view_init(elev=12, azim=30)
    rng = max(np.ptp(pos[:, 0]), np.ptp(pos[:, 1]), np.ptp(pos[:, 2])) / 2
    cx, cy, cz = pos[:, 0].mean(), pos[:, 1].mean(), pos[:, 2].mean()
    ax1.set_xlim(cx - rng, cx + rng); ax1.set_ylim(cy - rng, cy + rng); ax1.set_zlim(cz - rng, cz + rng)

    ax2 = fig.add_subplot(142)
    ax2.scatter(hemi[:, 0], hemi[:, 2], s=0.4, c="tab:blue", alpha=0.5, label="hemi R=22")
    ax2.scatter(octa[:, 0], octa[:, 2], s=1.4, c="tab:olive", alpha=0.85, label="octa")
    ax2.set_xlabel("x (nm)"); ax2.set_ylabel("z (nm)"); ax2.set_aspect("equal")
    ax2.set_title("Side view (xz)")
    ax2.legend(loc="upper right", fontsize=8); ax2.grid(True, alpha=0.3)

    ax3 = fig.add_subplot(143)
    ax3.hist(bl, bins=60, range=(0, 9), color="tab:olive", alpha=0.85,
             label=f"all bonds (n={len(bl)})", edgecolor="black", linewidth=0.3)
    ax3.axvline(0.4, color="black", linestyle="--", alpha=0.5, label="canonical 0.4 nm")
    ax3.axvline(1.0, color="red", linestyle="--", alpha=0.5, label="anomalous threshold")
    ax3.set_yscale("log")
    ax3.set_xlabel("bond length (nm)"); ax3.set_ylabel("count")
    ax3.set_title(f"Bond-length distribution\nmax={bl.max():.2f} nm "
                  f"({(bl>1).sum()} anomalous)")
    ax3.legend(fontsize=7); ax3.grid(alpha=0.3)

    # Complete R+octa+v4 sweep curve
    ax4 = fig.add_subplot(144)
    R_vals = [15, 18, 20, 22, 25]
    max_bonds = [4.94, 5.37, 6.95, 8.31, 11.14]
    nt_counts = [3552, 4686, 5610, 6240, 7752]
    colors = ["tab:olive"] * 5
    colors[3] = "darkorange"  # NEW R=22
    for r, mb, n, c in zip(R_vals, max_bonds, nt_counts, colors):
        ax4.scatter(r, mb, s=300, c=c, alpha=0.85, edgecolor="black", linewidth=1.5)
        ax4.annotate(f"  {mb:.2f} nm\n  {n} nt", (r, mb), fontsize=8)
    ax4.plot(R_vals, max_bonds, "-", color="grey", lw=1.5, alpha=0.5)
    # Highlight regime A vs B
    ax4.axvspan(14, 19, alpha=0.15, color="green", label="A: easy (<0.2 nm/R)")
    ax4.axvspan(19, 26, alpha=0.15, color="red", label="B: hard (~0.8 nm/R)")
    ax4.scatter([22], [8.31], s=400, edgecolor="red", facecolor="none", linewidth=2, label="NEW R=22")
    ax4.axhline(0.4, color="black", linestyle="--", alpha=0.5)
    ax4.set_xlabel("hemi radius R (nm)")
    ax4.set_ylabel("max backbone bond (nm)")
    ax4.set_title("R + octa + v4 sweep -- COMPLETE\nregime change at R~18-20 (lesson #72)")
    ax4.legend(fontsize=7); ax4.grid(alpha=0.3)
    ax4.set_xticks(R_vals)

    annot = (
        f"NEW chimera_R22_octa_v4 (R-sweep gap fill):\n"
        f"  total nt:    {n_nt} (FITS M13)\n"
        f"  strands:     {n_strands}\n"
        f"  scaffold:    {scaf_len} nt 1 closed loop (v4)\n"
        f"  hemi R=22:   {len(hemi)} nt\n"
        f"  octa upper:  {len(octa)} nt\n"
        f"  bbox:        {np.ptp(pos[:, 0]):.0f} x {np.ptp(pos[:, 1]):.0f} x {np.ptp(pos[:, 2]):.0f} nm\n"
        f"  max bond:    {bl.max():.2f} nm  ({(bl>1).sum()} > 1 nm)\n"
        f"  median bond: {np.median(bl):.3f} nm\n"
        f"\n"
        f"  R + octa + v4 COMPLETE sweep:\n"
        f"   R=15:  4.94 nm\n"
        f"   R=18:  5.37 nm\n"
        f"   R=20:  6.95 nm\n"
        f"   R=22:  {bl.max():.2f} nm  ← NEW\n"
        f"   R=25: 11.14 nm\n"
        f"\n"
        f"  Slope analysis:\n"
        f"   R=15->18: 0.14 nm/R  (regime A)\n"
        f"   R=18->20: 0.79 nm/R  (regime B onset)\n"
        f"   R=20->22: 0.68 nm/R  (regime B)\n"
        f"   R=22->25: 0.94 nm/R  (regime B continues)"
    )
    fig.text(0.005, 0.005, annot, fontsize=8, family="monospace",
             bbox=dict(boxstyle="round", fc="lightyellow", alpha=0.9))

    plt.suptitle(f"chimera_R22_octa_v4 -- R+octa+v4 sweep COMPLETE ({n_nt} nt, max {bl.max():.2f} nm)",
                 fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/chimera_R22_octa_v4_2026-05-12.png")
    out.parent.mkdir(exist_ok=True)
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
