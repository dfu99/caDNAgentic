#!/usr/bin/env python3
"""Full oxDNA stability validation — 14 chimeras.

Refines lesson #141: only MATCHED hemi+hemi spheres fail. Asymmetric
hemi+hemi (R9+R12 ovoid) PASSES. Saucers (poly+hemi) PASS.
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


# (label, final_energy_per_nt, class, status)
RESULTS = [
    # TRUE chimeras hemi+poly canonical
    ("R10_J34_v12b",        -1.16, "hemi+poly TRUE", "STABLE"),
    ("tetra_J34_v12b",      -1.14, "poly+poly",      "STABLE"),
    ("R9_cube_v12b",        -1.09, "hemi+poly TRUE", "STABLE"),
    ("R10_cube_v12",        -1.08, "hemi+poly TRUE", "STABLE"),
    ("R9_R12_ovoid_v12b",   -1.06, "hemi+hemi asym", "STABLE (NEW)"),
    ("R9_tetra_v12",        -1.02, "hemi+poly TRUE", "STABLE"),
    ("R12_cube_v12",        -1.02, "hemi+poly TRUE", "STABLE"),
    ("R12_R9_domecap_v12b", -0.96, "hemi+hemi inv",  "STABLE (NEW)"),
    ("dodeca_dodeca_v12b",  -0.90, "poly+poly",      "STABLE"),
    ("tetra_R9_saucer",     -0.89, "poly+hemi sauc", "STABLE (NEW)"),
    ("cube_R9_saucer",      -0.84, "poly+hemi sauc", "STABLE (NEW)"),
    ("dodeca_R12_saucer",   -0.74, "poly+hemi sauc", "STABLE (NEW)"),
    ("dodeca_R9_saucer",    -0.69, "poly+hemi sauc", "STABLE (NEW)"),
    ("icosa_R9_saucer",     -0.69, "poly+hemi sauc", "STABLE (NEW)"),
    ("icosa_tetra_v12b",    -0.67, "poly+poly",      "STABLE"),
    # Failures
    ("R9_R9 sphere",         None, "hemi+hemi homo", "SEGFAULT"),
    ("R10_R10 sphere",       None, "hemi+hemi homo", "DIVERGED"),
    ("R12_R12 sphere",       None, "hemi+hemi homo", "DIVERGED"),
]


def main():
    _, ax = plt.subplots(figsize=(14, 9))
    class_colors = {
        "hemi+poly TRUE":  "tab:green",
        "poly+poly":       "tab:orange",
        "hemi+hemi asym":  "tab:cyan",
        "hemi+hemi inv":   "tab:cyan",
        "poly+hemi sauc":  "tab:purple",
        "hemi+hemi homo":  "tab:red",
    }
    y = list(range(len(RESULTS)))
    for i, (lbl, e, cls, status) in enumerate(RESULTS):
        color = class_colors[cls]
        if e is not None:
            ax.barh(i, e, color=color, edgecolor="black", height=0.6)
            ax.text(e - 0.04, i, f"{e:.2f}", va="center", ha="right",
                    fontsize=9, color="white", fontweight="bold")
        else:
            ax.barh(i, -2.0, color="darkred", edgecolor="black", height=0.6,
                    alpha=0.4, hatch="//")
            ax.text(-1.9, i, status, va="center", fontsize=9,
                    color="white", fontweight="bold")
        ax.text(0.05, i, f"{lbl} [{cls}]", va="center", ha="left", fontsize=10)
    ax.axvline(-1.0, ls="--", c="darkgreen", alpha=0.6,
               label="canonical relaxed dsDNA = -1/nt")
    ax.axvline(0, ls="-", c="black", alpha=0.4)
    ax.set_yticks([])
    ax.set_xlabel("oxDNA final energy per nucleotide", fontsize=11)
    ax.set_title("oxDNA stability validation — 14 stable, 3 failed (lesson #141 refined)\n"
                 "ONLY matched-R hemi+hemi spheres fail. Asymmetric hemi+hemi (R9+R12) + saucers PASS.",
                 fontsize=11, fontweight="bold")
    ax.invert_yaxis()
    ax.set_xlim(-2.1, 0.4)
    ax.grid(alpha=0.3, axis="x")
    for cls, color in class_colors.items():
        ax.barh([], [], color=color, edgecolor="black", label=cls)
    ax.legend(fontsize=9, loc="lower right")
    plt.tight_layout()
    out = Path("figures/oxdna_validation_full_2026-05-20.png")
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
