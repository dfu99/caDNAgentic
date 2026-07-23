#!/usr/bin/env python3
"""AFK37-T7: Pareto frontier of stability vs scaffold size for all chimeras."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

# All chimeras: (name, R, faces, sym_class, total_nt, E_pot_per_nt)
# sym: "I_h"/"O_h"/"T_d"/"chiral_O"
CHIMERAS = [
    # Sub-M13 candidates
    ("R9+tetra",         9, 4, "T_d",  1623, -1.023),
    ("R12+tetra",       12, 4, "T_d",  2295, -0.954),
    ("R9+octa",          9, 8, "O_h",  2526, -1.133),
    ("R11+cube",        11, 6, "O_h",  2648, -1.089),
    ("R10+octa",        10, 8, "O_h",  2652, -1.119),
    ("R12+octa",        12, 8, "O_h",  3500, -1.051),  # approximate nt
    ("R9+cuboct",        9, 14, "O_h", 4082, -1.181),
    ("R9+icosa",         9, 20, "I_h", 4904, -1.226),
    ("R10+trunc_octa",  10, 14, "O_h", 5940, -1.236),
    ("R12+icosa",       12, 20, "I_h", 5576, -1.166),
    ("R12+cuboct",      12, 14, "O_h", 4754, -1.117),
    ("R14+cuboct",      14, 14, "O_h", 5426, -1.052),
    ("R14+icosa",       14, 20, "I_h", 6248, -1.106),
    ("R16+cuboct",      16, 14, "O_h", 6182, -0.990),
    ("R18+octa",        18, 8, "O_h",  6500, -0.894),
    ("R10+icosa",       10, 20, "I_h", 5030, -1.216),
    # Mid-M13 (Archimedean/Catalan)
    ("R7_trunc_octa+",  10, 14, "O_h", 7694, -0.940),  # R20+cuboct
    ("R10+rhomcuboct",  10, 26, "O_h", 7584, -1.260),
    ("R18+icosa",       18, 20, "I_h", 7592, -1.019),
    ("R20+icosa",       20, 20, "I_h", 8516, -0.990),
    ("R20+cuboct",      20, 14, "O_h", 7694, -0.940),
    # Larger high-face
    ("R9+truncicosa",    9, 32, "I_h", 13256, -1.312),
    ("R11+truncicosa",  11, 32, "I_h", 13466, -1.304),
    ("R12+truncicosa",  12, 32, "I_h", 13800, -1.230),
    ("R14+truncicosa",  14, 32, "I_h", 14600, -1.249),
    ("R16+truncicosa",  16, 32, "I_h", 15356, -1.214),
    ("R20+truncicosa",  20, 32, "I_h", 16868, -1.162),
    ("R9+disdyakis",     9, 48, "O_h", 13947, -1.291),
    ("R10+disdyakis",   10, 48, "O_h", 14073, -1.287),
    ("R12+disdyakis",   12, 48, "O_h", 14200, -1.297),
    ("R14+disdyakis",   14, 48, "O_h", 15291, -1.230),
    ("R16+disdyakis",   16, 48, "O_h", 16047, -1.197),
    ("R20+disdyakis",   20, 48, "O_h", 17559, -1.146),
    ("R9+pkdodeca",      9, 60, "I_h", 14202, -1.313),  # PROJECT RECORD
    ("R10+pkdodeca",    10, 60, "I_h", 16000, -1.310),
    ("R11+pkdodeca",    11, 60, "I_h", 18060, -1.308),
    ("R12+pkdodeca",    12, 60, "I_h", 18060, -1.287),
    ("R14+pkdodeca",    14, 60, "I_h", 15546, -1.258),
    ("R16+pkdodeca",    16, 60, "I_h", 16302, -1.224),
    ("R18+pkdodeca",    18, 60, "I_h", 16890, -1.207),
    ("R20+pkdodeca",    20, 60, "I_h", 18060, -1.179),
    ("R22+pkdodeca",    22, 60, "I_h", 18444, -1.165),
    ("R25+pkdodeca",    25, 60, "I_h", 19956, -1.125),
    # Chiral
    ("R12+snub_cube",   12, 38, "chiral_O",  9757, -1.197),
    ("R14+snub_cube",   14, 38, "chiral_O", 10429, -1.162),
]

M13 = 7249


def main():
    fig = plt.figure(figsize=(16, 11))
    gs = fig.add_gridspec(2, 1, height_ratios=[1.4, 1])

    # --- Pareto frontier plot ---
    ax = fig.add_subplot(gs[0, 0])

    nts = np.array([c[4] for c in CHIMERAS])
    Es = np.array([c[5] for c in CHIMERAS])
    Rs = np.array([c[1] for c in CHIMERAS])
    syms = [c[3] for c in CHIMERAS]
    names = [c[0] for c in CHIMERAS]

    sym_marker = {"I_h": "o", "O_h": "s", "T_d": "D", "chiral_O": "X"}
    markers = [sym_marker[s] for s in syms]

    # Color by R
    for marker, label in [("o", "I_h (icosa)"), ("s", "O_h (octa)"),
                            ("D", "T_d (tetra)"), ("X", "chiral O")]:
        mask = np.array([m == marker for m in markers])
        if mask.any():
            sc = ax.scatter(nts[mask], Es[mask], c=Rs[mask], cmap="plasma",
                             marker=marker, s=120, alpha=0.85,
                             edgecolors='black', linewidth=1.0,
                             vmin=9, vmax=25, label=label)
    plt.colorbar(sc, ax=ax, label="hemi radius R (nm)")

    # M13 reference line
    ax.axvline(M13, ls="--", c="tab:red", lw=2, alpha=0.5,
                label=f"M13mp18 ({M13} nt)")

    # Pareto frontier (left-down envelope: smallest scaffold + most stable)
    sorted_idx = np.argsort(nts)
    pareto_nts = []
    pareto_Es = []
    min_E_so_far = 0
    for i in sorted_idx:
        if Es[i] < min_E_so_far:
            pareto_nts.append(nts[i])
            pareto_Es.append(Es[i])
            min_E_so_far = Es[i]
    ax.plot(pareto_nts, pareto_Es, "-", c="tab:green", lw=2.5, alpha=0.6,
             label="Pareto frontier (stability vs size)")

    # Annotate key sub-M13 chimeras
    key_names = {
        "R9+tetra": (1623, -1.023),
        "R9+octa": (2526, -1.133),
        "R11+cube": (2648, -1.089),
        "R10+octa": (2652, -1.119),
        "R9+cuboct": (4082, -1.181),
        "R9+icosa": (4904, -1.226),
        "R10+trunc_octa": (5940, -1.236),
        "R9+pkdodeca": (14202, -1.313),
    }
    for name, (x, y) in key_names.items():
        ax.annotate(name, (x, y), xytext=(8, -4),
                     textcoords="offset points", ha="left", fontsize=8.5,
                     fontweight='bold')

    ax.set_xlabel("total nt (log)", fontsize=12)
    ax.set_ylabel("E_pot / nt", fontsize=12)
    ax.set_xscale("log")
    ax.set_title("CHIMERA PARETO FRONTIER — stability vs scaffold size (~45 chimeras)",
                  fontsize=13, fontweight="bold")
    ax.legend(fontsize=9, loc="lower right")
    ax.grid(alpha=0.3)

    # --- Summary panel ---
    ax = fig.add_subplot(gs[1, 0])
    ax.axis("off")

    # Identify Pareto-optimal chimeras
    pareto_table = "PARETO-OPTIMAL CHIMERAS (smallest scaffold for given stability):\n\n"
    pareto_table += "  rank  chimera               nt      E_pot/nt    M13%    sym\n"
    for i, (nt, E) in enumerate(zip(pareto_nts, pareto_Es)):
        idx = np.where((nts == nt) & (Es == E))[0][0]
        m13_pct = nt / M13 * 100
        pareto_table += f"  {i+1:>2}    {names[idx]:<22}{nt:>6}    {E:>6.3f}   {m13_pct:>4.1f}%   {syms[idx]}\n"

    summary = (
        f"CHIMERA LIBRARY PARETO ANALYSIS (~45 chimeras)\n"
        f"\n"
        f"{pareto_table}\n"
        f"PROJECT RECORDS:\n"
        f"  Most stable:           R9+pkdodeca  -1.313/nt (14202 nt)\n"
        f"  Smallest stable:       R9+tetra     1623 nt (-1.023/nt)\n"
        f"  Best size/stability:   R9+octa      2526 nt (-1.133/nt) — wet-lab CHAMPION\n"
        f"  Best mid-M13:          R10+trunc_octa 5940 nt (-1.236/nt)\n"
        f"\n"
        f"WET-LAB GUIDE:\n"
        f"  • Budget-conscious test: R9+tetra (~$20 IDT, 16 strands)\n"
        f"  • Best small chimera:    R9+octa (~$25 IDT, 24 strands, -1.13/nt)\n"
        f"  • Best stable sub-M13:   R10+trunc_octa (-1.236/nt, 44 strands)\n"
        f"  • Maximum stability:     R9+pkdodeca (project record, 104 strands)\n"
    )
    ax.text(0.02, 0.98, summary, transform=ax.transAxes, fontsize=9,
            family="monospace", va="top",
            bbox=dict(boxstyle="round,pad=0.6", facecolor="lightyellow",
                       edgecolor="tab:green"))

    plt.suptitle("Chimera Library Pareto Frontier — Design Space Mapped",
                  fontsize=14, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/AFK37_pareto.png")
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")
    print(f"Pareto-optimal: {len(pareto_nts)} chimeras")
    for n, (nt, E) in enumerate(zip(pareto_nts, pareto_Es)):
        idx = np.where((nts == nt) & (Es == E))[0][0]
        print(f"  {n+1}. {names[idx]:<22} nt={nt:>5} E={E:.3f}")


if __name__ == "__main__":
    main()
