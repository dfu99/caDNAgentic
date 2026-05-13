#!/usr/bin/env python3
"""Render V13 top-K NN results: validates lesson #111 empirically.

V13 simulates the swap-cut for top-K candidate NN pairs and picks the
one with smallest resulting scaffold max bond.

Two tests:
  1. R9+dodeca: V13 finds a SLIGHTLY better candidate (2.04 vs 2.07).
     The top NN pair (V12's choice) is NOT optimal — K1 with slightly
     larger pair distance gives smaller final scaffold max.
  2. R15+R15: V13's top-8 candidates ALL yield identical scaffold max
     2.061 nm. Emitter-inherent anomaly cannot be avoided by ANY splice
     point — confirms lesson #111.
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


# Top-K results 2026-05-13
R9_DODECA = [
    # (K, pair_nm, scaffold_max_nm)
    (0, 1.903, 2.070),
    (1, 1.931, 2.040),  # WINNER
    (2, 1.963, 2.065),
    (3, 1.997, 2.286),
    (4, 2.040, 2.322),
    (5, 2.044, 2.278),
    (6, 2.058, 2.242),
    (7, 2.065, 2.371),
]
R15_R15 = [
    (0, 0.000, 2.061),
    (1, 0.000, 2.061),
    (2, 0.000, 2.061),
    (3, 0.002, 2.061),
    (4, 0.002, 2.061),
    (5, 0.002, 2.061),
    (6, 0.003, 2.061),
    (7, 0.003, 2.061),
]
R10_DODECA = [
    # (K, pair_nm, scaffold_max_nm)
    (0, 2.251, 2.429),
    (1, 2.255, 2.408),
    (2, 2.302, 2.307),   # WINNER (V13)
    (3, 2.307, 2.484),
    (4, 2.351, 2.474),
    (5, 2.371, 2.550),
    (6, 2.392, 2.673),
    (7, 2.408, 2.706),
    (8, 2.417, 2.444),
    (9, 2.428, 2.502),
    (10, 2.429, 2.711),
    (11, 2.432, 2.498),
]


def main():
    _, axes = plt.subplots(1, 2, figsize=(14, 6))

    # LEFT: R9+dodeca — improvement is real
    ax = axes[0]
    ks = [r[0] for r in R9_DODECA]
    pairs = [r[1] for r in R9_DODECA]
    scafs = [r[2] for r in R9_DODECA]
    ax.scatter(pairs, scafs, c=ks, cmap="viridis", s=200, edgecolor="black",
               zorder=5)
    for k, p, s in R9_DODECA:
        marker = "★" if k == 1 else f"K{k}"
        color = "red" if k == 1 else "black"
        weight = "bold" if k == 1 else "normal"
        ax.annotate(marker, (p, s), xytext=(8, 4),
                    textcoords="offset points", fontsize=10,
                    color=color, fontweight=weight)
    # V12's choice (K=0) and V13's winner (K=1) highlighted
    v12_p, v12_s = R9_DODECA[0][1], R9_DODECA[0][2]
    v13_p, v13_s = R9_DODECA[1][1], R9_DODECA[1][2]
    ax.scatter([v12_p], [v12_s], s=400, color="none", edgecolor="orange", lw=3,
               label=f"V12 choice (K0): scaffold max {v12_s:.2f}")
    ax.scatter([v13_p], [v13_s], s=400, color="none", edgecolor="red", lw=3,
               label=f"V13 WINNER (K1): scaffold max {v13_s:.2f}")
    ax.axhline(2.0, ls="--", c="red", alpha=0.5, label="splicer-clean threshold")
    ax.set_xlabel("candidate NN pair distance (nm)", fontsize=11)
    ax.set_ylabel("resulting scaffold max bond (nm)", fontsize=11)
    ax.set_title("R9 + dodeca: V13 finds BETTER candidate at slightly larger pair\n"
                 "V12 2.07 nm  ->  V13 2.04 nm  (0.03 nm improvement)",
                 fontsize=11)
    ax.legend(fontsize=9)
    ax.grid(alpha=0.3)

    # RIGHT: R15+R15 — no improvement possible
    ax = axes[1]
    ks = [r[0] for r in R15_R15]
    pairs = [r[1] for r in R15_R15]
    scafs = [r[2] for r in R15_R15]
    ax.scatter(pairs, scafs, c=ks, cmap="plasma", s=200, edgecolor="black",
               zorder=5)
    for k, p, s in R15_R15:
        ax.annotate(f"K{k}", (p, s), xytext=(8, 0),
                    textcoords="offset points", fontsize=9)
    ax.axhline(2.0, ls="--", c="red", alpha=0.5, label="splicer-clean threshold")
    ax.axhline(2.061, ls="-", c="purple", lw=2, alpha=0.6,
               label="ALL candidates same: 2.061 nm")
    ax.set_xlabel("candidate NN pair distance (nm)", fontsize=11)
    ax.set_ylabel("resulting scaffold max bond (nm)", fontsize=11)
    ax.set_title("R15 + R15: V13 top-8 ALL give 2.061 nm\n"
                 "Emitter-inherent anomaly — no splice point can avoid it",
                 fontsize=11)
    ax.legend(fontsize=9)
    ax.grid(alpha=0.3)
    ax.set_ylim(2.04, 2.08)

    plt.suptitle("V13 top-K NN-splicer empirical results (AFK11-T2+T3)\n"
                 "R9+dodeca: improves marginally  |  R15+R15: NO improvement — lesson #111 confirmed",
                 fontsize=12, fontweight="bold")
    plt.tight_layout()
    out = Path(__file__).parent.parent.parent / "figures" / "V13_topk_results_2026-05-13.png"
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
