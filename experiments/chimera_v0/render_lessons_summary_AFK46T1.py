#!/usr/bin/env python3
"""AFK46-T1: Summary visualization of lessons #170-179 — chimera library findings."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def main():
    fig = plt.figure(figsize=(18, 12))
    gs = fig.add_gridspec(3, 3, hspace=0.4, wspace=0.3)

    # PANEL 1: Library overview (top-left)
    ax = fig.add_subplot(gs[0, 0])
    ax.axis("off")
    library_text = (
        "LIBRARY: 36+ CHIMERAS\n"
        "──────────────────────\n"
        "5  Platonic\n"
        "13 Archimedean\n"
        "9  Catalan\n"
        "1  Stellation (rhomb_hexecont)\n"
        "1  Kepler-Poinsot (NEW)\n"
        "2  Chimera-chiral\n"
        "5  Johnson\n"
        "1  D_7h non-Johnson\n"
        "──────────────────────\n"
        "f range: [6, 60]\n"
        "R range: [10, 20] (5 R-curves)\n"
    )
    ax.text(0.02, 0.95, library_text, transform=ax.transAxes, fontsize=11,
            family="monospace", va="top",
            bbox=dict(boxstyle="round,pad=0.6", facecolor="lightcyan",
                       edgecolor="navy"))
    ax.set_title("LIBRARY SCOPE", fontsize=12, fontweight="bold")

    # PANEL 2: sym_tier 5-tier (top-middle)
    ax = fig.add_subplot(gs[0, 1])
    tiers = [
        ("O_h, I_h, D_nd", 1.00, "tab:blue", "octa, icosa, J29"),
        ("T_d, D_nh", 0.85, "darkorange", "trunc_tetra, J13"),
        ("chiral O, I", 0.65, "tab:cyan", "snub_cube, pent_icositetra"),
        ("C_nv", 0.30, "darkviolet", "J32 (anchor)"),
        ("C_1", 0.00, "darkred", "(TODO)"),
    ]
    for i, (name, val, c, ex) in enumerate(tiers):
        ax.barh(i, val, color=c, edgecolor="black", linewidth=1)
        ax.text(val + 0.02, i, f"{val:.2f}  ({ex})", va="center", fontsize=9)
    ax.set_yticks(range(len(tiers)))
    ax.set_yticklabels([t[0] for t in tiers])
    ax.set_xlim(0, 1.5)
    ax.set_xlabel("sym_bonus")
    ax.set_title("sym_tier 5-TIER\n(Lesson #171)", fontsize=12, fontweight="bold")
    ax.invert_yaxis()

    # PANEL 3: face_rigidity 9-tier (top-right)
    ax = fig.add_subplot(gs[0, 2])
    fr_tiers = [
        ("KP stell tri", 1.05, "gold", "+10 mU"),
        ("HEX dominant", 1.05, "tab:blue", "+17-59"),
        ("all-△ Kleetope", 1.00, "tab:purple", "+0-50"),
        ("TRI+SQ (anchor)", 1.00, "saddlebrown", "0 mU"),
        ("DECAGON mixed", 0.95, "deeppink", "-66 mU"),
        ("TRI+OCT", 0.95, "navy", "-21 mU"),
        ("TRI+HEX small", 0.92, "lightsalmon", "-35 mU"),
        ("PENT mixed", 0.92, "violet", "-65 mU"),
        ("rhomboid stell", 0.90, "olive", "-50 mU"),
    ]
    for i, (name, val, c, ex) in enumerate(fr_tiers):
        ax.barh(i, val, color=c, edgecolor="black", linewidth=1)
        ax.text(val + 0.005, i, f"{val:.2f} ({ex})", va="center", fontsize=8)
    ax.set_yticks(range(len(fr_tiers)))
    ax.set_yticklabels([t[0] for t in fr_tiers], fontsize=8)
    ax.set_xlim(0.85, 1.20)
    ax.set_xlabel("face_rigidity factor")
    ax.set_title("face_rigidity 9-TIER\n(Lesson #174)", fontsize=12, fontweight="bold")
    ax.invert_yaxis()

    # PANEL 4: face_rigidity bonus vs f for all-△ (middle-left)
    ax = fig.add_subplot(gs[1, 0])
    fs = [6, 8, 10, 12, 14]
    bonuses = [4, 20, 11, 52, 95]
    names = ["J12", "octa", "J13", "triakis_tetra", "hept_bipyr"]
    colors = ["crimson", "tab:purple", "indigo", "darkorange", "goldenrod"]
    for f, b, name, c in zip(fs, bonuses, names, colors):
        ax.scatter(f, b, c=c, s=200, edgecolors="black", linewidth=1.5, zorder=3)
        ax.annotate(name, (f, b), xytext=(0, 8),
                     textcoords="offset points", ha="center", fontsize=9)
    z = np.polyfit(fs, bonuses, 1)
    fs_line = np.linspace(5, 16, 50)
    ax.plot(fs_line, z[0]*fs_line + z[1], "--", c="gray", alpha=0.6,
             label=f"Linear fit: {z[0]:.1f}·f + {z[1]:.1f}")
    ax.axhline(0, c="black", alpha=0.3)
    ax.set_xlabel("face count (f)")
    ax.set_ylabel("face_rigidity bonus (mU/nt)")
    ax.set_title("all-△ BONUS scales linearly w/ f\n(Lesson #172)",
                  fontsize=12, fontweight="bold")
    ax.legend(fontsize=9)
    ax.grid(alpha=0.3)

    # PANEL 5: Regime map (middle-middle)
    ax = fig.add_subplot(gs[1, 1])
    ax.axhspan(0, 14, facecolor="goldenrod", alpha=0.2)
    ax.axhspan(14, 48, facecolor="tab:green", alpha=0.2)
    ax.axhspan(48, 70, facecolor="gold", alpha=0.2)
    ax.text(0.5, 7, "ZONE 1 — Small f (≤14)\nface_rigidity dominates\nall-△ wins regardless of sym",
            ha="center", va="center", fontsize=9, fontweight="bold")
    ax.text(0.5, 31, "ZONE 2 — Mid f (24-32)\nSWEET SPOT effect\n+80 mU at f=24",
            ha="center", va="center", fontsize=9, fontweight="bold")
    ax.text(0.5, 59, "ZONE 3 — High f (≥48)\nKepler-Poinsot floor\n-1.341/nt asymptote",
            ha="center", va="center", fontsize=9, fontweight="bold")
    ax.set_ylim(0, 70)
    ax.set_xlim(0, 1)
    ax.set_xticks([])
    ax.set_ylabel("face count (f)")
    ax.set_title("REGIME MAP (3 ZONES)\n(Lesson #175)",
                  fontsize=12, fontweight="bold")

    # PANEL 6: Champions (middle-right)
    ax = fig.add_subplot(gs[1, 2])
    ax.axis("off")
    champions = (
        "PROJECT CHAMPIONS\n"
        "────────────────────\n"
        "COMPACTNESS: J12\n"
        "  2219 nt (31% M13)\n"
        "  22 staples / D_3h\n"
        "  -1.066/nt (baseline)\n"
        "\n"
        "STABILITY: small_stell_dodec\n"
        "  17232 nt / 238% M13\n"
        "  Kepler-Poinsot KP\n"
        "  -1.341/nt FLOOR\n"
        "\n"
        "f=14 WINNER: hept_bipyr\n"
        "  7085 nt / 98% M13\n"
        "  D_7h all-△\n"
        "  -1.287/nt\n"
        "\n"
        "f=32 WINNER: trunc_icosa\n"
        "  13382 nt / 185% M13\n"
        "  SOCCER BALL HEX+PENT\n"
        "  -1.306/nt\n"
        "\n"
        "WET-LAB FLAGSHIP:\n"
        "  hept_bipyr @ R=10\n"
    )
    ax.text(0.02, 0.95, champions, transform=ax.transAxes, fontsize=10,
            family="monospace", va="top",
            bbox=dict(boxstyle="round,pad=0.6", facecolor="lightyellow",
                       edgecolor="goldenrod"))
    ax.set_title("CHAMPIONS\n(Lesson #179)", fontsize=12, fontweight="bold")

    # PANEL 7: chirality R-invariance (bottom-left)
    ax = fig.add_subplot(gs[2, 0])
    R_vals = [10, 12]
    snub_E = [-1.232, -1.197]
    rht_E = [-1.284, -1.249]
    hept_E = [-1.287, -1.245]
    ax.plot(R_vals, snub_E, 'o-', c='cyan', markersize=12, lw=2,
             markeredgecolor='black', label='snub_cube (chiral O)')
    ax.plot(R_vals, rht_E, 's-', c='pink', markersize=12, lw=2,
             markeredgecolor='black', label='rhomb_triac (I_h)')
    ax.plot(R_vals, hept_E, '^-', c='goldenrod', markersize=12, lw=2,
             markeredgecolor='black', label='hept_bipyr (D_7h all-△)')
    ax.set_xlabel("R (nm)")
    ax.set_ylabel("E_pot/nt")
    ax.set_xticks([10, 12])
    ax.set_title("R-CURVES (chirality R-INVARIANT)\n(Lesson #176)",
                  fontsize=12, fontweight="bold")
    ax.legend(fontsize=9)
    ax.grid(alpha=0.3)

    # PANEL 8: HEX universal sweet spot (bottom-middle)
    ax = fig.add_subplot(gs[2, 1])
    f_at = [14, 32]
    delta_hex = [59, 17]
    delta_pent = [None, -65]
    delta_dec = [None, 66]  # 66 mU under M4
    delta_oct = [-21, None]
    ax.scatter(f_at, delta_hex, c='tab:blue', s=300, marker='h',
                edgecolors='black', linewidth=2, label='HEX (⬡)', zorder=5)
    ax.scatter(f_at[1:], delta_pent[1:], c='violet', s=200, marker='p',
                edgecolors='black', linewidth=1.5, label='PENT (⬟)')
    ax.scatter(f_at[1:], [-d for d in delta_dec[1:]], c='deeppink', s=200, marker='D',
                edgecolors='black', linewidth=1.5, label='DEC (10-vert)')
    ax.scatter(f_at[:1], delta_oct[:1], c='navy', s=200, marker='8',
                edgecolors='black', linewidth=1.5, label='OCT (8-vert)')
    ax.axhline(0, c='black', alpha=0.3)
    ax.set_xlabel("face count")
    ax.set_ylabel("Δ vs Model 4 sb=1 (mU/nt, + = bonus)")
    ax.set_xticks([14, 32])
    ax.set_title("HEX is UNIVERSAL SWEET SPOT\n(Lesson #174)",
                  fontsize=12, fontweight="bold")
    ax.legend(fontsize=9)
    ax.grid(alpha=0.3)

    # PANEL 9: Lesson cards summary (bottom-right)
    ax = fig.add_subplot(gs[2, 2])
    ax.axis("off")
    lessons_text = (
        "NEW LESSONS THIS SESSION\n"
        "────────────────────────\n"
        "#170 Kepler-Poinsot beats Kleetope\n"
        "#171 sym_bonus 5-tier validated\n"
        "#172 face_rigidity scales w/ f\n"
        "#173 face × sym additive\n"
        "#174 HEX is universal sweet spot\n"
        "#175 3-zone regime map\n"
        "#176 chirality is R-invariant\n"
        "#177 cuboct = Model 4 anchor\n"
        "#178 J12 = compactness record\n"
        "#179 36+ chimera library\n"
        "────────────────────────\n"
        "MODEL 5 STRUCTURE:\n"
        "E/nt = base + scaffold_log\n"
        "     + sym_tier(5)\n"
        "     + face_rigidity(f, class)\n"
        "     + R_term\n"
        "     + sweet_spot(f)\n"
    )
    ax.text(0.02, 0.95, lessons_text, transform=ax.transAxes, fontsize=9,
            family="monospace", va="top",
            bbox=dict(boxstyle="round,pad=0.6", facecolor="honeydew",
                       edgecolor="darkgreen"))
    ax.set_title("LESSONS #170-179", fontsize=12, fontweight="bold")

    plt.suptitle("AFK46-T1: Session findings — 10 new lessons + Model 5 structure",
                  fontsize=15, fontweight="bold", y=0.995)
    out = Path("figures/AFK46_lessons_summary_2026-05-20.png")
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")
    print(f"Lessons #170-179 documented in tasks/lessons.md")


if __name__ == "__main__":
    main()
