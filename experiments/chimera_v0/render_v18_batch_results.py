#!/usr/bin/env python3
"""V18 batch results — 4 new pipeline-validated chimeras."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


# Pre-existing + AFK20-T1 new batch
ALL_V18_RESULTS = [
    # (variant, energy, nt, class)
    ("R10_J34_v12b",     -1.16,  7248, "hemi+poly"),
    ("tetra_J34_v12b",   -1.14,  7356, "pure-poly"),
    ("R9_cube_v12b",     -1.09,  2438, "hemi+poly"),
    ("R10_cube_v12",     -1.08,  2564, "hemi+poly"),
    ("R9_R12_ovoid",     -1.06,  2334, "hemi+hemi asym"),
    ("R12_octa_v18",     -1.05,  3198, "hemi+poly (NEW T-V18-batch)"),
    ("R9_tetra_v12",     -1.02,  1623, "hemi+poly"),
    ("R12_cube_v12",     -1.02,  3110, "hemi+poly LEADER"),
    ("R18_icosa_v14",    -1.02,  7592, "hemi+poly"),
    ("R20_dodeca_v18",   -1.00,  7758, "hemi+poly (NEW T-V18-batch)"),
    ("R20_J34_v18",      -0.98, 10734, "hemi+poly (May 5 RESCUE)"),
    ("R12_R9_domecap",   -0.96,  2304, "hemi+hemi inv"),
    ("R15_cube_v18",     -0.96,  3812, "hemi+poly (NEW T-V18-batch)"),
    ("dodeca_dodeca",    -0.90,  9690, "pure-poly"),
    ("R15_tetra_v18",    -0.89,  2901, "hemi+poly (NEW T-V18-batch)"),
    ("tetra_R9_saucer",  -0.89,  1866, "poly+hemi sauc"),
    ("cube_R9_saucer",   -0.84,  2982, "poly+hemi sauc"),
    ("R18_tetra_v18",    -0.84,  3812, "hemi+poly (NEW T-V18-batch)"),
    ("dodeca_R12_sauc",  -0.74,  7032, "poly+hemi sauc"),
    ("dodeca_R9_sauc",   -0.69,  6330, "poly+hemi sauc"),
    ("icosa_R9_sauc",    -0.69,  6330, "poly+hemi sauc"),
    ("icosa_tetra",      -0.67,  6321, "pure-poly"),
]


def main():
    sorted_r = sorted(ALL_V18_RESULTS, key=lambda r: r[1])
    _, ax = plt.subplots(figsize=(13, 11))
    class_colors = {
        "hemi+poly LEADER":             "tab:green",
        "hemi+poly":                    "tab:blue",
        "hemi+poly (NEW T-V18-batch)":  "tab:cyan",
        "hemi+poly (May 5 RESCUE)":     "tab:brown",
        "pure-poly":                    "tab:orange",
        "hemi+hemi asym":               "tab:purple",
        "hemi+hemi inv":                "tab:purple",
        "poly+hemi sauc":               "tab:gray",
    }
    y = list(range(len(sorted_r)))
    energies = [r[1] for r in sorted_r]
    colors = [class_colors[r[3]] for r in sorted_r]
    ax.barh(y, energies, color=colors, edgecolor="black")
    for i, (lbl, e, nt, cls) in enumerate(sorted_r):
        new_tag = " ★ NEW" if "NEW T-V18-batch" in cls else ""
        ax.text(e - 0.04, i, f"{e:.2f}", va="center", ha="right",
                fontsize=9, color="white", fontweight="bold")
        ax.text(0.04, i, f"{lbl} ({nt} nt){new_tag}",
                va="center", ha="left", fontsize=9,
                fontweight="bold" if "NEW" in new_tag else "normal")
    ax.axvline(-1.0, ls="--", c="gray", alpha=0.6, label="canonical dsDNA")
    ax.axvline(0, ls="-", c="black", alpha=0.4)
    ax.set_yticks([])
    ax.set_xlabel("final oxDNA energy per nt", fontsize=11)
    ax.set_title("AFK20-T1: V18 batch validated — 22 chimeras (4 NEW this turn)\n"
                 "R20+dodeca @ -1.00/nt exactly canonical; R15/R18+tetra/cube all stable",
                 fontsize=11, fontweight="bold")
    ax.invert_yaxis()
    ax.set_xlim(-1.3, 0.3)
    ax.grid(alpha=0.3, axis="x")
    for cls, color in class_colors.items():
        ax.barh([], [], color=color, edgecolor="black", label=cls)
    ax.legend(fontsize=8, loc="lower right")
    plt.tight_layout()
    out = Path("figures/v18_batch_results_2026-05-20.png")
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
