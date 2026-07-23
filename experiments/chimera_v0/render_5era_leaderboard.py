#!/usr/bin/env python3
"""AFK13-T7: 5-era library leaderboard visualization.

Top 20 cleanest variants across all 5 eras, grouped + colored by era.
Companion to LIBRARY_MANIFEST.md.
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


# (variant, era, nt, scaffold_max, staple_max)
TOP_LEADERS = [
    ("R12_R12_sphere_v12b",   "dnaxis-only",     3006, 1.69, 0.43),
    ("dodeca_dodeca_v12b",    "pure-poly V12b",  9690, 1.69, 2.79),
    ("icosa_icosa_v12b",      "pure-poly V12b",  9602, 1.69, 5.45),
    ("R10_R10_sphere_v12b",   "dnaxis-only",     1971, 1.72, 0.46),
    ("R10_R12_asym_v12b",     "dnaxis-only",     2460, 1.72, 0.46),
    ("R9_R9_sphere_v12b",     "dnaxis-only",     1632, 1.75, 0.46),
    ("R9_R10_asym_v12b",      "dnaxis-only",     1845, 1.75, 0.46),
    ("R9_R12_ovoid_v12b",     "dnaxis-only",     2334, 1.75, 0.46),
    ("R12_R9_domecap_v12b",   "dnaxis-only",     2304, 1.75, 0.46),
    ("tetra_tetra_v12b",      "pure-poly V12b",  1857, 1.85, 2.92),
    ("dodeca_tetra_v12b",     "pure-poly V12b",  6321, 1.85, 2.92),
    ("tetra_cube_v12b",       "pure-poly V12b",  2672, 1.87, 2.92),
    ("tetra_icosa_v12b",      "pure-poly V12b",  5138, 1.87, 5.45),
    ("cube_cube_v12b",        "pure-poly V12b",  3788, 2.01, 2.89),
    ("R15_R15_sphere_v12b",   "dnaxis-only",     4707, 2.06, 0.42),
    ("R18_R18_sphere_v12b",   "dnaxis-only",     6948, 2.06, 0.45),
    ("R20_R20_sphere_v12b",   "dnaxis-only",     8808, 2.07, 0.43),
    ("dodeca_icosa_v12b",     "pure-poly V12b",  9602, 2.18, 5.45),
    ("R25_R25_sphere_v12b",   "dnaxis-only",    13062, 2.09, 0.43),
    ("R22_R22_sphere_v12b",   "dnaxis-only",    10097, 2.11, 0.45),
]

ERA_COLOR = {
    "dnaxis-only":     "tab:blue",
    "pure-poly V12b":  "tab:green",
    "hemi+poly V12b":  "tab:orange",
    "legacy v1/v4":    "lightgray",
    "multi-cap V11":   "tab:purple",
}


def main():
    _, ax = plt.subplots(figsize=(13, 8))

    # Sort by scaffold max ascending
    sorted_leaders = sorted(TOP_LEADERS, key=lambda x: x[3])
    variants = [x[0] for x in sorted_leaders]
    eras = [x[1] for x in sorted_leaders]
    nts = [x[2] for x in sorted_leaders]
    scaf = [x[3] for x in sorted_leaders]
    stap = [x[4] for x in sorted_leaders]
    colors = [ERA_COLOR[e] for e in eras]

    y = list(range(len(variants)))
    ax.barh(y, scaf, color=colors, edgecolor="black", alpha=0.9,
            label="scaffold max")
    for i, (v, s, st, nt) in enumerate(zip(variants, scaf, stap, nts)):
        nt_label = f"{nt:>5} nt"
        staple_status = " staple-clean" if st < 0.5 else f" staple {st:.2f}"
        ax.text(s + 0.04, i, f"{v}  {s:.2f}{staple_status}, {nt_label}",
                va="center", fontsize=8)

    ax.axvline(2.0, ls="--", c="red", alpha=0.5, label="splicer-clean (2 nm)")
    ax.axvline(1.0, ls=":", c="gray", alpha=0.4, label="PI eval (1 nm)")
    ax.set_yticks(y)
    ax.set_yticklabels([])
    ax.set_xlabel("scaffold max bond (nm)", fontsize=12)
    ax.set_title("AFK13-T7: 5-era library leaderboard — top 20 cleanest by scaffold max\n"
                 "R12_R12_sphere & dodeca_dodeca & icosa_icosa tied at 1.69 nm scaffold-clean",
                 fontsize=12, fontweight="bold")
    ax.invert_yaxis()
    ax.set_xlim(0, 3.5)
    ax.grid(alpha=0.3, axis="x")
    # Era legend
    for era, color in ERA_COLOR.items():
        if era in eras:
            ax.barh([], [], color=color, edgecolor="black", label=era)
    ax.legend(fontsize=10, loc="lower right")

    plt.tight_layout()
    out = Path(__file__).parent.parent.parent / "figures" / "library_leaderboard_5era_2026-05-15.png"
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")
    print(f"\nTop 5 by scaffold max:")
    for v, e, nt, s, st in sorted_leaders[:5]:
        print(f"  {v} ({e}): scaffold {s:.2f} nm, staple {st:.2f} nm, {nt} nt")


if __name__ == "__main__":
    main()
