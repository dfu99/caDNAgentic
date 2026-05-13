#!/usr/bin/env python3
"""Render the FULL pure-poly V12b chimera matrix (AFK13-T5).

5x5 matrix of (lower, upper) pyDAEDALUS polyhedron pairs spliced via
V12b. Per lesson #114, V12b is order-symmetric, so the matrix is also
symmetric — only 15 unique unordered pairs.

Tetra is a HUB: every pair involving tetra is scaffold-clean or near-clean.
"""

from pathlib import Path
import numpy as np

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


POLYS = ["tetra", "cube", "octa", "dodeca", "icosa"]

# Scaffold max bonds for each unordered (lower, upper) pair
SCAFFOLD = {
    ("tetra",  "tetra"):  1.85,
    ("tetra",  "cube"):   1.87,
    ("tetra",  "octa"):   2.12,
    ("tetra",  "dodeca"): 2.68,
    ("tetra",  "icosa"):  1.87,
    ("cube",   "cube"):   2.01,
    ("cube",   "octa"):   4.01,
    ("cube",   "dodeca"): 2.59,
    ("cube",   "icosa"):  3.14,
    ("octa",   "octa"):   2.80,
    ("octa",   "dodeca"): 2.75,
    ("octa",   "icosa"):  2.82,
    ("dodeca", "dodeca"): 1.69,
    ("dodeca", "icosa"):  2.18,
    ("icosa",  "icosa"):  1.69,
}


def main():
    # Build symmetric matrix
    n = len(POLYS)
    M = np.zeros((n, n))
    for i, a in enumerate(POLYS):
        for j, b in enumerate(POLYS):
            key = (a, b) if (a, b) in SCAFFOLD else (b, a)
            M[i, j] = SCAFFOLD.get(key, np.nan)

    fig, ax = plt.subplots(figsize=(9, 8))

    cmap = matplotlib.colormaps["RdYlGn_r"]
    im = ax.imshow(M, cmap=cmap, vmin=1.5, vmax=4.5, aspect="equal")

    # Annotate cells
    for i in range(n):
        for j in range(n):
            val = M[i, j]
            color = "white" if val > 3.0 else "black"
            marker = "*" if val <= 2.0 else ""
            ax.text(j, i, f"{val:.2f}{marker}", ha="center", va="center",
                    fontsize=12, color=color, fontweight="bold")

    ax.set_xticks(range(n))
    ax.set_yticks(range(n))
    ax.set_xticklabels(POLYS, fontsize=12)
    ax.set_yticklabels(POLYS, fontsize=12)
    ax.set_xlabel("upper polyhedron", fontsize=12)
    ax.set_ylabel("lower polyhedron", fontsize=12)
    ax.set_title("Pure-poly V12b matrix — scaffold max bond (nm)\n"
                 "★ = scaffold-clean (< 2 nm). 6/15 unique pairs are clean.",
                 fontsize=12)

    cbar = plt.colorbar(im, ax=ax, label="scaffold max bond (nm)")
    cbar.ax.axhline(2.0, color="red", linewidth=2)

    # Highlight tetra row/col (the "hub")
    for i, p in enumerate(POLYS):
        if p == "tetra":
            ax.add_patch(plt.Rectangle((-0.5, i - 0.5), n, 1, fill=False,
                                        edgecolor="blue", linewidth=2.5))
            ax.add_patch(plt.Rectangle((i - 0.5, -0.5), 1, n, fill=False,
                                        edgecolor="blue", linewidth=2.5))

    plt.tight_layout()
    out = Path(__file__).parent.parent.parent / "figures" / "pure_poly_v12b_matrix_2026-05-13.png"
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")
    clean = [(k[0], k[1], v) for k, v in SCAFFOLD.items() if v <= 2.0]
    print(f"\nScaffold-clean variants ({len(clean)}/15):")
    for a, b, v in sorted(clean, key=lambda x: x[2]):
        print(f"  {a}+{b}: {v:.2f} nm")


if __name__ == "__main__":
    main()
