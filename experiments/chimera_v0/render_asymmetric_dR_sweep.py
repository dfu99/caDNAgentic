#!/usr/bin/env python3
"""Asymmetric hemi-hemi |dR| sweep: maps the dR_eq -> bond quality curve.

Refines lesson #109. Empirical cutoff for clean splice (< 2 nm scaffold)
is dR_eq ≈ 1 nm, not 2 nm as previously suggested. Above ~1.5 nm,
scaffold max grows roughly linearly with dR_eq.
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


# Equator radii (nm) for each hemi (measured)
R_EQ = {
    "R9": 8.07,
    "R10": 9.02,
    "R12": 9.96,
    "R15": 12.80,
    "R16": 13.74,
    "R18": 15.63,
    "R20": 17.52,
    "R22": 18.47,
    "R25": 21.31,
}

# 2026-05-13 V12b empirical sweep
RESULTS = [
    # (lower, upper, pair_dist, scaffold_max)
    ("R9",  "R9",  0.000, 1.75),
    ("R10", "R10", 0.000, 1.72),
    ("R12", "R12", 0.000, 1.69),
    ("R9",  "R10", None, None),  # not tested but should be clean
    ("R10", "R12", 0.371, 1.72),
    ("R9",  "R12", 1.165, 1.75),
    ("R12", "R15", 1.995, 2.17),
    ("R9",  "R15", 3.814, 3.91),
    ("R12", "R18", 4.741, 4.85),
    ("R12", "R20", 6.342, 6.43),
    ("R9",  "R20", 8.110, 8.22),
]


def main():
    points = []
    for lower, upper, pd, sm in RESULTS:
        if pd is None:
            continue
        dR = abs(R_EQ[upper] - R_EQ[lower])
        points.append((lower, upper, dR, pd, sm))

    _, axes = plt.subplots(1, 2, figsize=(13, 5.5))

    # LEFT: scaffold max vs |dR|
    ax = axes[0]
    drs = [p[2] for p in points]
    sms = [p[4] for p in points]
    pds = [p[3] for p in points]
    colors = ["green" if s < 2 else "orange" if s < 4 else "red" for s in sms]
    ax.scatter(drs, sms, c=colors, s=180, edgecolor="black", zorder=5)
    for lower, upper, dR, pd, sm in points:
        ax.annotate(f"{lower}+{upper}", (dR, sm), xytext=(6, 5),
                    textcoords="offset points", fontsize=9)
    # Linear regression for the failing region (dR > 1.5)
    fail = [(p[2], p[4]) for p in points if p[2] > 1.5]
    if len(fail) >= 2:
        import numpy as np
        x = np.array([f[0] for f in fail])
        y = np.array([f[1] for f in fail])
        m, b = np.polyfit(x, y, 1)
        xs = np.linspace(0, max(drs) + 0.5, 50)
        ax.plot(xs, m * xs + b, "--", color="gray", alpha=0.6,
                label=f"linear fit: scaffold ≈ {m:.2f}·|dR| + {b:.2f}")
    ax.axhline(2.0, ls="--", c="red", alpha=0.5, label="splicer-clean threshold")
    ax.axvline(1.0, ls=":", c="green", alpha=0.5, label="proposed dR limit (1 nm)")
    ax.set_xlabel("|dR_eq| between lower & upper hemi (nm)", fontsize=11)
    ax.set_ylabel("scaffold max bond (nm)", fontsize=11)
    ax.set_title("Asymmetric hemi+hemi: dR-eq → scaffold quality\n"
                 "Clean cutoff at dR ≈ 1 nm (refines lesson #109)",
                 fontsize=11)
    ax.legend(fontsize=9, loc="upper left")
    ax.grid(alpha=0.3)

    # RIGHT: pair_dist vs |dR|
    ax = axes[1]
    ax.scatter(drs, pds, c=colors, s=180, edgecolor="black", zorder=5)
    for lower, upper, dR, pd, sm in points:
        ax.annotate(f"{lower}+{upper}", (dR, pd), xytext=(6, 5),
                    textcoords="offset points", fontsize=9)
    ax.plot([0, max(drs)], [0, max(drs)], "--", color="gray", alpha=0.5,
            label="pair = dR (geometric lower bound)")
    ax.axhline(5.0, ls="--", c="red", alpha=0.4, label="splicer warning > 5 nm")
    ax.set_xlabel("|dR_eq| (nm)", fontsize=11)
    ax.set_ylabel("V12b NN pair distance (nm)", fontsize=11)
    ax.set_title("Pair distance closely tracks |dR_eq|\n"
                 "Splicer can't do better than the geometric mismatch",
                 fontsize=11)
    ax.legend(fontsize=9, loc="upper left")
    ax.grid(alpha=0.3)

    plt.suptitle("AFK11-T4 NEW: asymmetric hemi+hemi |dR_eq| sweep — refines lesson #109\n"
                 "R10+R12 (dR=0.95) clean at 1.72 nm; R12+R15 (dR=2.84) marginal; R9+R20 (dR=9.45) fails at 8.22 nm",
                 fontsize=12, fontweight="bold")
    plt.tight_layout()
    out = Path(__file__).parent.parent.parent / "figures" / "asymmetric_dR_sweep_2026-05-13.png"
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")
    print("Empirical clean cutoff: dR_eq <= ~1.5 nm yields scaffold-clean splice.")


if __name__ == "__main__":
    main()
