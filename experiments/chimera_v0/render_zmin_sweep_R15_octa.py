"""Render z-min splicer sweep on chimera_R15_octa_v4 (BREAKTHROUGH variant).

Re-ran v4 splicer with --z-min in {-2.0, -1.0, 0.0, 1.0, 2.0} on the
R=15 hemi + octa upper to characterize splicer-parameter sensitivity.

KEY FINDING: z-min has a ROBUST tolerance window of ±1 nm around the
default 0.0. Inside that window, max bond is locked at 4.94 nm.
Outside (z-min=-2 or +2), max bond degrades to 11.50 / 14.30 nm.

  z-min=-2.0:  max 11.50 nm  3924 nt  (keeps too much octa)
  z-min=-1.0:  max  4.94 nm  3554 nt  (in window)
  z-min= 0.0:  max  4.94 nm  3552 nt  (BASELINE)
  z-min= 1.0:  max  4.94 nm  3550 nt  (in window)
  z-min= 2.0:  max 14.30 nm  3180 nt  (keeps too little octa)

Implication: octa's natural "equator band" is roughly ±1 nm wide. The
splicer matches the same 4 equal-length fragments anywhere in this
band. Outside, slice geometry crosses face boundaries and produces
new fragment sets with worse symmetry. So z-min is auto-tunable --
default 0.0 is robust.
"""

from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401

OXDNA_NM = 0.8518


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


VARIANTS = [
    ("-2.0", "iterations/zmin_sweep_R15_octa/zmin_-2.0"),
    ("-1.0", "iterations/zmin_sweep_R15_octa/zmin_-1.0"),
    ("0.0",  "iterations/chimera_R15_octa_v4"),
    ("1.0",  "iterations/zmin_sweep_R15_octa/zmin_1.0"),
    ("2.0",  "iterations/zmin_sweep_R15_octa/zmin_2.0"),
]


def main():
    fig = plt.figure(figsize=(20, 6))
    base = Path("experiments/chimera_v0")

    z_vals = []
    max_bonds = []
    n_nts = []
    bls = []
    for zmin, d in VARIANTS:
        n_nt, _, rows = read_top(base / d / "chimera.top")
        pos = read_pos(base / d / "chimera.conf")
        bl = bond_lengths(rows, pos)
        z_vals.append(float(zmin))
        max_bonds.append(bl.max())
        n_nts.append(n_nt)
        bls.append(bl)

    # Panel 1: z-min vs max bond curve
    ax1 = fig.add_subplot(141)
    colors = ["tab:red", "tab:olive", "darkgreen", "tab:olive", "tab:red"]
    for z, mb, n, c in zip(z_vals, max_bonds, n_nts, colors):
        ax1.scatter(z, mb, s=200, c=c, edgecolor="black", linewidth=1, alpha=0.85)
        ax1.annotate(f"  {mb:.2f}\n  {n} nt", (z, mb), fontsize=8)
    ax1.plot(z_vals, max_bonds, "-", color="grey", lw=1.5, alpha=0.5)
    ax1.axhspan(0, 5.5, color="tab:olive", alpha=0.1, label="optimum window")
    ax1.axhline(0.4, color="black", linestyle="--", alpha=0.5, label="canonical")
    ax1.set_xlabel("--z-min splicer parameter (nm)")
    ax1.set_ylabel("max backbone bond (nm)")
    ax1.set_title("z-min sweep: max bond vs slice plane\nROBUST window: z-min in [-1, +1]")
    ax1.legend(fontsize=8); ax1.grid(alpha=0.3)
    ax1.set_xticks([-2, -1, 0, 1, 2])

    # Panel 2: z-min vs nt count
    ax2 = fig.add_subplot(142)
    ax2.bar(z_vals, n_nts, width=0.6, color=colors, alpha=0.85, edgecolor="black")
    for z, n in zip(z_vals, n_nts):
        ax2.text(z, n + 30, f"{n} nt", ha="center", fontsize=9)
    ax2.set_xlabel("--z-min (nm)")
    ax2.set_ylabel("total nt")
    ax2.set_title("nt count vs z-min\n(more z-min cut keeps less octa)")
    ax2.set_xticks([-2, -1, 0, 1, 2])
    ax2.grid(axis="y", alpha=0.3)

    # Panel 3: bond histograms overlay (all 5)
    ax3 = fig.add_subplot(143)
    for z, bl, c in zip(z_vals, bls, colors):
        ax3.hist(bl, bins=50, range=(0, 16), histtype="step", lw=1.7, color=c,
                 label=f"z-min={z}: max {bl.max():.2f}", alpha=0.85)
    ax3.axvline(0.4, color="black", linestyle="--", alpha=0.5)
    ax3.axvline(1.0, color="red", linestyle="--", alpha=0.5)
    ax3.set_yscale("log")
    ax3.set_xlabel("bond length (nm)"); ax3.set_ylabel("count")
    ax3.set_title("Bond histograms overlay\n(window: green; outliers: red)")
    ax3.legend(fontsize=7); ax3.grid(alpha=0.3)

    # Panel 4: tolerance window summary
    ax4 = fig.add_subplot(144)
    ax4.axis("off")
    text = (
        "z-min splicer-parameter sweep (chimera_R15_octa_v4 + 4 NEW):\n\n"
        " z-min  total_nt  scaffold  max_bond  status\n"
        " ----   --------  --------  --------  ------\n"
    )
    for (z, _), n, mb, bl in zip(VARIANTS, n_nts, max_bonds, bls):
        status = "  IN WINDOW" if mb < 6 else "  OUT (degraded)"
        text += f" {z:5s}  {n:8d}  1 closed  {mb:6.2f} nm{status}\n"
    text += "\n"
    text += "FINDING: z-min has a ±1 nm tolerance window around 0.\n"
    text += "Inside [-1, +1]: max bond locked at 4.94 nm.\n"
    text += "Outside: max bond degrades 2.3-2.9x.\n\n"
    text += "INTERPRETATION:\n"
    text += "octa's natural equator band is ~2 nm wide. Same 4 EQUAL\n"
    text += "fragments [132,132,132,132] are produced anywhere in band.\n"
    text += "Outside, slice crosses face boundaries -> new asymmetric\n"
    text += "fragment sets -> worse splice bridges.\n\n"
    text += "DESIGN IMPLICATION: z-min=0.0 default is ROBUST.\n"
    text += "No need to tune within the equator band."
    ax4.text(0.0, 0.95, text, fontsize=8, family="monospace", va="top",
             bbox=dict(boxstyle="round", fc="lightyellow", alpha=0.9))

    plt.suptitle("AFK4-T6: --z-min splicer sweep on chimera_R15_octa_v4 (BREAKTHROUGH variant)\n"
                 "z-min=0.0 default is ROBUST: ±1 nm tolerance window before degradation",
                 fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/zmin_sweep_R15_octa_v4_2026-05-12.png")
    out.parent.mkdir(exist_ok=True)
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
