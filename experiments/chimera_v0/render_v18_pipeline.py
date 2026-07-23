#!/usr/bin/env python3
"""V18 canonical pipeline schematic."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches


def main():
    fig, ax = plt.subplots(figsize=(13, 5.5))
    ax.set_xlim(0, 100); ax.set_ylim(0, 30); ax.axis("off")

    # Stages
    stages = [
        (5,  15, "INPUTS",           "tab:gray",   "DNAxiS hemi\n+ pyDAEDALUS poly"),
        (22, 15, "V14",              "tab:orange", "predictor\n+ TRUE check"),
        (42, 15, "V12b",             "tab:blue",   "NN-pair splice"),
        (62, 15, "V16",              "tab:purple", "bond shrink\n<1.5 nm"),
        (78, 15, "V17",              "tab:green",  "strand\nrenumber"),
        (95, 15, "oxDNA min",        "tab:red",    "T=277K\nforce_far=0.01"),
    ]
    for x, y, title, color, sub in stages:
        ax.add_patch(mpatches.Rectangle((x - 5, y - 7), 10, 14,
                                          edgecolor="black", facecolor=color,
                                          alpha=0.6))
        ax.text(x, y + 3, title, ha="center", fontsize=11, fontweight="bold")
        ax.text(x, y - 3, sub, ha="center", fontsize=8)

    # Arrows
    for i in range(len(stages) - 1):
        x_from = stages[i][0] + 5
        x_to = stages[i + 1][0] - 5
        ax.annotate("", (x_to, 15), (x_from, 15),
                    arrowprops=dict(arrowstyle="->", color="black", lw=1.5))

    # Output label below
    ax.text(50, 2, "OUTPUT: wet-lab-validated chimera with final energy report (target ≈ -1.0/nt)",
            ha="center", fontsize=11, fontweight="bold")

    plt.suptitle("V18 canonical end-to-end pipeline (lesson #146)\n"
                 "Single command: splice_chimera_v18.py — V14 → V12b → V16 → V17 → oxDNA",
                 fontsize=12, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/v18_pipeline_2026-05-20.png")
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
