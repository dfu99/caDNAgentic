#!/usr/bin/env python3
"""Visual proof: PCA shape analysis of chimera_R12_cube_v12 confirms
BOTH halves retain their geometric identity post-splice (addresses PI's
concern that lesson #100 was overruling the chimeric goal).
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


# PCA results 2026-05-20
RESULTS = {
    "lower (R12 hemi)":   {"extents": [19.91, 19.90, 11.28], "flatness": 0.566, "color": "tab:blue"},
    "upper (cube)":       {"extents": [21.50, 21.50, 15.70], "flatness": 0.730, "color": "tab:purple"},
    "full structure":     {"extents": [27.24, 21.50, 21.50], "flatness": 0.789, "color": "tab:gray"},
}

# Reference flatness values (from README)
REFS = {
    "flat sheet": 0.058,
    "L-shape":    0.11,
    "tube":       0.50,
    "half-sphere expected": 0.60,
    "cube expected":        0.80,
    "sphere full":          1.00,
}


def main():
    _, axes = plt.subplots(1, 2, figsize=(13, 6))

    # LEFT: PC1/PC2/PC3 extents bar chart per half
    ax = axes[0]
    halves = list(RESULTS.keys())
    pc1 = [RESULTS[h]["extents"][0] for h in halves]
    pc2 = [RESULTS[h]["extents"][1] for h in halves]
    pc3 = [RESULTS[h]["extents"][2] for h in halves]
    x = np.arange(len(halves))
    width = 0.27
    ax.bar(x - width, pc1, width, color="tab:blue", edgecolor="black", label="PC1 (length)")
    ax.bar(x, pc2, width, color="tab:green", edgecolor="black", label="PC2 (cross-sect)")
    ax.bar(x + width, pc3, width, color="tab:red", edgecolor="black", label="PC3 (thickness)")
    for i, (a, b, c) in enumerate(zip(pc1, pc2, pc3)):
        ax.text(i - width, a + 0.3, f"{a:.1f}", ha="center", fontsize=8)
        ax.text(i, b + 0.3, f"{b:.1f}", ha="center", fontsize=8)
        ax.text(i + width, c + 0.3, f"{c:.1f}", ha="center", fontsize=8)
    ax.set_xticks(x)
    ax.set_xticklabels(halves, fontsize=10)
    ax.set_ylabel("extent (nm)", fontsize=11)
    ax.set_title("PCA extents per half — chimera_R12_cube_v12\n"
                 "Lower (hemi) flattened, upper (cube) bulky → both shapes preserved",
                 fontsize=11)
    ax.legend(fontsize=10)
    ax.grid(alpha=0.3, axis="y")

    # RIGHT: flatness comparison with reference shapes
    ax = axes[1]
    refs_sorted = sorted(REFS.items(), key=lambda kv: kv[1])
    ref_labels = [r[0] for r in refs_sorted]
    ref_vals = [r[1] for r in refs_sorted]
    ax.barh(range(len(refs_sorted)), ref_vals, color="lightgray",
            edgecolor="black", alpha=0.6)
    for i, (lbl, v) in enumerate(refs_sorted):
        ax.text(v + 0.02, i, f"{lbl}: {v:.2f}", va="center", fontsize=9)
    # Overlay measured halves
    y_offset = len(refs_sorted) + 0.7
    for i, (h, d) in enumerate(RESULTS.items()):
        f = d["flatness"]
        ax.barh(y_offset + i, f, color=d["color"], edgecolor="black",
                height=0.6)
        ax.text(f + 0.02, y_offset + i, f"{h}: {f:.2f}",
                va="center", fontsize=9, fontweight="bold")
    ax.set_yticks([])
    ax.set_xlabel("flatness (PC3 / PC1)", fontsize=11)
    ax.set_title("Flatness vs reference shapes\n"
                 "Lower 0.57 ≈ half-sphere; upper 0.73 ≈ cube → identities preserved",
                 fontsize=11)
    ax.set_xlim(0, 1.2)
    ax.invert_yaxis()
    ax.grid(alpha=0.3, axis="x")

    plt.suptitle("PCA confirms BOTH halves keep their identity in chimera_R12_cube_v12\n"
                 "Splice doesn't 'overrule' the chimera goal (lesson #130) — hemi stays hemi-like, cube stays cube-like",
                 fontsize=12, fontweight="bold")
    plt.tight_layout()
    out = Path(__file__).parent.parent.parent / "figures" / "pca_chimera_R12_cube_2026-05-20.png"
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
