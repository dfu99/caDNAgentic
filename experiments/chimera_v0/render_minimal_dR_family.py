#!/usr/bin/env python3
"""AFK12-T1: Comprehensive minimal-|dR_eq| asymmetric chimera family.

Spans 12 variants (9 spheres + 4 minimal-dR asymmetric ovoids + dome-cap).
Maps how the clean splice regime extends from matched-R spheres into
small-|dR| asymmetric ovoids, and where R>=15 emitter saturation kicks in.
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


# R_eq (nm) for reference
R_EQ = {"R9": 8.07, "R10": 9.02, "R12": 9.96, "R15": 12.80,
        "R16": 13.74, "R18": 15.63, "R20": 17.52, "R22": 18.47, "R25": 21.31}


# Combined family 2026-05-13 V12b results
# (lower, upper, dR_eq, pair_nm, scaffold_max_nm, nt_total, shape_class)
FAMILY = [
    ("R9",  "R9",  0.00, 0.000, 1.75, 1632, "sphere"),
    ("R10", "R10", 0.00, 0.000, 1.72, 1971, "sphere"),
    ("R12", "R12", 0.00, 0.000, 1.69, 3006, "sphere"),
    ("R15", "R15", 0.00, 0.000, 2.06, 4707, "sphere"),
    ("R16", "R16", 0.00, 0.000, 2.10, 5784, "sphere"),
    ("R18", "R18", 0.00, 0.000, 2.06, 6948, "sphere"),
    ("R20", "R20", 0.00, 0.000, 2.07, 8808, "sphere"),
    ("R22", "R22", 0.00, 0.000, 2.11, 10097, "sphere"),
    ("R25", "R25", 0.00, 0.000, 2.09, 13062, "sphere"),
    ("R9",  "R10", 0.95, 0.676, 1.75, 1845, "ovoid"),       # NEW
    ("R10", "R12", 0.94, 0.371, 1.72, 2460, "ovoid"),
    ("R9",  "R12", 1.89, 1.165, 1.75, 2334, "ovoid"),
    ("R12", "R9",  1.89, 1.165, 1.75, 2304, "dome-cap"),
    ("R15", "R16", 0.94, 0.440, 2.10, 5238, "ovoid"),       # NEW
    ("R18", "R20", 1.89, 1.433, 2.07, 7884, "ovoid"),       # NEW
    ("R22", "R25", 2.84, 2.244, 2.38, 11550, "ovoid (fails dR>1.5)"),  # NEW
]


def main():
    _, axes = plt.subplots(1, 2, figsize=(15, 6))

    # LEFT: dR vs scaffold_max
    ax = axes[0]
    drs = [f[2] for f in FAMILY]
    sms = [f[4] for f in FAMILY]
    nts = [f[5] for f in FAMILY]
    sizes = [40 + nt / 80 for nt in nts]
    shapes = [f[6] for f in FAMILY]
    colors_map = {"sphere": "tab:blue", "ovoid": "tab:green",
                  "dome-cap": "tab:orange", "ovoid (fails dR>1.5)": "tab:red"}
    colors = [colors_map[s] for s in shapes]
    ax.scatter(drs, sms, c=colors, s=sizes, edgecolor="black", alpha=0.8, zorder=5)
    for lower, upper, dR, pd, sm, nt, sh in FAMILY:
        ax.annotate(f"{lower}+{upper}", (dR, sm), xytext=(6, 5),
                    textcoords="offset points", fontsize=8)
    ax.axhline(2.0, ls="--", c="red", alpha=0.4, label="splicer-clean threshold")
    ax.axhline(2.06, ls=":", c="purple", alpha=0.5, label="R≥15 emitter floor")
    ax.axvline(1.5, ls=":", c="orange", alpha=0.4, label="splicer dR limit (#113)")
    # Custom legend for shapes
    for sh, c in colors_map.items():
        ax.scatter([], [], c=c, s=80, edgecolor="black", label=sh)
    ax.set_xlabel("|dR_eq| (nm)", fontsize=11)
    ax.set_ylabel("scaffold max bond (nm)", fontsize=11)
    ax.set_title("dnaxis-only chimera family map (16 variants)\n"
                 "Bubble size = nt count. Two regimes: small-R splicer-clean, R≥15 emitter-limited",
                 fontsize=11)
    ax.legend(fontsize=8, loc="lower right")
    ax.grid(alpha=0.3)
    ax.set_xlim(-0.2, 3.2)
    ax.set_ylim(1.5, 2.6)

    # RIGHT: nt count vs sphere diameter
    ax = axes[1]
    for lower, upper, dR, pd, sm, nt, sh in FAMILY:
        diameter = (R_EQ[lower] + R_EQ[upper])
        ax.scatter(nt, diameter, c=colors_map[sh], s=80, edgecolor="black",
                   zorder=5)
        ax.annotate(f"{lower}+{upper}", (nt, diameter), xytext=(5, 3),
                    textcoords="offset points", fontsize=8)
    ax.axvline(7249, ls="--", c="tab:red", alpha=0.5, label="M13 (7249 nt)")
    ax.axvline(8064, ls="--", c="tab:green", alpha=0.5, label="p8064")
    ax.set_xlabel("total nt", fontsize=11)
    ax.set_ylabel("sphere/ovoid diameter (sum of eq radii, nm)", fontsize=11)
    ax.set_title("Chimera size space — nt count vs physical diameter\n"
                 "Sub-M13 family extends from 1632 (R9+R9) to 6948 (R18+R18)",
                 fontsize=11)
    ax.legend(fontsize=9, loc="lower right")
    ax.grid(alpha=0.3)

    plt.suptitle("AFK12-T1: dnaxis-only chimera family — 16 variants spanning 14-50 nm diameter\n"
                 "NEW: R9+R10 (smallest asymmetric, 1845 nt) + 3 more sub-1.5-nm-dR variants",
                 fontsize=12, fontweight="bold")
    plt.tight_layout()
    out = Path(__file__).parent.parent.parent / "figures" / "minimal_dR_family_2026-05-13.png"
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
