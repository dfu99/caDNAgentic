#!/usr/bin/env python3
"""AFK19-T2: PCA shape evolution across V12b → min @ 277K → MD @ 300K.

Tracks chimera_R12_cube_v12 through 3 states:
  pre  (V12b output, no relaxation)
  mid  (after stage 1 min @ 277K)
  post (after stage 2 NVT MD @ 300K)
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


# (state, lower_flat, upper_flat, full_flat, bbox_x, bbox_y, bbox_z, label)
STATES = [
    ("V12b PRE",         0.566, 0.730, 0.789, 27.24, 21.50, 21.50, "pre"),
    ("min @ 277K",       0.514, 0.703, 0.888, 26.87, 23.75, 23.87, "mid"),
    ("NVT MD @ 300K",    0.773, 0.573, 0.805, 36.00, 32.27, 28.98, "post"),
]


def main():
    _, axes = plt.subplots(1, 2, figsize=(13, 5.5))

    # LEFT: flatness evolution
    ax = axes[0]
    x = list(range(len(STATES)))
    lower = [s[1] for s in STATES]
    upper = [s[2] for s in STATES]
    fullf = [s[3] for s in STATES]
    width = 0.27
    ax.bar([i - width for i in x], lower, width,
           color="tab:blue", edgecolor="black", label="lower half (R12 hemi)")
    ax.bar(x, upper, width,
           color="tab:purple", edgecolor="black", label="upper half (cube)")
    ax.bar([i + width for i in x], fullf, width,
           color="tab:gray", edgecolor="black", label="full structure")
    for i, (l, u, f) in enumerate(zip(lower, upper, fullf)):
        ax.text(i - width, l + 0.02, f"{l:.2f}", ha="center", fontsize=9)
        ax.text(i, u + 0.02, f"{u:.2f}", ha="center", fontsize=9)
        ax.text(i + width, f + 0.02, f"{f:.2f}", ha="center", fontsize=9)
    ax.axhline(0.60, ls=":", c="gray", alpha=0.5, label="half-sphere ref (0.60)")
    ax.axhline(0.80, ls=":", c="darkblue", alpha=0.5, label="cube ref (0.80)")
    ax.set_xticks(x)
    ax.set_xticklabels([s[0] for s in STATES], fontsize=10)
    ax.set_ylabel("PCA flatness (PC3/PC1)", fontsize=11)
    ax.set_title("Flatness evolution across relaxation stages\n"
                 "Halves keep identity through min; SWAP after MD @ 300K",
                 fontsize=11)
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3, axis="y")

    # RIGHT: bbox evolution
    ax = axes[1]
    bx = [s[4] for s in STATES]
    by = [s[5] for s in STATES]
    bz = [s[6] for s in STATES]
    width = 0.27
    ax.bar([i - width for i in x], bx, width,
           color="tab:red", edgecolor="black", label="bbox X")
    ax.bar(x, by, width,
           color="tab:green", edgecolor="black", label="bbox Y")
    ax.bar([i + width for i in x], bz, width,
           color="tab:orange", edgecolor="black", label="bbox Z")
    for i, (bxv, byv, bzv) in enumerate(zip(bx, by, bz)):
        ax.text(i - width, bxv + 0.5, f"{bxv:.1f}", ha="center", fontsize=9)
        ax.text(i, byv + 0.5, f"{byv:.1f}", ha="center", fontsize=9)
        ax.text(i + width, bzv + 0.5, f"{bzv:.1f}", ha="center", fontsize=9)
    ax.set_xticks(x)
    ax.set_xticklabels([s[0] for s in STATES], fontsize=10)
    ax.set_ylabel("bbox extent (nm)", fontsize=11)
    ax.set_title("Bbox evolution — MD expands the structure +32%\n"
                 "Pre: 27.2 nm → Mid: 26.9 nm → Post: 36.0 nm (1.3x)",
                 fontsize=11)
    ax.legend(fontsize=9)
    ax.grid(alpha=0.3, axis="y")

    plt.suptitle("AFK19-T2: chimera_R12_cube_v12 PCA evolution — survives but expands\n"
                 "Min preserves shape identity; 300K MD expands & rearranges (still stable at -0.99/nt)",
                 fontsize=12, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/pca_pre_post_R12_cube_2026-05-20.png")
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
