#!/usr/bin/env python3
"""Render: V12b vs v1 — lesson #88-89 retraction figure (autochain 9/10).

The "avoid cube/icosa as upper" + "icosa+icosa is catastrophic" rules
were ARTIFACTS of v1's centroid-distance splice heuristic. Empirical
proof: V12b makes them clean.
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


# 2026-05-13 V12b results vs legacy v1 measurements
RESULTS = [
    # (variant, v12b_scaffold, v1_max_bond, status_v12b)
    ("tetra+tetra",   1.85, 5.10, "CLEAN"),
    ("dodeca+dodeca", 1.69, 6.90, "CLEAN"),
    ("icosa+icosa",   1.69, 20.30, "CLEAN"),
    ("dodeca+tetra",  1.85, 7.71, "CLEAN"),
    ("cube+cube",     2.01, 12.15, "marginal"),
    ("dodeca+cube",   2.59, 15.30, "marginal"),
    ("octa+dodeca",   2.75, 20.89, "marginal"),
    ("octa+icosa",    2.82, None, "marginal"),
    ("dodeca+icosa",  2.18, None, "marginal"),
    ("tetra+octa",    2.12, 4.94, "marginal"),
    ("octa+octa",     2.80, 5.15, "improved"),
    ("octa+cube",     4.01, None, "improved"),
]


def main():
    _, axes = plt.subplots(1, 2, figsize=(15, 6.5))

    # LEFT: full comparison bar chart
    ax = axes[0]
    has_v1 = [r for r in RESULTS if r[2] is not None]
    has_v1.sort(key=lambda r: -r[2])  # by v1 worst first
    variants = [r[0] for r in has_v1]
    v12 = [r[1] for r in has_v1]
    v1 = [r[2] for r in has_v1]
    x = range(len(variants))
    ax.barh([i + 0.2 for i in x], v1, 0.4, color="lightgray", edgecolor="black",
            label="legacy v1")
    ax.barh([i - 0.2 for i in x], v12, 0.4, color="tab:green", edgecolor="black",
            label="V12b scaffold max")
    ax.axvline(2.0, ls="--", c="red", alpha=0.6, label="splicer-clean threshold")
    for i, (v1_, v12_) in enumerate(zip(v1, v12)):
        ax.text(v1_ + 0.3, i + 0.2, f"{v1_:.1f}", va="center", fontsize=8)
        clean = v12_ <= 2.0
        color = "darkgreen" if clean else "orange"
        marker = " (CLEAN)" if clean else ""
        ax.text(v12_ + 0.3, i - 0.2, f"{v12_:.2f} ({v1_/v12_:.1f}x){marker}",
                va="center", fontsize=8, color=color, fontweight="bold")
    ax.set_yticks(list(x))
    ax.set_yticklabels(variants, fontsize=10)
    ax.set_xlabel("max bond / scaffold max bond (nm)", fontsize=11)
    ax.set_title("V12b vs legacy v1 — 9 pure-poly variants compared\n"
                 "icosa+icosa: 20.3 → 1.69 nm = 12x (lesson #89 RETRACTED)",
                 fontsize=11)
    ax.legend(fontsize=9)
    ax.grid(alpha=0.3, axis="x")
    ax.invert_yaxis()

    # RIGHT: speedup distribution
    ax = axes[1]
    speedups = [r[2] / r[1] for r in RESULTS if r[2] is not None]
    speedup_labels = [r[0] for r in RESULTS if r[2] is not None]
    sorted_pairs = sorted(zip(speedups, speedup_labels), reverse=True)
    speedups_sorted = [s for s, _ in sorted_pairs]
    labels_sorted = [l for _, l in sorted_pairs]
    colors = ["darkgreen" if s >= 4 else "tab:green" if s >= 2 else "tab:orange"
              for s in speedups_sorted]
    ax.barh(range(len(speedups_sorted)), speedups_sorted, color=colors,
            edgecolor="black")
    for i, (s, l) in enumerate(zip(speedups_sorted, labels_sorted)):
        ax.text(s + 0.2, i, f"{l}: {s:.1f}x",
                va="center", fontsize=9)
    ax.set_yticks(range(len(labels_sorted)))
    ax.set_yticklabels([])
    ax.set_xlabel("V12b speedup vs legacy v1 (v1_max / v12b_scaffold)", fontsize=11)
    ax.set_title("V12b speedup distribution — all 9 cases improved\n"
                 "median 4.1x, max 12.0x (icosa_icosa)",
                 fontsize=11)
    ax.axvline(3, ls="--", c="green", alpha=0.5, label=">3x cases (most)")
    ax.legend(fontsize=9)
    ax.grid(alpha=0.3, axis="x")
    ax.invert_yaxis()

    plt.suptitle("AUTOCHAIN 9/10: V12b retracts lessons #88-89 — pure-poly chimera era reopened\n"
                 "3 NEW SCAFFOLD-CLEAN: tetra+tetra, dodeca+dodeca, icosa+icosa @ ≤1.85 nm",
                 fontsize=12, fontweight="bold")
    plt.tight_layout()
    out = Path(__file__).parent.parent.parent / "figures" / "v12b_v1_retraction_2026-05-13.png"
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
