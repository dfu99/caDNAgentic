"""V10 splicer-rule evidence figure -- all v1 vs v4 paired comparisons.

Single figure showing every v1 vs v4 paired comparison measured in
this session. Validates V10 rule (HEMI+OCTA-only v4) against data.

Layout:
  Panel 1: HEMI base + various uppers, v1 vs v4
  Panel 2: POLY base + various uppers, v1 vs v4
  Panel 3: V10 rule decision tree
  Panel 4: Library leaderboard (top 12 cleanest)
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def main():
    fig = plt.figure(figsize=(20, 12))

    # Panel 1: HEMI base + upper, v1 vs v4 comparison
    ax1 = fig.add_subplot(2, 2, 1)
    upper_names = ["octa", "tetra", "J34", "cube", "dodeca", "icosa"]
    v1_bonds = [12.84, 7.70, 7.67, 8.39, 9.40, 11.68]
    v4_bonds = [6.95, 18.77, 34.34, 17.27, 16.76, 24.11]
    x = np.arange(len(upper_names))
    w = 0.35
    bars1 = ax1.bar(x - w/2, v1_bonds, w, color="green", alpha=0.85, label="v1", edgecolor="black")
    bars2 = ax1.bar(x + w/2, v4_bonds, w, color="red", alpha=0.85, label="v4", edgecolor="black")
    for b, v in zip(bars1, v1_bonds):
        ax1.text(b.get_x() + b.get_width() / 2, v + 0.5, f"{v:.1f}", ha="center", fontsize=8)
    for b, v in zip(bars2, v4_bonds):
        ax1.text(b.get_x() + b.get_width() / 2, v + 0.5, f"{v:.1f}", ha="center", fontsize=8)
    # Annotate winners
    for i, (v1, v4) in enumerate(zip(v1_bonds, v4_bonds)):
        winner = "v4" if v4 < v1 else "v1"
        diff = abs(v1 - v4)
        ax1.text(i, max(v1, v4) + 2, f"{winner} wins\n-{diff:.1f}",
                 ha="center", fontsize=9, fontweight="bold",
                 color="green" if winner == "v1" else "red")
    ax1.axhline(0.4, color="black", linestyle="--", alpha=0.5)
    ax1.set_xticks(x); ax1.set_xticklabels(upper_names, fontsize=10)
    ax1.set_xlabel("upper cap"); ax1.set_ylabel("max backbone bond (nm)")
    ax1.set_title("HEMI base × upper × {v1, v4}\nONLY HEMI+OCTA benefits from v4 (1/6)",
                  fontsize=12, fontweight="bold")
    ax1.legend(fontsize=10); ax1.grid(axis="y", alpha=0.3)
    ax1.set_ylim(0, 40)

    # Panel 2: POLY base + upper, v1 vs v4 comparison
    ax2 = fig.add_subplot(2, 2, 2)
    poly_cases = ["octa+octa", "dodeca+dodeca", "octa+dodeca"]
    v1_poly = [5.15, 6.90, 8.73]
    v4_poly = [6.28, 15.58, 20.89]
    x = np.arange(len(poly_cases))
    bars1 = ax2.bar(x - w/2, v1_poly, w, color="green", alpha=0.85, label="v1", edgecolor="black")
    bars2 = ax2.bar(x + w/2, v4_poly, w, color="red", alpha=0.85, label="v4", edgecolor="black")
    for b, v in zip(bars1, v1_poly):
        ax2.text(b.get_x() + b.get_width() / 2, v + 0.4, f"{v:.1f}", ha="center", fontsize=9)
    for b, v in zip(bars2, v4_poly):
        ax2.text(b.get_x() + b.get_width() / 2, v + 0.4, f"{v:.1f}", ha="center", fontsize=9)
    for i, (v1, v4) in enumerate(zip(v1_poly, v4_poly)):
        ax2.text(i, max(v1, v4) + 1.2, f"v1 wins\n-{v4-v1:.1f}",
                 ha="center", fontsize=10, fontweight="bold", color="green")
    ax2.axhline(0.4, color="black", linestyle="--", alpha=0.5)
    ax2.set_xticks(x); ax2.set_xticklabels(poly_cases, fontsize=10)
    ax2.set_xlabel("poly base + upper"); ax2.set_ylabel("max backbone bond (nm)")
    ax2.set_title("POLY base × upper × {v1, v4}\nALL 3 cases v1 wins (V9/V10 rule)",
                  fontsize=12, fontweight="bold")
    ax2.legend(fontsize=10); ax2.grid(axis="y", alpha=0.3)
    ax2.set_ylim(0, 24)

    # Panel 3: V10 decision tree
    ax3 = fig.add_subplot(2, 2, 3)
    ax3.axis("off")
    tree = (
        "V10 SPLICER-CHOICE RULE (production):\n\n"
        "   ┌─ base.kind == HEMI?\n"
        "   │   ├─ upper.name == 'octa'?\n"
        "   │   │   └─ YES  →  v4 (lesson #77, 6.95 vs 12.84 nm at R=20)\n"
        "   │   └─ ELSE     →  v1 (lessons #88-#90)\n"
        "   └─ base.kind == POLY  →  v1 (lesson #92)\n\n"
        "EVIDENCE BASE:\n"
        "  HEMI cases: 6/6 confirmed (only octa wins for v4)\n"
        "  POLY cases: 3/3 confirmed (v1 always wins)\n\n"
        "PRODUCTION FILE:\n"
        "  experiments/chimera_v0/splice_chimera_v10.py\n\n"
        "Splicer-iteration history:\n"
        "  v1   centroid (legacy)\n"
        "  v4   pair-aware (added 2026-05-04)\n"
        "  V5   autopicker by avg-staple-length (DEPRECATED, picks v4 too liberally)\n"
        "  V6   + symmetry-mismatch warning\n"
        "  V7   + alternative-base ranking\n"
        "  V8   + upper-cap-name lookup\n"
        "  V9   + HEMI vs POLY base detection\n"
        "  V10  + drop tetra clause (HEMI+OCTA only)  ← PRODUCTION"
    )
    ax3.text(0.0, 0.95, tree, fontsize=10, family="monospace", va="top",
             bbox=dict(boxstyle="round", fc="lightyellow", alpha=0.9, pad=1))
    ax3.set_title("V10 decision tree + evidence summary", fontsize=12, fontweight="bold")

    # Panel 4: Top 12 cleanest variants
    ax4 = fig.add_subplot(2, 2, 4)
    leaderboard = [
        ("R15", 4.77, "no-splice baseline"),
        ("R15_octa_v4", 4.94, "BREAKTHROUGH"),
        ("tetra_octa", 4.94, "LEADER pure-poly"),
        ("tetra_tetra", 5.10, "SMALLEST"),
        ("octa_octa", 5.15, ""),
        ("R18_octa_v4", 5.37, ""),
        ("tetra_icosa", 5.45, ""),
        ("cube_icosa", 5.45, ""),
        ("octa_icosa", 5.69, ""),
        ("icosa_octa", 5.88, ""),
        ("dodeca_octa", 6.05, "largest M13 fit"),
        ("cube_octa", 6.08, ""),
    ]
    names = [l[0] for l in leaderboard]
    bonds = [l[1] for l in leaderboard]
    notes = [l[2] for l in leaderboard]
    y = np.arange(len(leaderboard))
    cols = ["tab:blue" if "R" in n and "octa" not in n and "tetra" not in n else
            "red" if n in ("R15_octa_v4", "tetra_octa") else "magenta"
            for n in names]
    ax4.barh(y, bonds, color=cols, alpha=0.85, edgecolor="black")
    for i, (n, b, note) in enumerate(zip(names, bonds, notes)):
        suffix = f"  ({note})" if note else ""
        ax4.text(b + 0.05, i, f"{b:.2f} nm{suffix}", va="center", fontsize=9)
    ax4.set_yticks(y); ax4.set_yticklabels(names, fontsize=10)
    ax4.invert_yaxis()
    ax4.set_xlabel("max backbone bond (nm)")
    ax4.set_title("Top-12 cleanest variants (lower = better routing)",
                  fontsize=12, fontweight="bold")
    ax4.axvline(0.4, color="black", linestyle="--", alpha=0.5, label="canonical 0.4 nm")
    ax4.set_xlim(0, 7.5)
    ax4.legend(fontsize=9); ax4.grid(axis="x", alpha=0.3)

    plt.suptitle("V10 splicer evidence base -- complete v1 vs v4 paired comparisons (2026-05-12)\n"
                 "73 variants, lessons #71-#94, V10 = HEMI+OCTA-only v4 production rule",
                 fontsize=14, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/v10_evidence_2026-05-12.png")
    out.parent.mkdir(exist_ok=True)
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
