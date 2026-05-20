#!/usr/bin/env python3
"""oxDNA stability validation across 9 chimera variants.

CRITICAL FINDING: pure-dnaxis homo (R+R sphere) variants CRASH or diverge
under MD even after V16+V17 preconditioning. TRUE chimeras (hemi+poly)
and pure-poly all converge to physical -1/nt energy.

This is the GEOMETRIC validation of lesson #130 (TRUE-CHIMERA constraint).
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


# Validation results 2026-05-20 — 9 variants
RESULTS = [
    # (label, final_energy_per_nt, class, status)
    ("R12_cube_v12",        -1.02, "hemi+poly TRUE", "STABLE"),
    ("R9_tetra_v12",        -1.02, "hemi+poly TRUE", "STABLE"),
    ("R10_cube_v12",        -1.08, "hemi+poly TRUE", "STABLE"),
    ("R9_cube_v12b",        -1.09, "hemi+poly TRUE", "STABLE"),
    ("R10_J34_v12b",        -1.16, "hemi+poly TRUE", "STABLE"),
    ("dodeca_dodeca",       -0.90, "poly+poly homo", "STABLE"),
    ("R9_R9 sphere",        None, "hemi+hemi homo", "SEGFAULT"),
    ("R10_R10 sphere",      None, "hemi+hemi homo", "DIVERGED (inf)"),
    ("R12_R12 sphere",      None, "hemi+hemi homo", "DIVERGED (inf)"),
]


def main():
    _, ax = plt.subplots(figsize=(13, 7))

    class_colors = {
        "hemi+poly TRUE": "tab:green",
        "poly+poly homo": "tab:orange",
        "hemi+hemi homo": "tab:red",
    }
    y = list(range(len(RESULTS)))
    for i, (lbl, e, cls, status) in enumerate(RESULTS):
        color = class_colors[cls]
        if e is not None:
            ax.barh(i, e, color=color, edgecolor="black", height=0.6)
            ax.text(e - 0.05, i, f"{e:.2f}", va="center", ha="right",
                    fontsize=9, color="white", fontweight="bold")
        else:
            # Failed — show as red mark
            ax.barh(i, -2.5, color="darkred", edgecolor="black", height=0.6,
                    alpha=0.4, hatch="//")
            ax.text(-2.4, i, status, va="center", fontsize=9,
                    color="white", fontweight="bold")
        # Label
        ax.text(0.05, i, f"{lbl} [{cls}]", va="center", ha="left",
                fontsize=10)

    ax.axvline(-1.0, ls="--", c="darkgreen", alpha=0.6,
               label="canonical relaxed dsDNA = -1/nt")
    ax.axvline(0, ls="-", c="black", alpha=0.4)
    ax.set_yticks([])
    ax.set_xlabel("oxDNA final energy per nucleotide", fontsize=11)
    ax.set_title("oxDNA stability validation across 9 chimeras (V16+V17 preconditioning)\n"
                 "TRUE chimeras (hemi+poly) STABLE | hemi+hemi homo FAILS — geometric validation of lesson #130",
                 fontsize=11, fontweight="bold")
    ax.invert_yaxis()
    ax.set_xlim(-2.6, 0.5)
    ax.grid(alpha=0.3, axis="x")

    for cls, color in class_colors.items():
        ax.barh([], [], color=color, edgecolor="black", label=cls)
    ax.legend(fontsize=10, loc="lower right")

    plt.tight_layout()
    out = Path("figures/oxdna_validation_matrix_2026-05-20.png")
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
