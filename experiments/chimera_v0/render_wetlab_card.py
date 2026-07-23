#!/usr/bin/env python3
"""1-page wet-lab handoff card for chimera_R12_cube_v12."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.image as mpimg
import matplotlib.pyplot as plt


def main():
    fig = plt.figure(figsize=(11, 14))
    gs = fig.add_gridspec(3, 2, height_ratios=[1.2, 1, 1])

    # Title
    ax = fig.add_subplot(gs[0, :])
    ax.axis("off")
    ax.text(0.5, 0.85, "chimera_R12_cube_v12",
            ha="center", fontsize=24, fontweight="bold", transform=ax.transAxes)
    ax.text(0.5, 0.65, "TRUE-CHIMERA library leader  |  oxDNA-validated wet-lab candidate",
            ha="center", fontsize=12, transform=ax.transAxes, style="italic")
    summary = ("3110 nt (sub-M13)  |  29 strands  |  scaffold 1833 nt + 28 staples\n"
                "scaffold-clean splice (1.69 nm)  |  oxDNA min -1.02/nt  |  NVT MD @ 300K mean -0.99/nt\n"
                "12 ssDNA loops with poly-T spacers (24 T bases)  |  IDT-ready CSV emitted")
    ax.text(0.5, 0.30, summary, ha="center", fontsize=11, transform=ax.transAxes,
            family="monospace",
            bbox=dict(boxstyle="round,pad=0.6", facecolor="lightyellow",
                      edgecolor="purple"))

    # 3D figure
    fig_path = Path("figures/R12_cube_3d_2026-05-20.png")
    if fig_path.exists():
        ax = fig.add_subplot(gs[1, 0])
        ax.imshow(mpimg.imread(fig_path))
        ax.axis("off")
        ax.set_title("3D structure (V12b initial)", fontsize=12, fontweight="bold")

    # oxDNA validation
    fig_path = Path("figures/oxdna_R12_cube_relaxation_2026-05-20.png")
    if fig_path.exists():
        ax = fig.add_subplot(gs[1, 1])
        ax.imshow(mpimg.imread(fig_path))
        ax.axis("off")
        ax.set_title("oxDNA energy convergence", fontsize=12, fontweight="bold")

    # PCA + lineage
    ax = fig.add_subplot(gs[2, :])
    ax.axis("off")
    ax.text(0.05, 0.95, "PCA validation (shape identity preserved):", transform=ax.transAxes,
            fontsize=11, fontweight="bold")
    pca_text = (
        "  Lower half (R12 hemi):  19.9 × 19.9 × 11.3 nm,  flatness 0.57 ≈ half-sphere\n"
        "  Upper half (cube):       21.5 × 21.5 × 15.7 nm,  flatness 0.73 ≈ cube\n"
        "  Full structure:           27.2 × 21.5 × 21.5 nm,  flatness 0.79\n"
    )
    ax.text(0.05, 0.78, pca_text, transform=ax.transAxes, fontsize=10,
            family="monospace")
    ax.text(0.05, 0.55, "Project lineage:", transform=ax.transAxes,
            fontsize=11, fontweight="bold")
    lineage = (
        "  May 5  v1 baseline: chimera_spliced R20+J34   7.67 nm catastrophe (drove all 19 splicer-iter AFK chains)\n"
        "  May 13 V12b auto-NN splicer (lesson #102):    R12_cube at 1.69 nm scaffold-clean\n"
        "  May 15 PI TRUE-CHIMERA constraint (#130):     R12_cube is the TRUE-chimera leader\n"
        "  May 20 V18/V19 pipeline + oxDNA validation:   thermodynamically stable at 300K\n"
        "  May 20 (this card): wet-lab handoff package — IDT order CSV, FASTA, oxDNA-relaxed conf\n"
    )
    ax.text(0.05, 0.38, lineage, transform=ax.transAxes, fontsize=9,
            family="monospace")

    ax.text(0.05, 0.08,
            "Before ordering: replace pseudo-M13 scaffold in seq.fasta with real M13mp18 (first 1833 nt)",
            transform=ax.transAxes, fontsize=10, color="red", fontweight="bold")

    plt.tight_layout()
    out = Path("wetlab_handoff/R12_cube_v12/handoff_card.png")
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
