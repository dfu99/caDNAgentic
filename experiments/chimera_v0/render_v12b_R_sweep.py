#!/usr/bin/env python3
"""Render: R-sweep for icosa AND dodeca via V12b (z_window=6 default).

Shows max bond and pair distance vs hemi R for both 5-fold polyhedra.
Reveals "smaller R is better" for both — lesson #105.
"""

from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# Sweep data measured 2026-05-13 with V12b (z_window=6 default)
ICOSA = [
    # (R label, hemi_eq, pair, max_bond)
    ("R15", 12.80, 4.33, 5.45),
    ("R16", 13.74, 4.79, 5.45),
    ("R18", 15.63, 5.77, 5.85),
    ("R20", 17.52, 6.78, 6.88),
    ("R22", 18.47, 7.38, 7.49),
]

DODECA = [
    ("R15", 12.80, 3.71, 3.85),
    ("R18", 15.63, 4.81, 4.97),
    ("R20", 17.52, 6.04, 6.15),
    ("R22", 18.47, 6.59, 6.68),
    ("R25", 21.31, 8.61, 8.71),
]


def main():
    _, axes = plt.subplots(1, 2, figsize=(13, 5.5))

    for ax, name, data, base_R, color in [
        (axes[0], "icosa", ICOSA, 16.21, "tab:green"),
        (axes[1], "dodeca", DODECA, 19.64, "tab:orange"),
    ]:
        rs = [d[1] for d in data]
        pds = [d[2] for d in data]
        mbs = [d[3] for d in data]
        labels = [d[0] for d in data]
        ax.plot(rs, mbs, "o-", color=color, lw=2, markersize=10, label="max bond (nm)")
        ax.plot(rs, pds, "s--", color="black", lw=1.5, markersize=8, alpha=0.6, label="V12b pair dist")
        ax.axhline(5.0, ls="--", c="gray", alpha=0.5, label="5 nm v1-splicer floor")
        ax.axvline(base_R, ls=":", c=color, lw=2, alpha=0.7, label=f"poly base R = {base_R} nm")
        for r, mb, lbl in zip(rs, mbs, labels):
            ax.annotate(lbl, (r, mb), xytext=(r+0.15, mb+0.15), fontsize=9)
        ax.set_xlabel("hemi-eq R (nm)", fontsize=11)
        ax.set_ylabel("nm", fontsize=11)
        ax.set_title(f"{name} upper-cap (V12b z_window=6)\nSmaller R = cleaner splice",
                     fontsize=11)
        ax.legend(fontsize=9)
        ax.grid(alpha=0.3)
        ax.set_ylim(0, max(mbs) + 1)

    plt.suptitle("Lesson #105: For 5-fold polyhedra (icosa, dodeca), smaller hemi R = better splice\n"
                 "chimera_R15_dodeca_v12b at 3.85 nm — NEW DODECA LEADER",
                 fontsize=12, fontweight="bold")
    plt.tight_layout()
    out = Path(__file__).parent.parent.parent / "figures" / "v12b_R_sweep_icosa_dodeca_2026-05-13.png"
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
