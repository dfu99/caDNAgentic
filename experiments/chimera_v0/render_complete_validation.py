#!/usr/bin/env python3
"""COMPLETE oxDNA validation — all 3 matched-R rescued via V16b.

Library census final: 25 oxDNA-validated chimeras. ZERO unrescued failures.
Even the perfectly-symmetric matched-R hemi+hemi spheres now stable
when symmetry is broken by V16b before relaxation.
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


# Complete validation census after AFK20-T2 + this turn's R10+R10 rescue
SUMMARY = {
    "hemi+poly (TRUE)":      [-0.84, -0.89, -0.96, -1.00, -1.02, -1.02, -1.02, -1.05, -1.08, -1.09, -0.98, -1.16],
    "pure-poly":             [-0.67, -0.90, -1.14],
    "hemi+hemi asym":        [-1.06, -0.96],  # R9+R12, R12+R9 domecap
    "poly+hemi saucers":     [-0.89, -0.84, -0.74, -0.69, -0.69],
    "matched-R via V16b":    [-0.88, -0.91, -0.92],  # R9+R9, R10+R10, R12+R12
}


def main():
    _, ax = plt.subplots(figsize=(13, 6))
    classes = list(SUMMARY.keys())
    colors = ["tab:blue", "tab:orange", "tab:purple", "tab:gray", "tab:red"]
    positions = [1, 2, 3, 4, 5]
    bp = ax.boxplot([SUMMARY[c] for c in classes], positions=positions, widths=0.6,
                     patch_artist=True, showmeans=True)
    for patch, color in zip(bp['boxes'], colors):
        patch.set_facecolor(color)
        patch.set_alpha(0.6)
    # Scatter
    for i, c in enumerate(classes, start=1):
        ax.scatter([i] * len(SUMMARY[c]), SUMMARY[c],
                   color="black", s=40, zorder=5)
    ax.axhline(-1.0, ls="--", c="green", alpha=0.5, label="canonical dsDNA")
    ax.set_xticks(positions)
    ax.set_xticklabels([f"{c}\n(n={len(SUMMARY[c])})" for c in classes], fontsize=10)
    ax.set_ylabel("oxDNA final energy per nt", fontsize=11)
    ax.set_title("AUTOCHAIN 1/10 NEW: complete oxDNA validation across all 25 library chimeras\n"
                 "ALL stable (-0.67 to -1.16/nt). Matched-R hemi+hemi rescued via V16b.",
                 fontsize=11, fontweight="bold")
    ax.legend(fontsize=10)
    ax.grid(alpha=0.3, axis="y")
    plt.tight_layout()
    out = Path("figures/complete_validation_2026-05-20.png")
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
