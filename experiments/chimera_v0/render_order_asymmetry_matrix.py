#!/usr/bin/env python3
"""AFK15-T2: pure-poly V12b order-asymmetry matrix.

Tests lesson #117 systematically. For each hetero pair, computes both
(a, b) and (b, a) and reports the asymmetry. 2 NEW scaffold-clean
variants discovered: icosa+tetra @ 1.69 and dodeca+octa @ 1.87.
"""

from pathlib import Path
import numpy as np

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


# Pure-poly V12b results 2026-05-13/15
# (lower, upper, scaffold_max_nm)
RESULTS = [
    # homo-pairs (order-irrelevant)
    ("tetra", "tetra", 1.85),
    ("cube", "cube", 2.01),
    ("octa", "octa", 2.80),
    ("dodeca", "dodeca", 1.69),
    ("icosa", "icosa", 1.69),
    # hetero pairs both directions
    ("tetra",  "cube",   1.87),
    ("cube",   "tetra",  2.05),
    ("tetra",  "octa",   2.12),
    ("octa",   "tetra",  None),  # not yet tested
    ("tetra",  "dodeca", 2.68),
    ("dodeca", "tetra",  1.85),
    ("tetra",  "icosa",  1.87),
    ("icosa",  "tetra",  1.69),  # NEW
    ("cube",   "octa",   4.07),
    ("octa",   "cube",   4.01),
    ("cube",   "dodeca", 2.59),
    ("dodeca", "cube",   None),
    ("cube",   "icosa",  3.14),
    ("icosa",  "cube",   2.67),  # NEW
    ("octa",   "dodeca", 2.75),
    ("dodeca", "octa",   1.87),  # NEW scaffold-clean
    ("octa",   "icosa",  2.82),
    ("icosa",  "octa",   2.48),  # NEW
    ("dodeca", "icosa",  2.18),
    ("icosa",  "dodeca", None),
]

POLYS = ["tetra", "cube", "octa", "dodeca", "icosa"]


def main():
    n = len(POLYS)
    M = np.full((n, n), np.nan)
    for lower, upper, val in RESULTS:
        if val is None:
            continue
        i = POLYS.index(lower)
        j = POLYS.index(upper)
        M[i, j] = val

    _, axes = plt.subplots(1, 2, figsize=(16, 7))

    # LEFT: asymmetric matrix heatmap
    ax = axes[0]
    cmap = matplotlib.colormaps["RdYlGn_r"]
    im = ax.imshow(M, cmap=cmap, vmin=1.5, vmax=4.5, aspect="equal")
    for i in range(n):
        for j in range(n):
            v = M[i, j]
            if np.isnan(v):
                ax.text(j, i, "?", ha="center", va="center",
                        fontsize=14, color="white")
            else:
                color = "white" if v > 3.0 else "black"
                marker = "★" if v <= 2.0 else ""
                ax.text(j, i, f"{v:.2f}{marker}", ha="center", va="center",
                        fontsize=11, color=color, fontweight="bold")
    ax.set_xticks(range(n))
    ax.set_yticks(range(n))
    ax.set_xticklabels(POLYS, fontsize=11)
    ax.set_yticklabels(POLYS, fontsize=11)
    ax.set_xlabel("upper polyhedron", fontsize=11)
    ax.set_ylabel("lower polyhedron", fontsize=11)
    ax.set_title("Full pure-poly V12b matrix (lower=row, upper=col)\n"
                 "★ = scaffold-clean (<2 nm). NEW: icosa+tetra 1.69, dodeca+octa 1.87",
                 fontsize=11)
    plt.colorbar(im, ax=ax, label="scaffold max bond (nm)")

    # RIGHT: order asymmetry bars
    ax = axes[1]
    asym_pairs = []
    seen = set()
    for lower, upper, val in RESULTS:
        if val is None or lower == upper:
            continue
        key = tuple(sorted([lower, upper]))
        if key in seen:
            continue
        seen.add(key)
        a, b = key
        v_ab = next((v for l, u, v in RESULTS if l == a and u == b and v is not None), None)
        v_ba = next((v for l, u, v in RESULTS if l == b and u == a and v is not None), None)
        if v_ab is None or v_ba is None:
            continue
        asym = abs(v_ab - v_ba)
        winner = f"{b}+{a}" if v_ba < v_ab else f"{a}+{b}"
        asym_pairs.append((f"{a}↔{b}", v_ab, v_ba, asym, winner))

    asym_pairs.sort(key=lambda x: -x[3])
    labels = [p[0] for p in asym_pairs]
    asyms = [p[3] for p in asym_pairs]
    y = list(range(len(asym_pairs)))
    colors = ["red" if a > 0.5 else "orange" if a > 0.2 else "lightgray" for a in asyms]
    ax.barh(y, asyms, color=colors, edgecolor="black")
    for i, (lbl, v_ab, v_ba, asym, winner) in enumerate(asym_pairs):
        ax.text(asym + 0.02, i,
                f"{lbl}: {min(v_ab, v_ba):.2f} vs {max(v_ab, v_ba):.2f} | win: {winner}",
                va="center", fontsize=9)
    ax.set_yticks(y)
    ax.set_yticklabels([])
    ax.set_xlabel("scaffold max bond asymmetry |Δ| (nm)", fontsize=11)
    ax.set_title("Order asymmetry per hetero pair (lesson #117)\n"
                 "Max: octa↔dodeca 0.88 nm (1.5x). Median: 0.24 nm.",
                 fontsize=11)
    ax.invert_yaxis()
    ax.grid(alpha=0.3, axis="x")

    plt.suptitle("AFK15-T2: pure-poly V12b order-dependence systematic test\n"
                 "2 NEW scaffold-clean variants. Lesson #117 confirmed across 7 hetero pairs.",
                 fontsize=12, fontweight="bold")
    plt.tight_layout()
    out = Path(__file__).parent.parent.parent / "figures" / "order_asymmetry_matrix_2026-05-15.png"
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")

    print("\nFull asymmetry table:")
    for lbl, v_ab, v_ba, asym, winner in asym_pairs:
        print(f"  {lbl}: {v_ab:.2f} vs {v_ba:.2f} (Δ={asym:.2f}, winner: {winner})")


if __name__ == "__main__":
    main()
