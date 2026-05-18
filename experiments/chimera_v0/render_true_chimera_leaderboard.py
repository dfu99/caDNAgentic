#!/usr/bin/env python3
"""TRUE-CHIMERA leaderboard (PI 2026-05-15 constraint).

Filters library to TRUE chimeras only (must contain BOTH dnaxis hemi
AND pyDAEDALUS polyhedron). The lesson #100/#128 eval framework was
selecting homo-pair solutions (sphere+sphere, dodeca+dodeca, J34+J34)
which trivially minimize NN-pair distance but defeat the project's
purpose.

True-chimera leader: chimera_R12_cube_v12 @ 1.69 nm scaffold + 2.89 nm
staple (R12 hemi + cube poly).
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


# Top 10 TRUE chimeras from /tmp/lib_v2.csv filter
# (variant, scaffold_max_nm, staple_max_nm, n_nt)
TRUE_LEADERS = [
    ("R12_cube_v12",     1.69, 2.89, 3110, "hemi+cube"),
    ("R10_cube_v12",     1.72, 2.89, 2564, "hemi+cube"),
    ("R10_J34_v12b",     1.72, 4.77, 7248, "hemi+J34"),
    ("R9_cube_v12b",     1.75, 2.89, 2438, "hemi+cube"),
    ("R9_tetra_v12",     1.75, 2.92, 1623, "hemi+tetra"),
    ("R9_J34_v12b",      1.75, 4.77, 7122, "hemi+J34"),
    ("R9_icosa_v12b",    1.92, 5.45, 4904, "hemi+icosa"),
    ("R10_tetra",        2.00, 2.92, 1749, "hemi+tetra"),
    ("R9_dodeca_v13",    2.04, 2.79, 4992, "hemi+dodeca"),
    ("R12_J34_v12b",     2.04, 4.77, 7794, "hemi+J34"),
]

# Compare to (mis)leading "leaders" that are NOT true chimeras
NOT_TRUE = [
    ("R12+R12 sphere", 1.69, 0.43, "hemi+hemi"),
    ("dodeca+dodeca",  1.69, 2.79, "poly+poly"),
    ("icosa+icosa",    1.69, 5.45, "poly+poly"),
    ("J34+J34 barrel", 1.65, 4.77, "poly+poly"),
]


def main():
    _, axes = plt.subplots(1, 2, figsize=(14, 6.5))

    # LEFT: true chimera leaderboard
    ax = axes[0]
    labels = [t[0] for t in TRUE_LEADERS]
    scafs = [t[1] for t in TRUE_LEADERS]
    staps = [t[2] for t in TRUE_LEADERS]
    nts = [t[3] for t in TRUE_LEADERS]
    pair_types = [t[4] for t in TRUE_LEADERS]
    pair_colors = {"hemi+cube": "tab:purple", "hemi+J34": "tab:brown",
                    "hemi+tetra": "tab:red", "hemi+icosa": "tab:green",
                    "hemi+dodeca": "tab:orange"}
    y = list(range(len(TRUE_LEADERS)))
    width = 0.35
    ax.barh([i - width/2 for i in y], scafs, width,
            color=[pair_colors[t] for t in pair_types],
            edgecolor="black", label="scaffold max")
    ax.barh([i + width/2 for i in y], staps, width,
            color="lightgray", edgecolor="black", label="staple max")
    for i, (lbl, s, p, nt) in enumerate(zip(labels, scafs, staps, nts)):
        ax.text(max(s, p) + 0.15, i, f"{lbl} ({nt} nt)",
                va="center", fontsize=9)
    ax.axvline(2.0, ls="--", c="red", alpha=0.4, label="splicer-clean")
    ax.set_yticks(y)
    ax.set_yticklabels([])
    ax.set_xlabel("nm", fontsize=11)
    ax.set_title("TRUE-CHIMERA leaderboard (hemi + poly required, PI 2026-05-15)\n"
                 "LEADER: chimera_R12_cube_v12 @ 1.69 nm scaffold + 2.89 staple",
                 fontsize=11)
    ax.legend(fontsize=9, loc="lower right")
    ax.grid(alpha=0.3, axis="x")
    ax.invert_yaxis()
    ax.set_xlim(0, 7)

    # RIGHT: contrast with HOMO "fake" leaders
    ax = axes[1]
    homo_labels = [n[0] for n in NOT_TRUE]
    homo_scafs = [n[1] for n in NOT_TRUE]
    homo_pairs = [n[3] for n in NOT_TRUE]
    homo_colors = ["red"] * len(NOT_TRUE)
    y2 = list(range(len(NOT_TRUE)))
    ax.barh(y2, homo_scafs, color=homo_colors, edgecolor="black", alpha=0.5,
            label="HOMO (NOT chimeric)")
    for i, (lbl, s, t) in enumerate(zip(homo_labels, homo_scafs, homo_pairs)):
        ax.text(s + 0.05, i, f"{lbl} [{t}]", va="center", fontsize=10)
    # Show true-chimera best
    ax.barh([len(NOT_TRUE) + 0.5], [TRUE_LEADERS[0][1]], color="tab:purple",
            edgecolor="black", label=f"TRUE leader: {TRUE_LEADERS[0][0]}")
    ax.text(TRUE_LEADERS[0][1] + 0.05, len(NOT_TRUE) + 0.5,
            f"{TRUE_LEADERS[0][0]} (TRUE chimera, hemi+cube)",
            va="center", fontsize=10, fontweight="bold")
    ax.axvline(1.69, ls=":", c="gray", alpha=0.5, label="all tied at 1.69 nm scaffold")
    ax.set_yticks([])
    ax.set_xlabel("scaffold max bond (nm)", fontsize=11)
    ax.set_title("Prior 'leaders' were HOMO splices — defeating the project's purpose\n"
                 "TRUE chimera achieves SAME scaffold quality (1.69) with actual hybrid structure",
                 fontsize=11)
    ax.legend(fontsize=9, loc="lower right")
    ax.grid(alpha=0.3, axis="x")
    ax.invert_yaxis()
    ax.set_xlim(0, 2.5)

    plt.suptitle("PI CONSTRAINT 2026-05-15: chimera MUST contain both DNAxiS + pyDAEDALUS\n"
                 "Codified in is_true_chimera.py. 68/188 library variants are TRUE chimeras.",
                 fontsize=12, fontweight="bold")
    plt.tight_layout()
    out = Path(__file__).parent.parent.parent / "figures" / "true_chimera_leaderboard_2026-05-15.png"
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
