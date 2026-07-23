#!/usr/bin/env python3
"""AFK62-T8: one-figure summary of the hemisphere+dome+equator-splice campaign.

Composites the 6 step figures (matrix -> as-built -> cross-polyhedron variants ->
MD verdict -> seam -> leaderboard) into a single 2x3 montage with a verdict header.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.image as mpimg

REPO = Path(__file__).resolve().parent.parent.parent
FIG = REPO / "figures"

PANELS = [
    ("hemi_dome_compat_matrix_2026-05-27.png", "1. Compatibility: R13+dome match (dR 0.00 nm)"),
    ("hemi_dome_splice_asbuilt_2026-05-27.png", "2. As-built: hemi_R13 + cube_dome (5705 nt, closed M13)"),
    ("hemi_dome_variant2_2026-05-27.png", "3. Cross-polyhedron: cube vs dodeca dome"),
    ("hemi_dome_splice_md_2026-05-27_initial_vs_final.png", "4. Full 1e7 MD: 67% staples shed -> UNSTABLE"),
    ("hemi_dome_seam_2026-05-27.png", "5. Seam: 5/6 seam staples shed (hotspot, but widespread)"),
    ("md_ranked_leaderboard_2026-05-27.png", "6. MD leaderboard: equator splices are seam-fragile"),
]


def main():
    fig, axes = plt.subplots(2, 3, figsize=(20, 10))
    fig.suptitle(
        "Hemisphere + DOME equator splice campaign (AFK62, 2026-05-27)  —  "
        "first genuine DNAxiS-hemisphere + wireframe-dome chimera, MD-validated\n"
        "VERDICT: builds cleanly (single closed M13 scaffold, STABLE energy-min) but is "
        "MD-UNSTABLE (67% staples shed @1e7) — the equator seam is the weak point",
        fontsize=14, fontweight="bold")
    for ax, (fname, title) in zip(axes.flat, PANELS):
        p = FIG / fname
        if p.exists():
            ax.imshow(mpimg.imread(p))
            ax.set_title(title, fontsize=10)
        else:
            ax.text(0.5, 0.5, f"missing:\n{fname}", ha="center", va="center")
        ax.axis("off")
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    out = FIG / "hemi_dome_campaign_summary_2026-05-27.png"
    fig.savefig(out, dpi=130)
    print(f"figure -> {out}")


if __name__ == "__main__":
    main()
