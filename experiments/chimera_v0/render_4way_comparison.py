#!/usr/bin/env python3
"""AFK63-T5/T8: 4-way MD-verdict comparison.

Composites the initial-vs-final snapshots of the 4 chimera classes tested at
full 1e7 CUDA DNA2:
  (a) hemi_R13 + cube_dome ........... 67% UNSTABLE  (curved↔faceted)
  (b) hemi_R13 + dodeca_dome .......... 47% UNSTABLE  (curved↔faceted, smoother)
  (c) hemi_R13 + cube_dome STRIPPED ... 68% UNSTABLE  (5 seam staples removed)
  (d) cube_dome + octa_dome ........... 12% MARGINAL (faceted↔faceted)

The class signature is unmistakable: the same hemisphere (R13) joins faceted
caps poorly regardless of polyhedron / staple count, while two faceted caps
splice cleanly. Two same-class equator splices = MARGINAL or better; cross-class
= UNSTABLE.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.image as mpimg

REPO = Path(__file__).resolve().parent.parent.parent
FIG = REPO / "figures"

PANELS = [
    ("hemi_dome_splice_md_2026-05-27_initial_vs_final.png",
     "(a) hemi_R13 + cube_dome\n67% UNSTABLE (24/36) — curved↔faceted"),
    ("hemi_dome_dodeca_md_2026-05-28_initial_vs_final.png",
     "(b) hemi_R13 + dodeca_dome\n47% UNSTABLE (25/53) — curved↔faceted, 12-face"),
    ("hemi_dome_stripped_md_2026-05-28_initial_vs_final.png",
     "(c) hemi_R13 + cube_dome STRIPPED (5 seam staples removed)\n68% UNSTABLE (21/31) — subtractive simplify FAILS"),
    ("dome_dome_md_1e7_2026-05-28_initial_vs_final.png",
     "(d) cube_dome + octa_dome\n12% MARGINAL (10/84) — faceted↔faceted (~6× more stable)"),
]


def main():
    fig, axes = plt.subplots(2, 2, figsize=(16, 9))
    fig.suptitle(
        "AFK63 iteration — 4 chimera classes under full 1e7 CUDA DNA2 MD (RunPod RTX 2000 Ada)\n"
        "VERDICT: the failure mode of hemi+dome is the CURVED↔FACETED JUNCTION, not equator splicing.\n"
        "Same-class (dome+dome, hemi+hemi) splices fine; cross-class systematically fails.",
        fontsize=13, fontweight="bold")
    for ax, (fname, title) in zip(axes.flat, PANELS):
        p = FIG / fname
        if p.exists():
            ax.imshow(mpimg.imread(p))
            ax.set_title(title, fontsize=10)
        else:
            ax.text(0.5, 0.5, f"missing\n{fname}", ha="center", va="center")
        ax.axis("off")
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    out = FIG / "afk63_4way_comparison_2026-05-28.png"
    fig.savefig(out, dpi=130)
    print(f"figure -> {out}")


if __name__ == "__main__":
    main()
