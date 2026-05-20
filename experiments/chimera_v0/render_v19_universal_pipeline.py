#!/usr/bin/env python3
"""V19 universal pipeline schematic — final project splicer."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt


def main():
    fig, ax = plt.subplots(figsize=(15, 7))
    ax.set_xlim(0, 100); ax.set_ylim(0, 30); ax.axis("off")

    # Main pipeline row (V18)
    stages = [
        (5,  20, "INPUTS",      "tab:gray",   "hemi + poly\nor hemi + hemi"),
        (20, 20, "V14",         "tab:orange", "predictor\n+ chimera\ncheck"),
        (35, 20, "V12b",        "tab:blue",   "NN-pair\nsplice"),
        (50, 20, "V16",         "tab:purple", "bond shrink\n<1.5 nm"),
        (65, 20, "V17",         "tab:green",  "strand\nrenumber"),
        (80, 20, "oxDNA min",   "tab:red",    "T=277K\nforce 0.01"),
    ]
    for x, y, title, color, sub in stages:
        ax.add_patch(mpatches.Rectangle((x - 5, y - 5), 10, 10,
                                          edgecolor="black", facecolor=color,
                                          alpha=0.6))
        ax.text(x, y + 1.5, title, ha="center", fontsize=10, fontweight="bold")
        ax.text(x, y - 1.5, sub, ha="center", fontsize=8)

    for i in range(len(stages) - 1):
        ax.annotate("", (stages[i+1][0] - 5, 20), (stages[i][0] + 5, 20),
                    arrowprops=dict(arrowstyle="->", color="black", lw=1.5))

    # Output / decision diamond
    ax.add_patch(mpatches.Polygon([(92, 20), (95, 23), (98, 20), (95, 17)],
                                    edgecolor="black", facecolor="yellow",
                                    alpha=0.5))
    ax.text(95, 20, "stable?", ha="center", fontsize=9, fontweight="bold")

    # YES branch
    ax.annotate("", (95, 28), (95, 23),
                arrowprops=dict(arrowstyle="->", color="green", lw=2))
    ax.text(95, 28, "✓ DONE", ha="center", fontsize=11,
            color="darkgreen", fontweight="bold")

    # NO branch (fallback)
    ax.annotate("", (90, 17), (95, 17),
                arrowprops=dict(arrowstyle="->", color="red", lw=2))
    ax.add_patch(mpatches.Rectangle((48, 7), 10, 10,
                                      edgecolor="black", facecolor="tab:cyan",
                                      alpha=0.6))
    ax.text(53, 13.5, "V16b", ha="center", fontsize=10, fontweight="bold")
    ax.text(53, 11, "symmetry-break\n0.1 nm RMS", ha="center", fontsize=8)
    ax.annotate("", (58, 12), (90, 17),
                arrowprops=dict(arrowstyle="-", color="red", lw=1.5,
                                 connectionstyle="arc3,rad=-0.3"))

    # Loop back to V17
    ax.annotate("", (62, 17), (58, 12),
                arrowprops=dict(arrowstyle="->", color="red", lw=1.5))
    ax.text(70, 9, "(V17 + oxDNA again on perturbed config)",
            fontsize=9, color="red", style="italic")

    ax.text(50, 1, "V19: V18 → if fail, V16b → V17 → oxDNA → stable",
            ha="center", fontsize=12, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.5", facecolor="lightyellow",
                      edgecolor="purple"))

    plt.suptitle("V19 universal splicer (lesson #152) — final project canonical pipeline\n"
                 "Handles all chimera classes including matched-R hemi+hemi via auto-fallback",
                 fontsize=12, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/v19_universal_pipeline_2026-05-20.png")
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
