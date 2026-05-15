#!/usr/bin/env python3
"""AFK13-T8: full autochain 1-9 arc summary.

Shows the leader progression of the equator-splicer iteration across
multiple AFK chains (10-13). Each leader corresponds to a lesson or
splicer-version change.
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


# (date, leader_variant, max_bond_nm, lesson, era, autochain)
LEADERS = [
    ("2026-05-05", "chimera_spliced (R20+J34)", 7.67, "baseline (v1)", "legacy v1", 0),
    ("2026-05-12", "chimera_R15_octa_v4",       4.94, "#94 (v4 hemi+octa)", "hemi+poly", 0),
    ("2026-05-13", "chimera_R10_tetra",         2.00, "#98 PI alignment",   "hemi+poly V12b", 1),
    ("2026-05-13", "chimera_R12_cube",          2.46, "#101 R+cube",        "hemi+poly V12b", 2),
    ("2026-05-13", "chimera_R9_dodeca_v12b",    2.79, "#106 R9 universal",  "hemi+poly V12b", 7),
    ("2026-05-13", "chimera_R9_R9_sphere_v12b", 1.75, "#108 dnaxis-only",   "dnaxis-only", 9),
    ("2026-05-13", "chimera_R12_R12_sphere_v12b", 1.69, "#110 R-sweep",     "dnaxis-only", 10),
    ("2026-05-13", "chimera_tetra_tetra_v12b",  1.85, "#115 pure-poly V12b","pure-poly V12b", 8),
    ("2026-05-13", "chimera_dodeca_dodeca_v12b", 1.69, "#116 retraction",   "pure-poly V12b", 9),
    ("2026-05-13", "chimera_icosa_icosa_v12b",   1.69, "#116 retraction",   "pure-poly V12b", 9),
]

ERA_COLOR = {
    "legacy v1":         "lightgray",
    "hemi+poly":         "tab:gray",
    "hemi+poly V12b":    "tab:orange",
    "dnaxis-only":       "tab:blue",
    "pure-poly V12b":    "tab:green",
}


def main():
    _, ax = plt.subplots(figsize=(15, 7))

    x = list(range(len(LEADERS)))
    bonds = [l[2] for l in LEADERS]
    eras = [l[4] for l in LEADERS]
    variants = [l[1] for l in LEADERS]
    lessons = [l[3] for l in LEADERS]
    colors = [ERA_COLOR[e] for e in eras]

    bars = ax.bar(x, bonds, color=colors, edgecolor="black", alpha=0.9, width=0.7)

    for i, (bar, bond, lesson) in enumerate(zip(bars, bonds, lessons)):
        ax.text(i, bond + 0.15, f"{bond:.2f}", ha="center", fontsize=10,
                fontweight="bold")
        ax.text(i, -0.45, lesson, ha="center", fontsize=8, rotation=20)

    # Connecting line showing leader progression
    leader_x = [0]
    leader_bond = [bonds[0]]
    cur_best = bonds[0]
    for i, b in enumerate(bonds[1:], start=1):
        if b < cur_best:
            leader_x.append(i)
            leader_bond.append(b)
            cur_best = b
    ax.plot(leader_x, leader_bond, "o-", color="red", lw=2.5, markersize=12,
            zorder=5, label="leader progression")

    ax.axhline(2.0, ls="--", c="red", alpha=0.4, label="splicer-clean (2 nm)")
    ax.axhline(5.0, ls=":", c="orange", alpha=0.5, label="v1 floor (5 nm)")
    ax.set_xticks(x)
    ax.set_xticklabels([v.replace("chimera_", "") for v in variants],
                        rotation=30, ha="right", fontsize=9)
    ax.set_ylabel("max bond (nm)", fontsize=12)
    ax.set_title("AFK13-T8: equator splicer iteration arc — chimera_spliced → R12+R12_sphere (4.5x)\n"
                 "10 leader variants across 5 eras + 9 codified lessons (May 2026)",
                 fontsize=12, fontweight="bold")
    # Era legend
    for era, color in ERA_COLOR.items():
        if era in eras:
            ax.bar([], [], color=color, edgecolor="black", label=era)
    ax.legend(fontsize=9, loc="upper right")
    ax.grid(alpha=0.3, axis="y")
    ax.set_ylim(-1.0, 9)
    plt.tight_layout()
    out = Path(__file__).parent.parent.parent / "figures" / "autochain_arc_summary_2026-05-15.png"
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")
    print(f"\nLeader progression: {bonds[0]:.2f} → {min(bonds):.2f} nm "
          f"({bonds[0]/min(bonds):.1f}x improvement)")


if __name__ == "__main__":
    main()
