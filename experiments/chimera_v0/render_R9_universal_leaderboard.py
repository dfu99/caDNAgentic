#!/usr/bin/env python3
"""Render: R9 hemi works for EVERY upper-cap. Universal leaderboard.

Lesson #105 ("smaller hemi is better") extended to all 5 upper-cap classes.
All R9 variants under or at their respective pyDAEDALUS bond floors.
"""

from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# All R9 results 2026-05-13 via V12b
R9_RESULTS = [
    # (upper, pair_dist, max_bond, total_nt, color, note)
    ("tetra",  0.24, 2.92, 1623, "red",       "R9+tetra V12b = SMALLEST chimera"),
    ("cube",   0.49, 2.89, 2438, "purple",    "ties cube floor"),
    ("dodeca", 1.90, 2.79, 4992, "tab:orange", "DODECA LEADER (lesson #105 win)"),
    ("octa",   2.95, 4.94, 2526, "tab:blue",   "ties octa floor"),
    ("J34",    0.88, 4.77, 7122, "tab:brown",  "FIRST J34 < 5 nm v1 floor"),
    ("icosa",  1.81, 5.45, 4904, "tab:green",  "icosa staple floor 5.45"),
]

# pyDAEDALUS bond floors per upper (from data)
FLOORS = {"tetra": 2.92, "cube": 2.89, "octa": 4.94,
          "icosa": 5.45, "dodeca": 2.79, "J34": 4.77}

# Library milestones
PRIOR_BEST = {  # (variant, max_bond)
    "tetra":  ("chimera_R15_tetra (v1)", 7.70),
    "cube":   ("chimera_R15_cube_v4",   14.17),
    "dodeca": ("chimera_R20_dodeca_v4", 16.79),  # was very bad
    "octa":   ("chimera_R15_octa_v4",    4.94),
    "icosa":  ("chimera_R20_icosa_v4",  24.11),
    "J34":    ("chimera_spliced (R20)",  7.67),
}


def main():
    _, axes = plt.subplots(1, 2, figsize=(14, 6))

    ax = axes[0]
    uppers = [r[0] for r in R9_RESULTS]
    bonds = [r[2] for r in R9_RESULTS]
    pairs = [r[1] for r in R9_RESULTS]
    colors = [r[4] for r in R9_RESULTS]
    nts = [r[3] for r in R9_RESULTS]
    x = range(len(uppers))
    ax.bar([i - 0.2 for i in x], bonds, 0.4, color=colors, edgecolor="black",
           label="R9 V12b max bond")
    ax.bar([i + 0.2 for i in x], pairs, 0.4, color="lightgray", edgecolor="black",
           label="R9 V12b pair distance")
    ax.axhline(5.0, ls="--", c="gray", alpha=0.5, label="5 nm v1-splicer floor")
    for i, (b, p) in enumerate(zip(bonds, pairs)):
        ax.text(i - 0.2, b + 0.15, f"{b:.2f}", ha="center", fontsize=9, fontweight="bold")
        ax.text(i + 0.2, p + 0.15, f"{p:.2f}", ha="center", fontsize=8, color="gray")
    ax.set_xticks(list(x))
    ax.set_xticklabels(uppers, fontsize=11)
    ax.set_ylabel("nm", fontsize=11)
    ax.set_title("R9 hemi + each upper-cap (V12b)\nAll variants at or below their pre-existing bond floor",
                 fontsize=11)
    ax.legend(fontsize=9, loc="upper left")
    ax.grid(alpha=0.3, axis="y")
    ax.set_ylim(0, 6.5)

    # Right: improvement from prior best
    ax = axes[1]
    improvements = []
    prior_bonds = []
    for r in R9_RESULTS:
        prior = PRIOR_BEST[r[0]][1]
        prior_bonds.append(prior)
        improvements.append(prior / r[2])
    ax.barh(uppers, improvements, color=colors, edgecolor="black")
    for i, (imp, prior, r) in enumerate(zip(improvements, prior_bonds, R9_RESULTS)):
        ax.text(imp + 0.1, i, f"{imp:.2f}x  ({prior:.2f} → {r[2]:.2f} nm)",
                va="center", fontsize=9)
    ax.set_xlabel("speedup (prior max bond / R9 max bond)", fontsize=11)
    ax.set_title("R9 V12b vs prior best for each upper-cap\nLesson #105 + #104 cumulative impact",
                 fontsize=11)
    ax.grid(alpha=0.3, axis="x")
    ax.set_xlim(0, max(improvements) * 1.4)

    plt.suptitle("Universal R9 leaderboard — ALL 6 upper-caps + small hemi = clean splices\n"
                 "Lesson #105 holds across 3/4/5-fold polyhedra AND Johnson rotunda (J34)",
                 fontsize=12, fontweight="bold")
    plt.tight_layout()
    out = Path(__file__).parent.parent.parent / "figures" / "R9_universal_leaderboard_2026-05-13.png"
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
