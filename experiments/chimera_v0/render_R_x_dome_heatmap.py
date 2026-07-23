"""Heatmap (max bond) x (hemi R) x (dome shape) -- splicer-quality landscape.

Cross-cutting visualization synthesizing lessons #71-#76:
- #71: splicer accountability (boundary vs internal anomalous bonds)
- #72: R + octa + v4 linear scaling
- #73: fragment-symmetry rule
- #74: fragment-uniformity refinement
- #75: only UPPER cap matters
- #76: z-min has ±1 nm tolerance window

The heatmap shows where in the (R, dome) parameter space the splicer
produces clean output. Empty cells indicate combinations not yet tested.
"""

from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

OXDNA_NM = 0.8518
ITER = Path("experiments/chimera_v0/iterations")


def load_top(p):
    with open(p) as f:
        f.readline()
        return [[int(v[0]), v[1], int(v[2]), int(v[3])]
                for v in (l.strip().split() for l in f) if len(v) >= 4]


def load_pos(p):
    pos = []
    with open(p) as f:
        for i, l in enumerate(f):
            if i < 3:
                continue
            v = l.strip().split()
            if len(v) >= 3:
                pos.append([float(v[0]), float(v[1]), float(v[2])])
    return np.array(pos) * OXDNA_NM


def max_bond(d):
    rows = load_top(d / "chimera.top")
    pos = load_pos(d / "chimera.conf")
    bonds = []
    for i, r in enumerate(rows):
        if r[3] != -1:
            bonds.append(float(np.linalg.norm(pos[i] - pos[r[3]])))
    return max(bonds) if bonds else float("nan")


def main():
    # Map (R, dome, splicer) -> variant directory
    cells_v1 = {
        # (R, dome): variant_dir
        (15, "tetra"):  "chimera_R15_tetra",
        (15, "J34"):    "chimera_R15",
        (18, "J34"):    "chimera_R18",
        (20, "tetra"):  "chimera_tetra",
        (20, "octa"):   "chimera_octa_dome",
        (20, "cube"):   "chimera_cube_dome",
        (20, "icosa"):  "chimera_icosa",
        (20, "dodeca"): "chimera_dodeca_dome",
        (20, "J34"):    "chimera_spliced",
        (22, "J34"):    "chimera_R22",
        (25, "J34"):    "chimera_R25",
    }
    cells_v4 = {
        (15, "octa"):   "chimera_R15_octa_v4",
        (15, "cube"):   "chimera_R15_cube_v4",
        (15, "dodeca"): "chimera_R15_dodeca_v4",
        (15, "J34"):    "chimera_v4_R15",
        (18, "octa"):   "chimera_R18_octa_v4",
        (18, "dodeca"): "chimera_R18_dodeca_v4",
        (18, "J34"):    "chimera_v4_R18",
        (20, "tetra"):  "chimera_v4_tetra",
        (20, "octa"):   "chimera_v4_octa",
        (20, "J34"):    "chimera_v4_upper",
        (22, "cube"):   "chimera_R22_cube_v4",
        (22, "J34"):    "chimera_v4_R22",
        (25, "octa"):   "chimera_R25_octa_v4",
        (25, "J34"):    "chimera_v4_R25",
    }

    R_vals = [15, 18, 20, 22, 25]
    dome_vals = ["tetra", "octa", "cube", "icosa", "dodeca", "J34"]

    grid_v1 = np.full((len(R_vals), len(dome_vals)), np.nan)
    grid_v4 = np.full((len(R_vals), len(dome_vals)), np.nan)

    for (R, dome), name in cells_v1.items():
        d = ITER / name
        if (d / "chimera.top").exists():
            grid_v1[R_vals.index(R), dome_vals.index(dome)] = max_bond(d)
    for (R, dome), name in cells_v4.items():
        d = ITER / name
        if (d / "chimera.top").exists():
            grid_v4[R_vals.index(R), dome_vals.index(dome)] = max_bond(d)

    print("v1 splicer grid (max bond, nm):")
    for i, R in enumerate(R_vals):
        print(f"  R={R}: " + " ".join(f"{grid_v1[i,j]:6.2f}" if not np.isnan(grid_v1[i,j]) else "    -- " for j in range(len(dome_vals))))
    print("v4 splicer grid (max bond, nm):")
    for i, R in enumerate(R_vals):
        print(f"  R={R}: " + " ".join(f"{grid_v4[i,j]:6.2f}" if not np.isnan(grid_v4[i,j]) else "    -- " for j in range(len(dome_vals))))

    # Plot side-by-side heatmaps + v4-v1 difference
    fig, axes = plt.subplots(1, 3, figsize=(20, 7))

    vmin, vmax = 4.0, 38.0
    cmap = plt.get_cmap("RdYlGn_r")

    for ax, grid, title in [
        (axes[0], grid_v1, "v1 splicer (centroid)"),
        (axes[1], grid_v4, "v4 splicer (pair-aware)"),
    ]:
        im = ax.imshow(grid, cmap=cmap, vmin=vmin, vmax=vmax, aspect="auto")
        ax.set_xticks(range(len(dome_vals))); ax.set_xticklabels(dome_vals, fontsize=10)
        ax.set_yticks(range(len(R_vals))); ax.set_yticklabels([f"R={R}" for R in R_vals], fontsize=10)
        ax.set_xlabel("dome shape", fontsize=11)
        ax.set_ylabel("hemi radius", fontsize=11)
        ax.set_title(f"{title}\nmax backbone bond (nm)", fontsize=11, fontweight="bold")
        # Annotate cells
        for i in range(len(R_vals)):
            for j in range(len(dome_vals)):
                v = grid[i, j]
                if not np.isnan(v):
                    color = "white" if v > 18 else "black"
                    ax.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=10, color=color)
                else:
                    ax.text(j, i, "—", ha="center", va="center", fontsize=12, color="grey")
        plt.colorbar(im, ax=ax, label="max bond (nm)")

    # Panel 3: v4 - v1 difference (where v4 wins, where it loses)
    diff = grid_v4 - grid_v1
    ax = axes[2]
    im = ax.imshow(diff, cmap="RdBu", vmin=-15, vmax=15, aspect="auto")
    ax.set_xticks(range(len(dome_vals))); ax.set_xticklabels(dome_vals, fontsize=10)
    ax.set_yticks(range(len(R_vals))); ax.set_yticklabels([f"R={R}" for R in R_vals], fontsize=10)
    ax.set_xlabel("dome shape", fontsize=11); ax.set_ylabel("hemi radius", fontsize=11)
    ax.set_title("v4 minus v1 difference\n(blue=v4 better, red=v1 better)",
                 fontsize=11, fontweight="bold")
    for i in range(len(R_vals)):
        for j in range(len(dome_vals)):
            v = diff[i, j]
            if not np.isnan(v):
                ax.text(j, i, f"{v:+.1f}", ha="center", va="center", fontsize=9,
                        color="white" if abs(v) > 10 else "black")
            else:
                ax.text(j, i, "—", ha="center", va="center", fontsize=12, color="grey")
    plt.colorbar(im, ax=ax, label="v4 - v1 (nm)")

    plt.suptitle("AFK4-T7: Splicer-quality landscape across (hemi R) x (dome shape)\n"
                 "BREAKTHROUGH zone: R<=18 + octa + v4 (max bond ~5 nm)",
                 fontsize=14, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/R_x_dome_heatmap_2026-05-12.png")
    out.parent.mkdir(exist_ok=True)
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
