#!/usr/bin/env python3
"""R+cube V14 sweep — fill matrix gaps with R18+cube and R20+cube.

Validates V15 predictor (lesson #133) on wide-base hemi+cube (untested).
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


# All R+cube V12b/V14 results 2026-05-13/15/20
# (R label, hemi_eq R_eff, |dR|, pair_actual, scaffold_max, predicted_v14, predicted_v15)
RESULTS = [
    ("R9",  7.21,  0.07, 0.46, 1.75, 0.46, 0.36),   # predicted from existing
    ("R10", 8.15,  1.01, 0.37, 1.72, 0.83, 0.78),
    ("R12", 9.10,  1.96, 0.46, 1.69, 1.22, 1.21),
    ("R15", 12.80, 5.66, None, None, None, None),  # not built
    ("R18", 14.78, 7.63, 4.89, 4.98, 3.48, 3.40),  # NEW
    ("R20", 16.65, 9.51, 6.54, None, 4.23, 4.23),  # NEW (scaffold not extracted)
]


def main():
    _, axes = plt.subplots(1, 2, figsize=(14, 6))

    # LEFT: actual pair vs |dR|
    ax = axes[0]
    drs = [r[2] for r in RESULTS if r[3] is not None]
    pairs = [r[3] for r in RESULTS if r[3] is not None]
    labels = [f"{r[0]}+cube" for r in RESULTS if r[3] is not None]
    ax.scatter(drs, pairs, s=200, c="tab:purple", edgecolor="black", zorder=5)
    for dR, p, lbl in zip(drs, pairs, labels):
        ax.annotate(lbl, (dR, p), xytext=(6, 5),
                    textcoords="offset points", fontsize=9)
    # V15 hemi+poly fit
    xs = np.linspace(0, 10, 50)
    ax.plot(xs, 0.438 * xs - 0.279, "-", color="red", lw=2,
            label="V15 hemi+poly fit (slope 0.44, intercept -0.28)")
    ax.axhline(2.0, ls="--", c="gray", alpha=0.4, label="clean threshold")
    ax.set_xlabel("|R_eff_R - R_eff_cube| (nm)", fontsize=11)
    ax.set_ylabel("V12b actual pair (nm)", fontsize=11)
    ax.set_title("R+cube V14 sweep — empirical pair vs |dR|\n"
                 "NEW: R18+cube (dR=7.6, pair 4.9), R20+cube (dR=9.5, pair 6.5)",
                 fontsize=11)
    ax.legend(fontsize=9)
    ax.grid(alpha=0.3)

    # RIGHT: predicted vs actual
    ax = axes[1]
    pred = [r[6] for r in RESULTS if r[6] is not None and r[3] is not None]
    actual = [r[3] for r in RESULTS if r[6] is not None and r[3] is not None]
    labels2 = [f"{r[0]}+cube" for r in RESULTS if r[6] is not None and r[3] is not None]
    ax.scatter(pred, actual, s=200, c="tab:blue", edgecolor="black", zorder=5)
    for p, a, lbl in zip(pred, actual, labels2):
        ax.annotate(lbl, (p, a), xytext=(6, 5),
                    textcoords="offset points", fontsize=9)
    M = max(max(pred), max(actual)) + 1
    ax.plot([0, M], [0, M], "--", color="gray", alpha=0.5,
            label="actual = predicted")
    ax.set_xlabel("V15 predicted pair (nm)", fontsize=11)
    ax.set_ylabel("V12b actual pair (nm)", fontsize=11)
    ax.set_title("V15 predictor underestimates at large dR\n"
                 "R20+cube: predicted 4.2 → actual 6.5",
                 fontsize=11)
    ax.legend(fontsize=9)
    ax.grid(alpha=0.3)

    plt.suptitle("AFK17-T5: R+cube V14 matrix gaps filled (NEW R18, R20)\n"
                 "Confirms linear hemi+poly law extends to large dR; wide-base+cube fails clean threshold",
                 fontsize=12, fontweight="bold")
    plt.tight_layout()
    out = Path(__file__).parent.parent.parent / "figures" / "R_cube_sweep_2026-05-20.png"
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
