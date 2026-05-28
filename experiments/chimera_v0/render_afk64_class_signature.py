#!/usr/bin/env python3
"""AFK64-T3: class-signature figure — non-equator nesting joins the MARGINAL class.

Four MD-validated MARGINAL designs at full 1e7 CUDA DNA2 on RunPod (RTX 2000 Ada),
all in the 11-26% disassociation band:
  (a) R9_nested_cube       12% MARGINAL — NON-equator hemi+dome (cross-class)
  (b) cube_dome + octa_dome 11% MARGINAL — dome+dome equator (faceted+faceted)
  (c) cube_dome + dodeca_dome 12% MARGINAL — dome+dome equator
  (d) dodeca_dome + octa_dome 26% MARGINAL — dome+dome equator (weakest)

Contrast with the curved+faceted EQUATOR class (45-68% UNSTABLE, lesson #204):
non-equator nesting converts the unstable class into the stable class without
changing the component domains.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.image as mpimg
import matplotlib.pyplot as plt

REPO = Path(__file__).resolve().parent.parent.parent
FIG = REPO / "figures"

PANELS = [
    ("nested_cube_R9_md_1e7_2026-05-28_initial_vs_final.png",
     "(a) R9 + nested cube — NON-equator cross-class\n"
     "12% MARGINAL (8/67) at 1e7  •  7730 nt  •  curved+faceted, NESTED",
     "tab:purple"),
    ("dome_dome_md_1e7_2026-05-28_initial_vs_final.png",
     "(b) cube_dome + octa_dome — equator splice (same-class)\n"
     "11% MARGINAL (10/84) at 1e7  •  10121 nt  •  faceted+faceted",
     "tab:blue"),
    ("dome_dome_cube_dodeca_md_1e7_2026-05-28_initial_vs_final.png",
     "(c) cube_dome + dodeca_dome — equator splice (same-class)\n"
     "12% MARGINAL (12/97) at 1e7  •  12587 nt  •  faceted+faceted",
     "tab:blue"),
    ("dome_dome_dodeca_octa_md_1e7_2026-05-28_initial_vs_final.png",
     "(d) dodeca_dome + octa_dome — equator splice (same-class)\n"
     "26% MARGINAL (25/97) at 1e7  •  12675 nt  •  faceted+faceted, weakest",
     "tab:blue"),
]


def main():
    fig, axes = plt.subplots(2, 2, figsize=(16, 9.5))
    fig.suptitle(
        "AFK64 — four MD-validated MARGINAL chimeras at full 1e7 CUDA DNA2 (RunPod RTX 2000 Ada)\n"
        "Lesson #205: NON-equator nesting (a) rescues the cross-class join — same stability as same-class dome+dome (b,c,d).\n"
        "All four sit at 11–26% disassociation; the hemi+dome EQUATOR class (lesson #204) was 45–68% UNSTABLE.",
        fontsize=13, fontweight="bold")
    for ax, (fname, title, color) in zip(axes.flat, PANELS):
        p = FIG / fname
        if p.exists():
            ax.imshow(mpimg.imread(p))
        else:
            ax.text(0.5, 0.5, f"missing\n{fname}", ha="center", va="center")
        ax.set_title(title, fontsize=10.5, color=color, fontweight="bold")
        ax.axis("off")
    fig.tight_layout(rect=(0, 0, 1, 0.91))
    out = FIG / "afk64_class_signature_2026-05-28.png"
    fig.savefig(out, dpi=130)
    print(f"figure -> {out}")


if __name__ == "__main__":
    main()
