#!/usr/bin/env python3
"""Render: complete 5-fold R-sweep extended down to R9 — lesson #105 extreme test.

For dodeca: NEW LEADER R9_dodeca_v12b at 2.79 nm.
For icosa: pair distance drops monotonically but max bond saturates at 5.45 nm
  (icosa pre-existing staple-side bond floor).
"""

from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# Sweep 2026-05-13 V12b (z_window=6)
DODECA = [
    # (R label, hemi_eq, pair, max_bond)
    ("R9",  8.07,  1.90, 2.79),  # NEW LEADER
    ("R10", 9.02,  2.25, 2.79),
    ("R12", 9.96,  2.63, 2.79),
    ("R15", 12.80, 3.71, 3.85),
    ("R18", 15.63, 4.81, 4.97),
    ("R20", 17.52, 6.04, 6.15),
    ("R22", 18.47, 6.59, 6.68),
    ("R25", 21.31, 8.61, 8.71),
]
ICOSA = [
    ("R9",  8.07,  1.81, 5.45),
    ("R10", 9.02,  2.32, 5.45),
    ("R12", 9.96,  2.83, 5.45),
    ("R15", 12.80, 4.33, 5.45),
    ("R16", 13.74, 4.79, 5.45),
    ("R18", 15.63, 5.77, 5.85),
    ("R20", 17.52, 6.78, 6.88),
    ("R22", 18.47, 7.38, 7.49),
]


def main():
    _, axes = plt.subplots(1, 2, figsize=(14, 6))

    for ax, name, data, base_R, color in [
        (axes[0], "dodeca", DODECA, 19.64, "tab:orange"),
        (axes[1], "icosa", ICOSA, 16.21, "tab:green"),
    ]:
        rs = [d[1] for d in data]
        pds = [d[2] for d in data]
        mbs = [d[3] for d in data]
        labels = [d[0] for d in data]
        ax.plot(rs, mbs, "o-", color=color, lw=2.5, markersize=11, label="max bond (nm)")
        ax.plot(rs, pds, "s--", color="black", lw=1.5, markersize=8, alpha=0.7, label="V12b pair distance")
        ax.axhline(5.0, ls="--", c="gray", alpha=0.5, label="5 nm v1-splicer floor")
        ax.axhline(2.79 if name == "dodeca" else 5.45, ls=":", c=color, lw=1.5, alpha=0.5,
                   label=f"{name} pre-existing bond floor")
        ax.axvline(base_R, ls=":", c=color, lw=2, alpha=0.6, label=f"poly base R = {base_R} nm")
        for r, mb, lbl in zip(rs, mbs, labels):
            ax.annotate(lbl, (r, mb), xytext=(r+0.2, mb+0.2), fontsize=9)
        # Highlight leader
        leader_r, _, _, leader_mb = data[0]
        leader_lbl = data[0][0]
        if name == "dodeca":
            ax.scatter([rs[0]], [mbs[0]], s=350, c="red", marker="*", edgecolor="black", linewidth=1.5, zorder=10)
            ax.annotate(f"★ NEW LEADER\n{leader_lbl} → {leader_mb} nm", (rs[0], mbs[0]),
                        xytext=(11, 1.5), fontsize=10, color="red", fontweight="bold",
                        arrowprops=dict(arrowstyle="->", color="red", lw=1.5))
        ax.set_xlabel("hemi-eq R (nm)", fontsize=11)
        ax.set_ylabel("nm", fontsize=11)
        ax.set_title(f"{name} upper-cap full R-sweep (V12b)\nLesson #105: smaller R = better, saturates at poly bond floor",
                     fontsize=10)
        ax.legend(fontsize=8, loc="upper left")
        ax.grid(alpha=0.3)
        ax.set_ylim(0, max(mbs) + 1)

    plt.suptitle("5-fold polyhedra: complete R-sweep extends to R9 — chimera_R9_dodeca_v12b at 2.79 nm = NEW LEADER\n"
                 "Pair distance scales monotonically with R; max bond saturates at poly's pre-existing bond floor",
                 fontsize=12, fontweight="bold")
    plt.tight_layout()
    out = Path(__file__).parent.parent.parent / "figures" / "5fold_extreme_R_sweep_2026-05-13.png"
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
