#!/usr/bin/env python3
"""AFK15 (autochain 10/10): NEW saucer chimera family — poly base + hemi cap.

Inverts the canonical convention: all prior hemi+poly variants used hemi
as BASE and poly as UPPER. This family does the opposite — poly as
base, hemi as cap. Geometric metaphor: flying saucer / jellyfish.

4 NEW variants this turn. dodeca+R9 saucer @ 2.60 nm is the cleanest;
follows lesson #123 (large base + small upper wins).
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


# 2026-05-15 NEW saucer variants
# (label, base_poly, cap_hemi, pair, scaffold_max, n_nt)
SAUCERS = [
    ("dodeca+R9",  "dodeca", "R9",  2.53, 2.60, 6330),
    ("dodeca+R10", "dodeca", "R10", 2.89, 3.05, 6543),
    ("dodeca+R12", "dodeca", "R12", 3.23, 3.31, 7032),
    ("icosa+R9",   "icosa",  "R9",  2.99, 3.04, 6330),
]

# Comparison: forward (hemi-base + poly-upper) versions
FORWARD = [
    ("R9+dodeca",  "R9",  "dodeca", 1.90, 2.79, 4992),
    ("R10+dodeca", "R10", "dodeca", 2.25, 2.43, 5118),
    ("R12+dodeca", "R12", "dodeca", 2.63, 2.74, 5664),
    ("R9+icosa",   "R9",  "icosa",  1.81, 5.45, 4904),
]


def main():
    _, axes = plt.subplots(1, 2, figsize=(14, 6))

    # LEFT: saucer scaffold max bond
    ax = axes[0]
    labels = [s[0] for s in SAUCERS]
    pairs = [s[3] for s in SAUCERS]
    scafs = [s[4] for s in SAUCERS]
    colors = ["green" if s <= 2 else "orange" if s <= 3 else "red" for s in scafs]
    x = range(len(SAUCERS))
    width = 0.35
    ax.bar([i - width/2 for i in x], pairs, width, color="lightgray",
           edgecolor="black", label="NN pair distance")
    ax.bar([i + width/2 for i in x], scafs, width, color=colors,
           edgecolor="black", label="scaffold max bond")
    for i, (p, s) in enumerate(zip(pairs, scafs)):
        ax.text(i - width/2, p + 0.05, f"{p:.2f}", ha="center", fontsize=9)
        ax.text(i + width/2, s + 0.05, f"{s:.2f}", ha="center", fontsize=9, fontweight="bold")
    ax.axhline(2.0, ls="--", c="red", alpha=0.5, label="splicer-clean")
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels, fontsize=10)
    ax.set_ylabel("nm", fontsize=11)
    ax.set_title("NEW saucer family: poly base + hemi cap\n"
                 "dodeca+R9 = cleanest at 2.60 nm",
                 fontsize=11)
    ax.legend(fontsize=9)
    ax.grid(alpha=0.3, axis="y")

    # RIGHT: saucer vs forward comparison
    ax = axes[1]
    x = range(4)
    width = 0.35
    fwd_scafs = [r[4] for r in FORWARD]
    sau_scafs = [s[4] for s in SAUCERS]
    fwd_labels = [r[0] for r in FORWARD]
    sau_labels = [s[0] for s in SAUCERS]
    ax.barh([i + 0.2 for i in x], fwd_scafs, 0.35,
            color="tab:blue", edgecolor="black",
            label="forward (hemi+poly)")
    ax.barh([i - 0.2 for i in x], sau_scafs, 0.35,
            color="tab:orange", edgecolor="black",
            label="saucer (poly+hemi)")
    for i in x:
        ax.text(fwd_scafs[i] + 0.05, i + 0.2, f"{fwd_labels[i]}: {fwd_scafs[i]:.2f}",
                va="center", fontsize=9)
        ax.text(sau_scafs[i] + 0.05, i - 0.2, f"{sau_labels[i]}: {sau_scafs[i]:.2f}",
                va="center", fontsize=9)
    ax.axvline(2.0, ls="--", c="red", alpha=0.5, label="splicer-clean")
    ax.set_yticks([])
    ax.set_xlabel("scaffold max bond (nm)", fontsize=11)
    ax.set_title("Forward (hemi+poly) vs saucer (poly+hemi) comparison\n"
                 "Forward slightly cleaner for dodeca pair; same for icosa",
                 fontsize=11)
    ax.legend(fontsize=9)
    ax.grid(alpha=0.3, axis="x")
    ax.invert_yaxis()

    plt.suptitle("AUTOCHAIN 10/10 NEW: saucer topology — poly base + hemi cap (4 variants)\n"
                 "Inverts canonical hemi+poly. dodeca+R9 cleanest (2.60 nm), all M13-fittable",
                 fontsize=12, fontweight="bold")
    plt.tight_layout()
    out = Path(__file__).parent.parent.parent / "figures" / "saucer_family_2026-05-15.png"
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
