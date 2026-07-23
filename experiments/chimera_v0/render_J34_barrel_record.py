#!/usr/bin/env python3
"""J34+J34 BARREL — NEW LIBRARY SCAFFOLD RECORD at 1.65 nm.

5 NEW pure-poly+J34 variants. The J34+J34 barrel ties two pentagonal
orthobirotundas equator-to-equator. With identical inner-ring scaffold
geometry, the V12b NN-pair search finds a pair at 1.45 nm (best in
library), giving scaffold max 1.65 nm — beating R12+R12 sphere (1.69).

Caveat: 14760 nt needs >2x M13 scaffold (custom or concatenated p8064).
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


# (variant, pair, scaffold_max, staple_max, n_nt, status)
RESULTS = [
    ("J34+J34 barrel", 1.45, 1.65, 4.77, 14760, "NEW RECORD"),
    ("tetra+J34",      1.87, 1.92, 4.77,  7356, "NEW clean"),
    ("octa+J34",       1.87, 2.68, 4.94,  8472, "marginal"),
    ("icosa+J34",      1.58, 2.70, 5.45, 11820, "marginal"),
    ("cube+J34",       2.73, 2.77, 4.77,  8472, "marginal"),
]


def main():
    _, axes = plt.subplots(1, 2, figsize=(14, 6))

    # LEFT: bar chart of variants
    ax = axes[0]
    labels = [r[0] for r in RESULTS]
    pairs = [r[1] for r in RESULTS]
    scafs = [r[2] for r in RESULTS]
    statuses = [r[5] for r in RESULTS]
    x = range(len(RESULTS))
    width = 0.35
    colors = ["red" if "RECORD" in s else "green" if "clean" in s else "orange"
              for s in statuses]
    ax.bar([i - width/2 for i in x], pairs, width, color="lightgray",
           edgecolor="black", label="NN pair distance")
    ax.bar([i + width/2 for i in x], scafs, width, color=colors,
           edgecolor="black", label="scaffold max bond")
    for i, (p, s) in enumerate(zip(pairs, scafs)):
        ax.text(i - width/2, p + 0.05, f"{p:.2f}", ha="center", fontsize=9)
        ax.text(i + width/2, s + 0.05, f"{s:.2f}", ha="center", fontsize=9,
                fontweight="bold")
    ax.axhline(2.0, ls="--", c="red", alpha=0.5, label="splicer-clean")
    ax.axhline(1.69, ls=":", c="purple", alpha=0.6, label="prior leader 1.69 nm")
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels, fontsize=10, rotation=10)
    ax.set_ylabel("nm", fontsize=11)
    ax.set_title("NEW poly+J34 family — J34+J34 barrel breaks prior leader\n"
                 "1.65 nm scaffold < 1.69 (prior)",
                 fontsize=11)
    ax.legend(fontsize=9)
    ax.grid(alpha=0.3, axis="y")

    # RIGHT: leader progression highlight
    ax = axes[1]
    LEADERS = [
        ("chimera_spliced (legacy)", 7.67, "May 5"),
        ("R10_tetra (#98)",          2.00, "May 13"),
        ("R12_R12_sphere (#110)",    1.69, "May 13"),
        ("dodeca_dodeca (#116)",     1.69, "May 13"),
        ("icosa_icosa (#116)",       1.69, "May 13"),
        ("J34+J34 barrel (NEW)",     1.65, "May 15"),
    ]
    y = list(range(len(LEADERS)))
    ys = [L[1] for L in LEADERS]
    colors_lead = ["lightgray"] * (len(LEADERS) - 1) + ["red"]
    ax.barh(y, ys, color=colors_lead, edgecolor="black")
    for i, (lbl, bond, date) in enumerate(LEADERS):
        ax.text(bond + 0.1, i, f"{lbl}: {bond:.2f} nm ({date})",
                va="center", fontsize=9)
    ax.axvline(2.0, ls="--", c="red", alpha=0.4)
    ax.set_xlabel("scaffold max bond (nm)", fontsize=11)
    ax.set_yticks([])
    ax.set_title("Leader progression: J34+J34 barrel = NEW RECORD 1.65 nm\n"
                 "4.7x improvement over May 5 baseline (chimera_spliced 7.67)",
                 fontsize=11)
    ax.invert_yaxis()
    ax.grid(alpha=0.3, axis="x")
    ax.set_xlim(0, 9.5)

    plt.suptitle("NEW J34+J34 BARREL: 1.65 nm = NEW LIBRARY SCAFFOLD RECORD (autochain 11)\n"
                 "Two pentagonal orthobirotundas spliced equator-to-equator; 14760 nt (custom scaffold needed)",
                 fontsize=12, fontweight="bold")
    plt.tight_layout()
    out = Path(__file__).parent.parent.parent / "figures" / "J34_barrel_record_2026-05-15.png"
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
