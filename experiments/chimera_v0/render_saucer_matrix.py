#!/usr/bin/env python3
"""AFK16-T2: complete saucer matrix — 10 TRUE-chimera saucer variants.

All poly bases + R{9,10,12} hemi caps. Saucer = pyDAEDALUS poly below +
DNAxiS hemi cap above (inverted from canonical hemi+poly).
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


# (poly_base, hemi_cap, scaffold_max_nm, predicted_pair_nm, actual_pair_nm)
SAUCERS = [
    # cube base (cube R_eff=7.14)
    ("cube",   "R9",  2.19, 0.46, 2.05),
    ("cube",   "R10", 2.50, 0.83, 2.21),
    ("cube",   "R12", 2.20, 1.22, 2.03),
    # dodeca base (R_eff=2.75)
    ("dodeca", "R9",  2.60, None, 2.53),
    ("dodeca", "R10", 3.05, None, 2.89),
    ("dodeca", "R12", 3.31, None, 3.23),
    # icosa base (R_eff=4.19)
    ("icosa",  "R9",  3.04, None, 2.99),
    # tetra base (R_eff=4.76)
    ("tetra",  "R9",  2.01, 1.41, 1.82),
    # octa base (R_eff=3.22)
    ("octa",   "R9",  4.40, 2.03, 4.26),
    # J34 base (R_eff=4.76)
    ("J34",    "R9",  2.35, 1.41, 2.24),
]


def main():
    _, axes = plt.subplots(1, 2, figsize=(15, 6))

    # LEFT: scaffold max grouped by base
    ax = axes[0]
    bases = list(dict.fromkeys(s[0] for s in SAUCERS))
    base_colors = {"cube":"tab:purple", "dodeca":"tab:orange", "icosa":"tab:green",
                    "tetra":"tab:red", "octa":"tab:blue", "J34":"tab:brown"}
    x = np.arange(len(SAUCERS))
    labels = [f"{s[0]}+{s[1]}" for s in SAUCERS]
    scafs = [s[2] for s in SAUCERS]
    colors = [base_colors[s[0]] for s in SAUCERS]
    ax.bar(x, scafs, color=colors, edgecolor="black")
    for i, (s, lbl) in enumerate(zip(scafs, labels)):
        ax.text(i, s + 0.08, f"{s:.2f}", ha="center", fontsize=8,
                fontweight="bold")
    ax.axhline(2.0, ls="--", c="red", alpha=0.5, label="splicer-clean")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=35, ha="right", fontsize=9)
    ax.set_ylabel("scaffold max bond (nm)", fontsize=11)
    ax.set_title("Saucer family — 10 TRUE chimeras (poly base + R hemi cap)\n"
                 "tetra+R9 at threshold; cube+R12 cleanest at 2.20",
                 fontsize=11)
    ax.legend(fontsize=9)
    ax.grid(alpha=0.3, axis="y")

    # RIGHT: predicted vs actual (where predictor was used)
    ax = axes[1]
    pred_actual = [(s[3], s[4]) for s in SAUCERS if s[3] is not None]
    pred = [p[0] for p in pred_actual]
    actual = [p[1] for p in pred_actual]
    ax.scatter(pred, actual, s=200, c="tab:blue", edgecolor="black", zorder=5)
    for s in SAUCERS:
        if s[3] is not None:
            ax.annotate(f"{s[0]}+{s[1]}", (s[3], s[4]), xytext=(5, 5),
                        textcoords="offset points", fontsize=9)
    M = max(max(pred), max(actual)) + 0.5
    ax.plot([0, M], [0, M], "--", color="gray", alpha=0.5, label="actual = predicted")
    # Fit line
    m, b = np.polyfit(pred, actual, 1)
    xs = np.linspace(0, M, 50)
    ax.plot(xs, m * xs + b, "-", color="red", lw=2,
            label=f"saucer fit: actual ≈ {m:.2f}·pred + {b:.2f}")
    ax.set_xlabel("V14 predicted pair (nm)", fontsize=11)
    ax.set_ylabel("actual V12b pair (nm)", fontsize=11)
    ax.set_title("V14 predictor UNDER-predicts for mixed-class saucers\n"
                 "Mixed-class needs separate slope+intercept (lesson #131)",
                 fontsize=11)
    ax.legend(fontsize=9)
    ax.grid(alpha=0.3)

    plt.suptitle("AFK16-T2: saucer matrix complete — 10 TRUE-chimera saucer variants\n"
                 "Cube base shines (compatible 7.14 nm inner ring matches R9-R12 hemis)",
                 fontsize=12, fontweight="bold")
    plt.tight_layout()
    out = Path(__file__).parent.parent.parent / "figures" / "saucer_matrix_2026-05-20.png"
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
