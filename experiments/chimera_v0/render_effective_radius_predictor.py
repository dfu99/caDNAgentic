#!/usr/bin/env python3
"""AFK15-T4: effective_radius as a splice-quality predictor.

Plots:
  LEFT: effective inner-ring radius per structure (polys + hemis).
  RIGHT: predicted pair distance |R_eff_a - R_eff_b| vs empirical pair
         distance for known V12b chimera builds.

If the linear relationship holds, R_eff is a useful PREDICTIVE tool —
estimate splice quality before building.
"""

from pathlib import Path
import numpy as np

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


# Effective inner-ring radii measured 2026-05-15 via effective_radius.py
R_EFF = {
    "J34":    4.76,
    "tetra":  4.76,
    "octa":   3.22,
    "cube":   7.14,
    "dodeca": 2.75,
    "icosa":  4.19,
    "R9":     7.21,
    "R10":    8.15,
    "R12":    9.10,
    "R15":   11.92,
    "R16":   12.87,
    "R18":   14.78,
    "R20":   16.65,
    "R22":   17.60,
    "R25":   20.43,
}

# Known empirical V12b pair distances
# (label_a, label_b, empirical_pair_nm)
EMPIRICAL = [
    # hemi+hemi spheres (matched)
    ("R9",  "R9",  0.000),
    ("R10", "R10", 0.000),
    ("R12", "R12", 0.000),
    ("R15", "R15", 0.000),
    ("R18", "R18", 0.000),
    ("R20", "R20", 0.000),
    # asymmetric hemi+hemi
    ("R9",  "R10", 0.676),
    ("R10", "R12", 0.371),
    ("R9",  "R12", 1.165),
    ("R12", "R15", 1.995),
    # hemi+poly
    ("R9",  "tetra",  0.240),
    ("R9",  "dodeca", 1.900),
    ("R9",  "icosa",  1.810),
    ("R9",  "J34",    0.880),
    ("R10", "tetra",  0.680),
    ("R12", "cube",   0.460),
    ("R12", "dodeca", 2.630),
    ("R15", "dodeca", 3.711),
    ("R18", "dodeca", 4.810),
    ("R22", "dodeca", 6.595),
    ("R15", "J34",    3.040),
    ("R18", "J34",    4.750),
    ("R20", "J34",    6.010),
    # pure poly
    ("tetra",  "tetra",  1.736),
    ("dodeca", "dodeca", 0.679),
    ("icosa",  "icosa",  1.418),
    ("J34",    "J34",    1.446),
    ("dodeca", "tetra",  1.715),
    ("icosa",  "tetra",  1.511),
    ("dodeca", "octa",   0.952),
    ("tetra",  "octa",   1.994),
]


def main():
    _, axes = plt.subplots(1, 2, figsize=(15, 6))

    # LEFT: inner-ring radii bar chart
    ax = axes[0]
    polys = ["J34", "tetra", "octa", "cube", "dodeca", "icosa"]
    hemis = ["R9", "R10", "R12", "R15", "R16", "R18", "R20", "R22", "R25"]
    poly_radii = [R_EFF[p] for p in polys]
    hemi_radii = [R_EFF[h] for h in hemis]
    x_p = list(range(len(polys)))
    x_h = list(range(len(polys), len(polys) + len(hemis)))
    ax.bar(x_p, poly_radii, color="tab:blue", edgecolor="black",
           label="pyDAEDALUS polyhedron")
    ax.bar(x_h, hemi_radii, color="tab:orange", edgecolor="black",
           label="dnaxis hemisphere")
    for i, p in enumerate(polys):
        ax.text(i, R_EFF[p] + 0.3, f"{R_EFF[p]:.1f}",
                ha="center", fontsize=9, fontweight="bold")
    for i, h in enumerate(hemis):
        ax.text(len(polys) + i, R_EFF[h] + 0.3, f"{R_EFF[h]:.1f}",
                ha="center", fontsize=9, fontweight="bold")
    ax.set_xticks(x_p + x_h)
    ax.set_xticklabels(polys + hemis, fontsize=10, rotation=0)
    ax.set_ylabel("effective inner-ring radius (nm)", fontsize=11)
    ax.set_title("Effective inner-ring R per structure\n"
                 "Polys cluster 2.75-7.14 nm; hemis 7.21-20.43",
                 fontsize=11)
    ax.legend(fontsize=10)
    ax.grid(alpha=0.3, axis="y")

    # RIGHT: predicted vs empirical pair distance
    ax = axes[1]
    pred = []
    emp = []
    labels = []
    for a, b, e in EMPIRICAL:
        if a not in R_EFF or b not in R_EFF:
            continue
        diff = abs(R_EFF[a] - R_EFF[b])
        pred.append(diff)
        emp.append(e)
        labels.append(f"{a}+{b}")
    pred_arr = np.array(pred)
    emp_arr = np.array(emp)
    ax.scatter(pred_arr, emp_arr, s=80, alpha=0.6, edgecolor="black", zorder=5)
    # Identity line
    M = max(pred_arr.max(), emp_arr.max()) + 1
    ax.plot([0, M], [0, M], "--", color="gray", alpha=0.5,
            label="empirical = predicted")
    # Linear fit
    m, b = np.polyfit(pred_arr, emp_arr, 1)
    pearson = np.corrcoef(pred_arr, emp_arr)[0, 1]
    xs = np.linspace(0, M, 50)
    ax.plot(xs, m * xs + b, "-", color="red", lw=2,
            label=f"fit: empirical ≈ {m:.2f}·predicted + {b:.2f}  (r={pearson:.2f})")
    # Label outliers
    for p, e, l in zip(pred_arr, emp_arr, labels):
        if abs(p - e) > 3:
            ax.annotate(l, (p, e), xytext=(5, 0),
                        textcoords="offset points", fontsize=8)
    ax.set_xlabel("predicted |R_eff_a - R_eff_b| (nm)", fontsize=11)
    ax.set_ylabel("empirical V12b pair distance (nm)", fontsize=11)
    ax.set_title(f"R_eff difference predicts pair distance (Pearson r={pearson:.2f})\n"
                 "Useful pre-build splice-quality estimator",
                 fontsize=11)
    ax.legend(fontsize=9, loc="upper left")
    ax.grid(alpha=0.3)

    plt.suptitle("AFK15-T4: effective_radius.py — predict splice quality from scaffold geometry\n"
                 "Pre-build estimator generalizes lessons #122-#125",
                 fontsize=12, fontweight="bold")
    plt.tight_layout()
    out = Path(__file__).parent.parent.parent / "figures" / "effective_radius_predictor_2026-05-15.png"
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")
    print(f"\nPredictor Pearson r = {pearson:.3f}")
    print(f"Linear fit: empirical_pair = {m:.2f} * predicted + {b:.2f}")


if __name__ == "__main__":
    main()
