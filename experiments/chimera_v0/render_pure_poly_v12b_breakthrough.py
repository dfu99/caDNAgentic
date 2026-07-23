#!/usr/bin/env python3
"""NEW: pure-poly V12b chimera family — autochain 8/10 breakthrough.

Every prior V12b variant used at least one dnaxis hemi. This is the
first V12b run on PURE polyhedron-only chimeras (no hemi).

Result: V12b dramatically improves vs legacy v1 for ALL matched-poly
homo combos:
  tetra+tetra: 5.10 -> 1.85 nm (2.7x)  FIRST SCAFFOLD-CLEAN PURE-POLY
  cube+cube:  12.15 -> 2.01 nm (6.0x)
  octa+octa:   5.15 -> 2.80 nm (1.8x)
  tetra+octa:  4.94 -> 2.12 nm (2.3x; hetero)

The legacy v1 splicer used a centroid-distance heuristic that landed
on bad spots for some polyhedra (especially cube). V12b's NN-pair
search finds the geometrically optimal splice point on every pair.

Staple max bonds remain pyDAEDALUS-inherent (lesson #106).
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


# Results 2026-05-13
PURE_POLY = [
    # (variant, scaffold_v12b, scaffold_legacy_v1, staple_v12b, total_nt)
    ("tetra+tetra", 1.85,  5.10, 2.92, 1857),  # CLEAN
    ("cube+cube",   2.01, 12.15, 2.89, 3788),  # marginal
    ("tetra+octa",  2.12,  4.94, 4.94, 2760),  # marginal
    ("octa+octa",   2.80,  5.15, 4.94, 3876),  # poor (octa floor)
]


def main():
    _, axes = plt.subplots(1, 2, figsize=(14, 6))

    # LEFT: V12b vs legacy v1 comparison
    ax = axes[0]
    variants = [p[0] for p in PURE_POLY]
    v12 = [p[1] for p in PURE_POLY]
    v1 = [p[2] for p in PURE_POLY]
    x = range(len(variants))
    ax.bar([i - 0.2 for i in x], v1, 0.4, color="lightgray", edgecolor="black",
           label="legacy v1 scaffold max")
    ax.bar([i + 0.2 for i in x], v12, 0.4, color="tab:green", edgecolor="black",
           label="V12b scaffold max")
    ax.axhline(2.0, ls="--", c="red", alpha=0.6, label="splicer-clean threshold")
    for i, (v1_, v12_) in enumerate(zip(v1, v12)):
        ax.text(i - 0.2, v1_ + 0.3, f"{v1_:.2f}", ha="center", fontsize=9)
        improvement = v1_ / v12_
        color = "green" if v12_ <= 2.0 else "orange"
        ax.text(i + 0.2, v12_ + 0.3, f"{v12_:.2f}\n{improvement:.1f}x",
                ha="center", fontsize=9, color=color, fontweight="bold")
    ax.set_xticks(list(x))
    ax.set_xticklabels(variants, fontsize=10)
    ax.set_ylabel("scaffold max bond (nm)", fontsize=11)
    ax.set_title("Pure-poly V12b: dramatic improvement vs legacy v1\n"
                 "tetra+tetra is FIRST SCAFFOLD-CLEAN PURE-POLY CHIMERA",
                 fontsize=11)
    ax.legend(fontsize=9, loc="upper right")
    ax.grid(alpha=0.3, axis="y")
    ax.set_ylim(0, 14)

    # RIGHT: scaffold vs staple — show pyDAEDALUS floor still applies
    ax = axes[1]
    for v, s, _, st, _ in [(p[0], p[1], p[2], p[3], p[4]) for p in PURE_POLY]:
        ax.scatter(s, st, s=200, edgecolor="black", zorder=5)
        ax.annotate(v, (s, st), xytext=(8, 5),
                    textcoords="offset points", fontsize=9)
    ax.axvline(2.0, ls="--", c="red", alpha=0.5, label="scaffold-clean")
    ax.axhline(5.0, ls="--", c="orange", alpha=0.5, label="staple 5nm floor")
    ax.set_xlabel("V12b scaffold max bond (nm)", fontsize=11)
    ax.set_ylabel("V12b staple max bond (nm)", fontsize=11)
    ax.set_title("Pure-poly V12b: splicer is clean; staple = pyDAEDALUS-inherent\n"
                 "octa floor 4.94, tetra/cube floor 2.89-2.92",
                 fontsize=11)
    ax.legend(fontsize=9)
    ax.grid(alpha=0.3)

    plt.suptitle("AUTOCHAIN 8/10 NEW: pure-poly V12b breakthrough — 4 NEW variants\n"
                 "tetra+tetra @ 1.85 nm = FIRST scaffold-clean pure-poly chimera (vs legacy 5.10 = 2.7x)",
                 fontsize=12, fontweight="bold")
    plt.tight_layout()
    out = Path(__file__).parent.parent.parent / "figures" / "pure_poly_v12b_breakthrough_2026-05-13.png"
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
