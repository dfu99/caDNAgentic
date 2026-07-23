#!/usr/bin/env python3
"""AFK15-T1: R+dodeca V12b sweep — does lesson #121's inner-ring mechanism
generalize from J34 (rotunda) to dodecahedron (platonic)?

Side-by-side comparison of R+J34 and R+dodeca families. If both show
pair distance growing monotonically with R, then the inner-ring mechanism
is general (not unique to Johnson rotundas).
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


# (R label, hemi_eq_nm, pair_nm, scaffold_max_nm)
R_J34 = [
    ("R9",  8.07,  0.88, 1.75),
    ("R10", 9.02,  1.46, 1.75),
    ("R12", 9.96,  1.91, 2.04),
    ("R15", 12.80, 3.04, 3.20),
    ("R18", 15.63, 4.75, 4.87),
    ("R20", 17.52, 6.01, 6.14),
    ("R22", 18.47, 6.63, 6.80),
]

R_DODECA = [
    ("R9",  8.07,  1.90, 2.79),  # existing
    ("R10", 9.02,  2.25, 2.43),
    ("R12", 9.96,  2.63, 2.74),
    ("R15", 12.80, 3.71, 3.85),
    ("R18", 15.63, 4.81, 4.97),
    ("R20", 17.52, 6.04, 6.15),
    ("R22", 18.47, 6.60, 6.68),
]


def main():
    _, axes = plt.subplots(1, 2, figsize=(14, 6))

    for ax, name, data, base_r_nm, color in [
        (axes[0], "J34 (rotunda)", R_J34, 16.21, "tab:brown"),
        (axes[1], "dodecahedron",  R_DODECA, 19.64, "tab:orange"),
    ]:
        rs = [d[1] for d in data]
        pairs = [d[2] for d in data]
        scafs = [d[3] for d in data]
        labels = [d[0] for d in data]
        ax.plot(rs, scafs, "o-", color=color, lw=2, markersize=11,
                label="scaffold max")
        ax.plot(rs, pairs, "s--", color="black", lw=1.5, markersize=9,
                alpha=0.7, label="NN pair distance")
        for r, s, lbl in zip(rs, scafs, labels):
            ax.annotate(lbl, (r, s), xytext=(0, 12),
                        textcoords="offset points", ha="center", fontsize=9)
        ax.axhline(2.0, ls="--", c="red", alpha=0.5, label="splicer-clean")
        ax.axvline(base_r_nm, ls=":", c="green", alpha=0.5,
                   label=f"{name} base R = {base_r_nm:.1f}")
        ax.set_xlabel("hemi equator R (nm)", fontsize=11)
        ax.set_ylabel("nm", fontsize=11)
        ax.set_title(f"R + {name} V12b sweep\n"
                     "monotonic — small hemi snaps to inner scaffold ring",
                     fontsize=11)
        ax.legend(fontsize=9, loc="upper left")
        ax.grid(alpha=0.3)
        ax.set_ylim(0, 8)

    plt.suptitle("AFK15-T1: lesson #121 generalizes — pair distance grows MONOTONICALLY with R\n"
                 "Both J34 (rotunda) and dodecahedron (platonic) have inner scaffold rings; small hemi wins for both",
                 fontsize=12, fontweight="bold")
    plt.tight_layout()
    out = Path(__file__).parent.parent.parent / "figures" / "R_dodeca_vs_J34_2026-05-15.png"
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
