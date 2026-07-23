#!/usr/bin/env python3
"""AFK17-T3: ssDNA-loop annotation summary across 8 WC-sequenced chimeras."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


# (variant, n_loops, n_T_bases_replaced, scaffold_class)
RESULTS = [
    ("R12_R12 sphere",     0,  0, "pure-dnaxis"),
    ("R12_cube_v12",       12, 24, "TRUE chimera (hemi+poly)"),
    ("R10_cube_v12",       12, 24, "TRUE chimera"),
    ("R9_cube_v12b",       12, 24, "TRUE chimera"),
    ("icosa_tetra_v12b",   37, 62, "pure-poly"),
    ("R10_J34_v12b",       43, 62, "TRUE chimera"),
    ("tetra_J34_v12b",     55, 85, "pure-poly"),
    ("dodeca_dodeca_v12b", 90, 90, "pure-poly"),
]


def main():
    _, ax = plt.subplots(figsize=(13, 6))
    labels = [r[0] for r in RESULTS]
    loops = [r[1] for r in RESULTS]
    bases = [r[2] for r in RESULTS]
    cls = [r[3] for r in RESULTS]
    colors = {"pure-dnaxis":"tab:blue", "TRUE chimera (hemi+poly)":"tab:green",
              "TRUE chimera":"tab:green", "pure-poly":"tab:purple"}
    bar_colors = [colors[c] for c in cls]
    x = range(len(RESULTS))
    width = 0.35
    ax.bar([i - width/2 for i in x], loops, width, color=bar_colors,
           edgecolor="black", label="N-loops detected")
    ax.bar([i + width/2 for i in x], bases, width, color="lightgray",
           edgecolor="black", label="T bases inserted (total)")
    for i, (l, b) in enumerate(zip(loops, bases)):
        ax.text(i - width/2, l + 1, str(l), ha="center", fontsize=9)
        ax.text(i + width/2, b + 1, str(b), ha="center", fontsize=9)
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels, rotation=20, ha="right", fontsize=9)
    ax.set_ylabel("count", fontsize=11)
    ax.set_title("AFK17-T3: ssDNA-loop annotation across 8 WC-sequenced chimeras\n"
                 "R12+R12 sphere = 0 loops (pure dnaxis); all others 12-90 (pyDAEDALUS edge loops)",
                 fontsize=11)
    # Custom legend
    for cname, color in colors.items():
        ax.bar([], [], color=color, edgecolor="black", label=cname)
    ax.legend(fontsize=9, loc="upper left")
    ax.grid(alpha=0.3, axis="y")
    plt.tight_layout()
    out = Path(__file__).parent.parent.parent / "figures" / "ssdna_annotation_2026-05-20.png"
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
