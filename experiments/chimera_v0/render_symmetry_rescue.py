#!/usr/bin/env python3
"""V16b symmetry-breaking rescues matched-R hemi+hemi failures (AFK20-T2)."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


# (variant, original_status, after_symmetry_break_energy)
RESULTS = [
    ("R9+R9 sphere",   "SEGFAULT",  -0.880),
    ("R10+R10 sphere", "+inf",       None),  # not tested
    ("R12+R12 sphere", "+inf",      -0.919),
]


def main():
    _, ax = plt.subplots(figsize=(12, 6))
    labels = [r[0] for r in RESULTS]
    rescued = [r[2] if r[2] is not None else None for r in RESULTS]
    y = list(range(len(RESULTS)))

    # FAIL bars (left side, negative — show as "fail" zone)
    for i in y:
        ax.barh(i - 0.2, -1.5, 0.35, color="darkred", alpha=0.4,
                hatch="//", edgecolor="black")
        ax.text(-1.45, i - 0.2, f"original: {RESULTS[i][1]}",
                va="center", fontsize=10, color="white", fontweight="bold")

    # Rescue bars (with V16b)
    for i, r in enumerate(rescued):
        if r is None:
            ax.text(0.05, i + 0.2, "(not retested)", va="center",
                    fontsize=9, color="gray")
            continue
        ax.barh(i + 0.2, r, 0.35, color="tab:green", edgecolor="black")
        ax.text(r - 0.05, i + 0.2, f"V16b RESCUED: {r:.3f}",
                va="center", ha="right", fontsize=10, color="white",
                fontweight="bold")

    ax.axvline(-1.0, ls="--", c="gray", alpha=0.5, label="canonical dsDNA = -1/nt")
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=11)
    ax.set_xlabel("oxDNA final energy per nt", fontsize=11)
    ax.set_title("AFK20-T2: V16b symmetry-breaking rescues matched-R hemi+hemi spheres\n"
                 "0.1 nm RMS random offset → oxDNA convergence",
                 fontsize=11, fontweight="bold")
    ax.legend(fontsize=10)
    ax.set_xlim(-1.6, 0.2)
    ax.invert_yaxis()
    ax.grid(alpha=0.3, axis="x")
    plt.tight_layout()
    out = Path("figures/symmetry_rescue_2026-05-20.png")
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
