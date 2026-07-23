"""Cumulative session-summary figure: chimera lessons #71-#86 (2026-05-12).

Captures the splicer-iteration discoveries from a full unattended session
that grew the library 45 -> 69 variants and produced 16 lessons.

4 panels:
  1. Top-15 cleanest variants (max bond leaderboard)
  2. Splicer-choice rule (lesson #77/#79): v4 for octa upper, v1 for J34
  3. Bases-with-octa-upper ranking (lesson #75/#78): face geometry matters
  4. Non-monotonic mismatch curve (lesson #85/#86): 3-regime behavior

Synthesizes all session findings into a single figure suitable for
Slack/PR-deck handoff to the project lead.
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def main():
    fig = plt.figure(figsize=(20, 12))

    # Panel 1: Top-15 cleanest variants leaderboard
    ax1 = fig.add_subplot(2, 2, 1)
    leaderboard = [
        ("R15 (no splice baseline)", 4.77, "no splice", "tab:blue"),
        ("R15_octa_v4 (BREAKTHROUGH)", 4.94, "v4 splice", "red"),
        ("tetra_octa (LEADER pure-poly)", 4.94, "v1 pure-poly", "magenta"),
        ("tetra_tetra (SMALLEST)", 5.10, "v1 pure-poly", "magenta"),
        ("octa_octa", 5.15, "v1 pure-poly", "magenta"),
        ("R18_octa_v4", 5.37, "v4 splice", "tab:olive"),
        ("tetra_icosa", 5.45, "v1 pure-poly", "magenta"),
        ("cube_icosa", 5.45, "v1 pure-poly", "magenta"),
        ("octa_icosa", 5.70, "v1 pure-poly", "magenta"),
        ("icosa_octa", 5.88, "v1 pure-poly", "magenta"),
        ("dodeca_octa", 6.05, "v1 pure-poly", "magenta"),
        ("cube_octa", 6.08, "v1 pure-poly", "magenta"),
        ("R18 (R-sweep)", 6.30, "no splice", "tab:blue"),
        ("dodeca_dodeca", 6.90, "v1 pure-poly", "magenta"),
        ("v4_octa (R20+octa)", 6.95, "v4 splice", "tab:olive"),
    ]
    names = [l[0] for l in leaderboard]
    bonds = [l[1] for l in leaderboard]
    cols = [l[3] for l in leaderboard]
    y = np.arange(len(leaderboard))
    ax1.barh(y, bonds, color=cols, alpha=0.85, edgecolor="black", linewidth=0.5)
    for i, (n, mb, t, c) in enumerate(leaderboard):
        ax1.text(mb + 0.05, i, f"{mb:.2f} nm  ({t})", va="center", fontsize=8)
    ax1.set_yticks(y); ax1.set_yticklabels(names, fontsize=9)
    ax1.invert_yaxis()
    ax1.set_xlabel("max backbone bond (nm)")
    ax1.set_title("Top 15 cleanest chimera variants (lower = better routing)\n"
                  "BREAKTHROUGH = R15_octa_v4 (4.94 nm w/ splice ≈ R15 4.77 nm w/o)",
                  fontsize=11, fontweight="bold")
    ax1.axvline(0.4, color="black", linestyle="--", alpha=0.5, label="canonical 0.4 nm")
    ax1.set_xlim(0, 8)
    ax1.legend(loc="lower right", fontsize=9); ax1.grid(axis="x", alpha=0.3)

    # Panel 2: Splicer-choice rule (lessons #77, #79)
    ax2 = fig.add_subplot(2, 2, 2)
    upper_caps = ["octa", "cube", "dodeca", "tetra", "icosa", "J34"]
    avg_staples = [49.0, 58.8, 58.8, 58.8, 54.4, 38.0]
    picks = ["v4"] * 5 + ["v1"]
    bars = ax2.bar(upper_caps, avg_staples, color=["tab:olive"] * 5 + ["red"], alpha=0.85, edgecolor="black")
    for b, s, p in zip(bars, avg_staples, picks):
        ax2.text(b.get_x() + b.get_width() / 2, s + 1, f"{s:.1f}\n→ {p}",
                 ha="center", fontsize=10, fontweight="bold")
    ax2.axhline(45, color="red", linestyle="--", alpha=0.7, label="V5 threshold (45 nt)")
    ax2.set_ylabel("avg upper-cap staple length (nt)")
    ax2.set_title("Splicer-choice rule (lesson #79): avg-staple-length\n"
                  "< 45 nt → rotunda → v1; >= 45 nt → platonic → v4",
                  fontsize=11, fontweight="bold")
    ax2.legend(fontsize=9); ax2.grid(axis="y", alpha=0.3)
    ax2.set_ylim(0, 70)

    # Panel 3: Bases-with-octa-upper ranking (lessons #75, #78)
    ax3 = fig.add_subplot(2, 2, 3)
    bases = ["tetra", "octa", "icosa", "dodeca", "cube"]
    base_max_bonds = [4.94, 5.15, 5.88, 6.05, 6.08]
    face_shapes = ["tri (3)", "tri (3)", "tri (3)", "pent (5)", "sq (4)"]
    colors = ["magenta", "tab:olive", "tab:cyan", "darkgoldenrod", "tab:brown"]
    bars = ax3.bar(bases, base_max_bonds, color=colors, alpha=0.85, edgecolor="black")
    for b, mb, fs in zip(bars, base_max_bonds, face_shapes):
        ax3.text(b.get_x() + b.get_width() / 2, mb + 0.05,
                 f"{mb:.2f}\n{fs}", ha="center", fontsize=9)
    ax3.axhline(0.4, color="black", linestyle="--", alpha=0.5, label="canonical")
    ax3.set_ylabel("max backbone bond (nm)")
    ax3.set_title("Bases × octa-upper (lessons #75, #78):\n"
                  "TRIANGULAR faces win; SQUARE worst (asymmetric splice landing)",
                  fontsize=11, fontweight="bold")
    ax3.legend(fontsize=9); ax3.grid(axis="y", alpha=0.3)
    ax3.set_ylim(0, 7)

    # Panel 4: Non-monotonic mismatch curve (lessons #85, #86)
    ax4 = fig.add_subplot(2, 2, 4)
    slacks = [1, 3, 5, 9, 17, 16]  # last point is dodeca+cube which fails
    max_bonds = [5.10, 11.35, 12.62, 11.14, 7.71, 15.30]
    base_names = ["tetra", "octa", "cube", "icosa", "dodeca", "dodeca"]
    upper_fragments = [3, 3, 3, 3, 3, 4]  # last is cube upper (4 frag)
    colors = ["green", "tab:olive", "tab:brown", "tab:cyan", "darkgoldenrod", "tab:brown"]
    markers = ["s", "o", "o", "o", "o", "x"]  # x for failed regime C

    for s, mb, b, frag, c, m in zip(slacks, max_bonds, base_names, upper_fragments, colors, markers):
        label = f"{b}+{frag}-frag"
        ax4.scatter(s, mb, s=300, c=c, alpha=0.85, edgecolor="black", linewidth=1.5,
                    marker=m, label=label)
        ax4.annotate(f"  {b}\n  {mb:.2f}", (s, mb), fontsize=8)

    # Highlight the 3 regimes
    ax4.axvspan(0, 2, alpha=0.15, color="green", label="A: matched (best)")
    ax4.axvspan(2, 11, alpha=0.15, color="red", label="B: mid-slack (worst)")
    ax4.axvspan(11, 20, alpha=0.15, color="tab:olive", label="C: high-slack (recovers if K<=face_v-1)")
    ax4.set_xlabel("vertex slack (verts - upper-fragments)")
    ax4.set_ylabel("max backbone bond (nm)")
    ax4.set_title("Mismatch curve (lessons #82, #85, #86):\n"
                  "3-regime non-monotonic + fragment-count-dependent regime C",
                  fontsize=11, fontweight="bold")
    ax4.legend(fontsize=8, loc="upper right")
    ax4.grid(alpha=0.3)
    ax4.set_xlim(0, 20)
    ax4.set_ylim(0, 17)

    plt.suptitle("Chimera DNA origami session summary: lessons #71-#86 (2026-05-12)\n"
                 "Library 45 → 69 variants, 16 splicer lessons, V5/V6/V7 autopickers built",
                 fontsize=15, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/session_summary_2026-05-12.png")
    out.parent.mkdir(exist_ok=True)
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
