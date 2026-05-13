#!/usr/bin/env python3
"""V13 polish on R10+dodeca (AFK12-T2).

The OTHER marginal V12b variant beside R9_dodeca. V13 with --top-k 12
explored 12 candidate NN pairs:
  V12 (K0): scaffold max 2.43 nm (1 anomaly)
  V13 (K2): scaffold max 2.31 nm (2 anomalies)
  Improvement: 0.12 nm

K2 was chosen despite a larger pair distance (2.30 vs 2.25 nm) because
the resulting scaffold bond was smaller. Confirms V13's value proposition.
Still doesn't reach < 2 nm — the pair distance floor (2.25 nm) prevents
scaffold-clean. R10 hemi is OUTSIDE dodeca's inscribed-polygon radius,
so even the best NN cross-pair is geometrically constrained.
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


R10_DODECA = [
    # (K, pair_nm, scaffold_max_nm)
    (0, 2.251, 2.429),
    (1, 2.255, 2.408),
    (2, 2.302, 2.307),   # WINNER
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
    _, ax = plt.subplots(figsize=(10, 6.5))

    ks = [r[0] for r in R10_DODECA]
    pairs = [r[1] for r in R10_DODECA]
    scafs = [r[2] for r in R10_DODECA]
    colors = ["red" if k == 2 else "tab:blue" if k == 0 else "lightgray"
              for k in ks]
    sizes = [300 if k in (0, 2) else 100 for k in ks]
    ax.scatter(pairs, scafs, c=colors, s=sizes, edgecolor="black", zorder=5)
    for k, p, s in R10_DODECA:
        if k in (0, 2):
            label = f"V12 K{k}" if k == 0 else f"V13 WIN K{k}"
            color = "tab:blue" if k == 0 else "red"
            ax.annotate(label, (p, s), xytext=(10, 5),
                        textcoords="offset points",
                        fontsize=10, color=color, fontweight="bold")
        else:
            ax.annotate(f"K{k}", (p, s), xytext=(6, 3),
                        textcoords="offset points", fontsize=8)
    ax.axhline(2.0, ls="--", c="red", alpha=0.5, label="splicer-clean threshold")
    ax.axhline(2.43, ls=":", c="tab:blue", alpha=0.4,
               label=f"V12 result (2.43 nm)")
    ax.axhline(2.31, ls=":", c="red", alpha=0.4,
               label=f"V13 result (2.31 nm)")
    # Annotate improvement arrow
    ax.annotate("", xy=(2.30, 2.32), xytext=(2.25, 2.43),
                arrowprops=dict(arrowstyle="->", color="purple", lw=2))
    ax.text(2.31, 2.39, "V13 polish:\n-0.12 nm",
            fontsize=10, color="purple", fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.3", facecolor="lightyellow",
                      edgecolor="purple"))
    ax.set_xlabel("candidate NN pair distance (nm)", fontsize=11)
    ax.set_ylabel("resulting scaffold max bond (nm)", fontsize=11)
    ax.set_title("AFK12-T2: V13 polish on chimera_R10_dodeca (top-12 NN search)\n"
                 "V12 (K0) -> V13 (K2): scaffold max 2.43 -> 2.31 nm",
                 fontsize=11)
    ax.legend(fontsize=9, loc="upper left")
    ax.grid(alpha=0.3)
    ax.set_ylim(2.25, 2.78)
    ax.set_xlim(2.20, 2.45)

    plt.suptitle("V13 polish is consistent — picks slightly LARGER pair distance\n"
                 "for smaller final scaffold bond. R10+dodeca confirms lesson #112.",
                 fontsize=12, fontweight="bold")
    plt.tight_layout()
    out = Path(__file__).parent.parent.parent / "figures" / "V13_R10_dodeca_polish_2026-05-13.png"
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
