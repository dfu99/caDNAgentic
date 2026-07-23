#!/usr/bin/env python3
"""Document the wide-base hemi + small-poly cap FAILURE curve.

Big hemi (R20-R25) + tetra cap fails: pair distance 8-12 nm, scaffold
max 9-13 nm. Geometric mismatch dominates — same pattern as lesson #113
for hemi+hemi, applied to hemi+poly cross-era.
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


# (lower_label, lower_eq_nm, upper_label, upper_base_nm, dR, pair_nm, scaffold_max)
RESULTS = [
    # All R-tetra results 2026-05-13 V12b. Lower equator vs tetra base 7.71 nm.
    ("R9 hemi",  8.07,  "tetra", 7.71, 0.36, 0.24, 2.92),  # near-aligned, clean
    ("R10 hemi", 9.02,  "tetra", 7.71, 1.31, 0.68, 2.92),
    ("R12 hemi", 9.96,  "tetra", 7.71, 2.25, 1.50, 2.92),
    ("R15 hemi", 12.80, "tetra", 7.71, 5.09, 4.30, 7.70),   # legacy v1
    ("R20 hemi", 17.52, "tetra", 7.71, 9.81, 8.76, 9.53),   # NEW failure
    ("R22 hemi", 18.47, "tetra", 7.71, 10.76, 9.66, 10.39), # NEW failure
    ("R25 hemi", 21.31, "tetra", 7.71, 13.60, 12.39, 13.05), # NEW failure
]


def main():
    _, axes = plt.subplots(1, 2, figsize=(14, 6))

    drs = [r[4] for r in RESULTS]
    pairs = [r[5] for r in RESULTS]
    scafs = [r[6] for r in RESULTS]
    labels = [r[0].replace(" hemi", "") + "+tetra" for r in RESULTS]
    colors = ["green" if s <= 3 else "orange" if s <= 5 else "red" for s in scafs]

    # LEFT: dR vs scaffold max
    ax = axes[0]
    ax.scatter(drs, scafs, c=colors, s=200, edgecolor="black", zorder=5)
    for i, (lbl, dR, s) in enumerate(zip(labels, drs, scafs)):
        ax.annotate(lbl, (dR, s), xytext=(6, 5),
                    textcoords="offset points", fontsize=9)
    # Linear fit to all 7 points
    import numpy as np
    m, b = np.polyfit(drs, scafs, 1)
    xs = np.linspace(0, max(drs) + 1, 50)
    ax.plot(xs, m * xs + b, "--", color="gray", alpha=0.6,
            label=f"linear fit: scaffold ≈ {m:.2f}·|dR| + {b:.2f}")
    ax.axhline(2.0, ls="--", c="red", alpha=0.5, label="splicer-clean threshold")
    ax.axvline(1.5, ls=":", c="orange", alpha=0.5, label="lesson #113 dR limit")
    ax.set_xlabel("|R_eq_hemi − R_base_tetra| (nm)", fontsize=11)
    ax.set_ylabel("scaffold max bond (nm)", fontsize=11)
    ax.set_title("Wide-base hemi + small tetra cap: |dR| → scaffold quality\n"
                 "Same linear law as hemi+hemi (lesson #113)",
                 fontsize=11)
    ax.legend(fontsize=9)
    ax.grid(alpha=0.3)

    # RIGHT: pair distance vs |dR|
    ax = axes[1]
    ax.scatter(drs, pairs, c=colors, s=200, edgecolor="black", zorder=5)
    for i, (lbl, dR, p) in enumerate(zip(labels, drs, pairs)):
        ax.annotate(lbl, (dR, p), xytext=(6, 5),
                    textcoords="offset points", fontsize=9)
    ax.plot([0, max(drs)], [0, max(drs)], "--", color="gray", alpha=0.5,
            label="pair = |dR| (geometric lower bound)")
    ax.axhline(5.0, ls="--", c="red", alpha=0.4, label="splicer warning > 5 nm")
    ax.set_xlabel("|R_eq_hemi − R_base_tetra| (nm)", fontsize=11)
    ax.set_ylabel("V12b pair distance (nm)", fontsize=11)
    ax.set_title("Pair distance closely tracks |dR| — splicer can't bridge mismatch\n"
                 "R20+tetra hits 8.76 nm pair, R25+tetra 12.39 nm",
                 fontsize=11)
    ax.legend(fontsize=9, loc="upper left")
    ax.grid(alpha=0.3)

    plt.suptitle("NEW (autochain 3/10): wide-base + small-cap fails — lesson #113 generalizes to hemi+poly\n"
                 "R20+tetra (9.53), R22+tetra (10.39), R25+tetra (13.05 nm) — 3 NEW failure-curve datapoints",
                 fontsize=12, fontweight="bold")
    plt.tight_layout()
    out = Path(__file__).parent.parent.parent / "figures" / "wide_base_failure_2026-05-15.png"
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
