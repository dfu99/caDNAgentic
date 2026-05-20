#!/usr/bin/env python3
"""AFK16-T3: refreshed TRUE-chimera leaderboard (top 15).

Includes all saucer-family variants added this autochain. Library has
74 TRUE chimeras (up from 68 at the prior leaderboard).
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


# Top 15 TRUE chimeras 2026-05-20 (from validate_by_strand --threshold 2.0)
# (variant, scaffold_max, staple_max, nt, topology)
TOP15 = [
    ("R12_cube_v12",          1.69, 2.89, 3110, "hemi+poly"),
    ("R10_cube_v12",          1.72, 2.89, 2564, "hemi+poly"),
    ("R10_J34_v12b",          1.72, 4.77, 7248, "hemi+J34"),
    ("R9_cube_v12b",          1.75, 2.89, 2438, "hemi+poly"),
    ("R9_tetra_v12",          1.75, 2.92, 1623, "hemi+poly"),
    ("R9_J34_v12b",           1.75, 4.77, 7122, "hemi+J34"),
    ("R9_icosa_v12b",         1.92, 5.45, 4904, "hemi+poly"),
    ("R10_tetra",             2.00, 2.92, 1749, "hemi+poly"),
    ("tetra_R9_saucer_v12b",  2.02, 2.92, 1866, "saucer (NEW)"),
    ("R9_dodeca_v13",         2.04, 2.79, 4992, "hemi+poly"),
    ("R12_J34_v12b",          2.04, 4.77, 7794, "hemi+J34"),
    ("R9_dodeca_v12b",        2.07, 2.79, 4992, "hemi+poly"),
    ("cube_R9_saucer_v12b",   2.19, 2.89, 2982, "saucer (NEW)"),
    ("cube_R12_saucer_v12b",  2.20, 2.89, 3684, "saucer (NEW)"),
    ("R10_tetra_v12",         2.24, 2.92, 1749, "hemi+poly"),
]


def main():
    _, ax = plt.subplots(figsize=(13, 9))

    y = list(range(len(TOP15)))
    scafs = [t[1] for t in TOP15]
    staps = [t[2] for t in TOP15]
    topos = [t[4] for t in TOP15]
    colors = ["red" if "NEW" in t else "tab:blue" if "J34" not in t else "tab:brown"
              for t in topos]
    width = 0.35
    ax.barh([i - width/2 for i in y], scafs, width, color=colors,
            edgecolor="black", label="scaffold max")
    ax.barh([i + width/2 for i in y], staps, width, color="lightgray",
            edgecolor="black", label="staple max")
    for i, t in enumerate(TOP15):
        nt = t[3]
        new_tag = "  NEW" if "NEW" in t[4] else ""
        ax.text(max(t[1], t[2]) + 0.1, i, f"{t[0]} ({nt} nt){new_tag}",
                va="center", fontsize=9,
                fontweight="bold" if "NEW" in t[4] else "normal",
                color="red" if "NEW" in t[4] else "black")
    ax.axvline(2.0, ls="--", c="red", alpha=0.4, label="splicer-clean")
    ax.set_yticks(y)
    ax.set_yticklabels([])
    ax.set_xlabel("nm", fontsize=11)
    ax.set_title("TRUE-CHIMERA top 15 — refreshed 2026-05-20 (lesson #130, n=74 total)\n"
                 "R12_cube_v12 unchanged at 1.69 nm; 3 NEW saucers in top 15",
                 fontsize=12, fontweight="bold")
    ax.legend(fontsize=9, loc="lower right")
    ax.grid(alpha=0.3, axis="x")
    ax.invert_yaxis()
    ax.set_xlim(0, 8.5)
    plt.tight_layout()
    out = Path(__file__).parent.parent.parent / "figures" / "true_chimera_top15_2026-05-20.png"
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
