#!/usr/bin/env python3
"""AFK14-T7: render WC-sequenced variant comparison.

Shows staple length distributions and total bp accounting for the
2 wet-lab-ready variants: R12+R12 sphere (LEADER) and R9+R9 sphere
(smallest).
"""

import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


ITERS = Path(__file__).parent / "iterations"
VARIANTS = [
    ("chimera_R12_R12_sphere_v12b", "tab:blue"),
    ("chimera_R9_R9_sphere_v12b",   "tab:orange"),
    ("chimera_R10_R10_sphere_v12b", "tab:purple"),
    ("chimera_R9_tetra_v12",        "tab:red"),
    ("chimera_dodeca_dodeca_v12b",  "tab:green"),
    ("chimera_icosa_tetra_v12b",    "tab:brown"),
    ("chimera_J34_J34_barrel_v12b", "darkred"),
    ("chimera_tetra_J34_v12b",      "olive"),
]


def load_staples(csv_path):
    lengths = []
    with open(csv_path) as f:
        r = csv.DictReader(f)
        for row in r:
            lengths.append(int(row["length"]))
    return lengths


def main():
    _, axes = plt.subplots(1, 2, figsize=(13, 5.5))

    # LEFT: staple length histograms
    ax = axes[0]
    for name, color in VARIANTS:
        csv_p = ITERS / name / "staples.csv"
        if not csv_p.exists():
            continue
        lengths = load_staples(csv_p)
        ax.hist(lengths, bins=range(20, 65, 2), alpha=0.6,
                color=color, edgecolor="black",
                label=f"{name}: n={len(lengths)}, median={sorted(lengths)[len(lengths)//2]} nt")
    ax.axvline(32, ls="--", c="green", alpha=0.5, label="autobreak target (32 nt)")
    ax.set_xlabel("staple length (nt)", fontsize=11)
    ax.set_ylabel("count", fontsize=11)
    ax.set_title("Staple length distribution per WC-sequenced variant",
                 fontsize=11)
    ax.legend(fontsize=9)
    ax.grid(alpha=0.3, axis="y")

    # RIGHT: variant summary bars
    ax = axes[1]
    data = []
    for name, color in VARIANTS:
        csv_p = ITERS / name / "staples.csv"
        if not csv_p.exists():
            continue
        lengths = load_staples(csv_p)
        # Read summary
        summary_p = ITERS / name / "wc_summary.txt"
        scaf_nt = 0
        if summary_p.exists():
            with open(summary_p) as f:
                for line in f:
                    if "Scaffold:" in line:
                        # "Scaffold: strand sid=21, 1554 nt..."
                        scaf_nt = int(line.split(",")[1].split()[0])
                        break
        data.append((name, scaf_nt, sum(lengths), len(lengths), color))

    x = list(range(len(data)))
    scaf = [d[1] for d in data]
    stap = [d[2] for d in data]
    n_stap = [d[3] for d in data]
    colors = [d[4] for d in data]

    width = 0.35
    ax.bar([i - width/2 for i in x], scaf, width, color=colors,
           edgecolor="black", alpha=0.8, label="scaffold nt")
    ax.bar([i + width/2 for i in x], stap, width, color=colors,
           edgecolor="black", alpha=0.4, label="total staple bp")
    for i, (name, s, t, n, _) in enumerate(data):
        ax.text(i - width/2, s + 60, f"{s} nt\n(M13 fit)" if s < 7249 else f"{s} nt",
                ha="center", fontsize=9, fontweight="bold")
        ax.text(i + width/2, t + 60, f"{t} bp\n{n} staples",
                ha="center", fontsize=9)
    ax.set_xticks(x)
    ax.set_xticklabels([d[0].replace("chimera_", "").replace("_v12b", "")
                        for d in data], fontsize=10)
    ax.set_ylabel("nucleotides", fontsize=11)
    ax.set_title("Scaffold vs staple budget — both fit M13 (7249 nt) with room",
                 fontsize=11)
    ax.legend(fontsize=9)
    ax.grid(alpha=0.3, axis="y")
    ax.axhline(7249, ls="--", c="red", alpha=0.4, label="M13 cap")

    plt.suptitle("AFK14-T1+T5+T7: WC-complement staple sequencing — 2 wet-lab-ready variants\n"
                 "R12+R12 LEADER (1554 nt scaffold, 37 staples) + R9+R9 smallest (882 nt, 19 staples)",
                 fontsize=12, fontweight="bold")
    plt.tight_layout()
    out = Path(__file__).parent.parent.parent / "figures" / "wc_sequence_summary_2026-05-15.png"
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
