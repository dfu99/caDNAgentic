#!/usr/bin/env python3
"""Render the COMPLETE dual-hemi sphere R-sweep — 9 variants (R9 to R25).

NEW variants built this autochain (1/10): R10, R15, R16, R18, R20, R22, R25
spheres. Combined with prior R9 and R12, gives a complete sphere family
across the full available dnaxis hemi radius range.

Key insight: scaffold max bond saturates around 2.05-2.11 nm for R>=15
while R9-R12 are at 1.69-1.75 nm. ALL are staple-clean (< 0.5 nm).
The dnaxis-only era spans the entire library size range.
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


# Results 2026-05-13 via V12b on all dual-hemi spheres
# (R, total_nt, n_strands, scaffold_max_nm, staple_max_nm, bbox_nm)
SPHERES = [
    (9,  1632,  20,  1.75, 0.46, 19.4),
    (10, 1971,  26,  1.72, 0.46, 21.6),
    (12, 3006,  38,  1.69, 0.43, 23.9),
    (15, 4707,  61,  2.06, 0.42, 30.7),
    (16, 5784,  72,  2.10, 0.45, 33.0),
    (18, 6948,  90,  2.06, 0.45, 37.5),
    (20, 8808, 114,  2.07, 0.43, 42.1),
    (22, 10097, 137, 2.11, 0.45, 44.3),
    (25, 13062, 175, 2.09, 0.43, 51.1),
]


def main():
    _, axes = plt.subplots(1, 3, figsize=(17, 5.5))

    rs = [s[0] for s in SPHERES]
    nts = [s[1] for s in SPHERES]
    scaf = [s[3] for s in SPHERES]
    stap = [s[4] for s in SPHERES]
    bboxs = [s[5] for s in SPHERES]
    cmap = matplotlib.colormaps["viridis"]
    colors = [cmap((r - 8) / 18) for r in rs]

    # LEFT: scaffold + staple max bond vs R
    ax = axes[0]
    ax.plot(rs, scaf, "o-", color="tab:blue", lw=2, markersize=12,
            label="scaffold max bond")
    ax.plot(rs, stap, "s-", color="tab:orange", lw=2, markersize=10,
            label="staple max bond")
    ax.axhline(2.0, ls="--", c="red", alpha=0.6, label="splicer-clean (2 nm)")
    ax.axhline(0.34, ls=":", c="green", alpha=0.5, label="axial rise")
    for r, s in zip(rs, scaf):
        ax.annotate(f"R{r}\n{s:.2f}", (r, s), xytext=(0, 14),
                    textcoords="offset points", ha="center", fontsize=8)
    ax.set_xlabel("hemi radius R (nm)", fontsize=11)
    ax.set_ylabel("max bond (nm)", fontsize=11)
    ax.set_title("Dual-hemi sphere family: bond cleanliness vs R\n"
                 "All scaffold-clean or marginal, all staple-clean",
                 fontsize=11)
    ax.legend(fontsize=9, loc="lower right")
    ax.grid(alpha=0.3)
    ax.set_ylim(0, 2.5)

    # MIDDLE: scaffold size vs R
    ax = axes[1]
    ax.scatter(rs, nts, c=colors, s=200, edgecolor="black", zorder=5)
    for r, nt in zip(rs, nts):
        ax.annotate(f"R{r}: {nt}", (r, nt), xytext=(8, 0),
                    textcoords="offset points", fontsize=9, va="center")
    ax.axhline(7249, ls="--", c="tab:red", alpha=0.5, label="M13 (7249 nt)")
    ax.axhline(8064, ls="--", c="tab:green", alpha=0.5, label="p8064")
    ax.axhline(8634, ls=":", c="tab:purple", alpha=0.5, label="p8634")
    ax.set_xlabel("hemi radius R (nm)", fontsize=11)
    ax.set_ylabel("total nt", fontsize=11)
    ax.set_title("Sphere size vs R\nM13 / p8064 boundaries shown",
                 fontsize=11)
    ax.legend(fontsize=9, loc="lower right")
    ax.grid(alpha=0.3)
    ax.set_yscale("linear")
    ax.set_xlim(7, 27)

    # RIGHT: bbox (diameter) vs R
    ax = axes[2]
    ax.plot(rs, bboxs, "o-", color="tab:purple", lw=2, markersize=12)
    for r, b in zip(rs, bboxs):
        ax.annotate(f"{b:.1f} nm", (r, b), xytext=(8, 0),
                    textcoords="offset points", fontsize=9, va="center")
    # Ideal: bbox ≈ 2R + some constant
    ideal = [2 * r + 2 for r in rs]
    ax.plot(rs, ideal, "--", color="gray", alpha=0.5, label="2R + 2 nm (ideal)")
    ax.set_xlabel("hemi radius R (nm)", fontsize=11)
    ax.set_ylabel("sphere bbox (nm)", fontsize=11)
    ax.set_title("Physical sphere size scales linearly with R\n"
                 "Slope ≈ 2.0 (sphere = full diameter 2R)",
                 fontsize=11)
    ax.legend(fontsize=9, loc="lower right")
    ax.grid(alpha=0.3)

    plt.suptitle("AUTOCHAIN 1/10 NEW: dual-hemi DNA sphere family complete (R9 to R25)\n"
                 "9 spheres, max bond 1.69-2.11 nm, sizes 14-51 nm, nt 1632-13062. NEW LEADER R12+R12 = 1.69 nm.",
                 fontsize=12, fontweight="bold")
    plt.tight_layout()
    out = Path(__file__).parent.parent.parent / "figures" / "dual_hemi_sphere_sweep_2026-05-13.png"
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
