#!/usr/bin/env python3
"""AFK17-T2: PCA shape analysis across top 10 TRUE chimeras.

Extends lesson #132 (PCA preserves shape identity) across the leaderboard.
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


# PCA results 2026-05-20 (lower flatness, upper flatness, full flatness, lower planRMS, upper planRMS)
DATA = [
    ("R12_cube_v12",         0.566, 0.730, 0.789, 3.00, 3.69, "cube"),
    ("R10_cube_v12",         0.619, 0.633, 0.859, 2.68, 3.03, "cube"),
    ("R10_J34_v12b",         0.723, 0.515, 0.872, 7.36, 5.31, "J34"),
    ("R9_cube_v12b",         0.646, 0.621, 0.859, 2.75, 2.95, "cube"),
    ("R9_tetra_v12",         0.395, 0.789, 0.822, 1.98, 3.62, "tetra"),
    ("R9_J34_v12b",          0.716, 0.500, 0.872, 7.43, 5.23, "J34"),
    ("R9_icosa_v12b",        0.716, 0.571, 0.865, 6.34, 4.68, "icosa"),
    ("R10_tetra",            0.354, 0.789, 0.899, 1.98, 3.62, "tetra"),
    ("tetra_R9_saucer_v12b", 0.636, 0.519, 0.882, 3.72, 2.69, "saucer"),
    ("R9_dodeca_v13",        0.638, 0.543, 0.879, 7.48, 5.41, "dodeca"),
]

POLY_COLORS = {"tetra":"tab:red", "cube":"tab:purple", "octa":"tab:blue",
               "dodeca":"tab:orange", "icosa":"tab:green", "J34":"tab:brown",
               "saucer":"tab:cyan"}


def main():
    _, axes = plt.subplots(1, 2, figsize=(15, 6))

    # LEFT: lower vs upper flatness
    ax = axes[0]
    for name, lf, uf, ff, lp, up, cls in DATA:
        ax.scatter(lf, uf, s=180, c=POLY_COLORS[cls],
                   edgecolor="black", zorder=5)
        ax.annotate(name.replace("chimera_", ""), (lf, uf),
                    xytext=(5, 5), textcoords="offset points", fontsize=8)
    ax.axhline(0.60, ls=":", c="gray", alpha=0.4, label="half-sphere ref (0.60)")
    ax.axvline(0.60, ls=":", c="gray", alpha=0.4)
    ax.axhline(0.80, ls=":", c="darkblue", alpha=0.4, label="cube ref (0.80)")
    ax.set_xlabel("LOWER half flatness", fontsize=11)
    ax.set_ylabel("UPPER half flatness", fontsize=11)
    ax.set_title("Per-half flatness across top 10 TRUE chimeras\n"
                 "Lower stays hemi-like (~0.4-0.7); upper stays poly-like (~0.5-0.8)",
                 fontsize=11)
    ax.legend(fontsize=9)
    ax.grid(alpha=0.3)
    ax.set_xlim(0.2, 1.0)
    ax.set_ylim(0.4, 1.0)

    # RIGHT: planarity RMS per half
    ax = axes[1]
    labels = [d[0].replace("chimera_", "")[:22] for d in DATA]
    lp = [d[4] for d in DATA]
    up = [d[5] for d in DATA]
    y = list(range(len(DATA)))
    width = 0.35
    ax.barh([i - width/2 for i in y], lp, width, color="tab:blue",
            edgecolor="black", label="lower (hemi)")
    ax.barh([i + width/2 for i in y], up, width, color="tab:purple",
            edgecolor="black", label="upper (poly)")
    for i, (a, b) in enumerate(zip(lp, up)):
        ax.text(a + 0.1, i - width/2, f"{a:.2f}", va="center", fontsize=8)
        ax.text(b + 0.1, i + width/2, f"{b:.2f}", va="center", fontsize=8)
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=8)
    ax.set_xlabel("planarity RMS (nm)", fontsize=11)
    ax.set_title("Per-half planarity RMS\n"
                 "Larger polys (J34/icosa/dodeca) = thicker upper RMS",
                 fontsize=11)
    ax.legend(fontsize=9)
    ax.grid(alpha=0.3, axis="x")
    ax.invert_yaxis()

    plt.suptitle("AFK17-T2: PCA shape preservation across top 10 TRUE chimeras (lesson #132 extended)\n"
                 "Both halves retain identity in every leaderboard variant",
                 fontsize=12, fontweight="bold")
    plt.tight_layout()
    out = Path(__file__).parent.parent.parent / "figures" / "pca_top10_true_chimera_2026-05-20.png"
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
