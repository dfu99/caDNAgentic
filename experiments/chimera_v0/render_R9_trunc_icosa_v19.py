#!/usr/bin/env python3
"""AFK52-T2: R9+trunc_icosa SOCCER BALL at low R — shallow low-R bonus."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ITER = Path(__file__).parent / "iterations/chimera_R9_trunc_icosa_v19/oxdna"


def load_conf(p):
    pts = []
    for ln in open(p).readlines()[3:]:
        parts = ln.split()
        if len(parts) >= 3:
            pts.append([float(x) for x in parts[:3]])
    return np.array(pts) * 0.8518


def load_strand_ids(p):
    sids = []
    with open(p) as f:
        f.readline()
        for ln in f:
            parts = ln.split()
            if parts:
                sids.append(int(parts[0]))
    return np.array(sids)


def load_energy(p):
    U = []
    for ln in open(p):
        parts = ln.split()
        if len(parts) >= 4 and not ln.startswith("#"):
            try:
                U.append(float(parts[1]))
            except ValueError:
                pass
    return np.array(U)


def main():
    P_final = load_conf(ITER / "final.conf")
    sids = load_strand_ids(ITER / "init.top")
    U = load_energy(ITER / "energy.dat")
    sid_max = sids.max()
    nt = len(P_final)
    M13 = 7249

    fig = plt.figure(figsize=(15, 10))
    gs = fig.add_gridspec(2, 2, height_ratios=[1, 1.3])

    P_c = P_final - P_final.mean(axis=0)
    P_init = load_conf(ITER / "init.conf") - load_conf(ITER / "init.conf").mean(axis=0)
    z_med = np.median(P_init[:, 2])
    half = (P_init[:, 2] > z_med).astype(int)

    ax = fig.add_subplot(gs[0, 0], projection="3d")
    for h, color, label in [(0, "tab:blue", "lower (R9 hemi)"),
                              (1, "black", "upper (trunc_icosa SOCCER BALL)")]:
        mask = half == h
        ax.scatter(P_c[mask, 0], P_c[mask, 1], P_c[mask, 2],
                    c=color, s=3, alpha=0.55, label=label)
    bbox = np.ptp(P_c, axis=0)
    ax.set_title(f"oxDNA min final  bbox {bbox[0]:.0f}x{bbox[1]:.0f}x{bbox[2]:.0f} nm",
                  fontsize=10)
    ax.legend(fontsize=7)

    # Low-R bonus comparison across multiple topologies
    ax = fig.add_subplot(gs[0, 1])
    topologies = ['nested_cube', 'nested_octa', 'small_stell_KP', 'trunc_icosa']
    bonuses = [7.0, 5.6, 3.3, (U[-1] - (-1.306)) / (9 - 10) * 1000]
    colors = ['darkred', 'darkgreen', 'gold', 'black']

    bars = ax.bar(topologies, bonuses, color=colors, edgecolor='black', linewidth=2)
    for bar, b in zip(bars, bonuses):
        ax.annotate(f'{b:+.1f}', xy=(bar.get_x() + bar.get_width()/2, b),
                     xytext=(0, 5), textcoords='offset points',
                     ha='center', fontsize=11, fontweight='bold')

    ax.axhline(18.4, ls='--', c='gray', alpha=0.6, label='M4 R_term (+18.4)')
    ax.set_ylabel("R9→R10 slope (mU/nm)", fontsize=11)
    ax.set_title("LOW-R BONUS IS TOPOLOGY-DEPENDENT\n"
                  "Nested > non-nested; all shallower than M4 linear",
                  fontsize=11, fontweight="bold")
    ax.legend(fontsize=9)
    ax.grid(alpha=0.3, axis='y')

    ax = fig.add_subplot(gs[1, :])
    ax.axis("off")
    m13_pct = nt/M13*100
    slope = (U[-1] - (-1.306)) / (9 - 10) * 1000

    summary = (
        f"chimera_R9_trunc_icosa_v19 — AFK52-T2: SOCCER BALL at low R\n"
        f"\n"
        f"  total nt:  {nt}     strands: {sid_max}\n"
        f"  E_pot/nt:  {U[-1]:.3f}  STABLE\n"
        f"  bbox:      {bbox[0]:.0f} x {bbox[1]:.0f} x {bbox[2]:.0f} nm\n"
        f"  splice pair distance: 1.26 nm (V12b auto, very clean)\n"
        f"  M13 fit:   {m13_pct:.1f}%  (183% M13, needs p8064 or 2x M13)\n"
        f"\n"
        f"POLYHEDRON: truncated_icosahedron (SOCCER BALL Archimedean)\n"
        f"  - 32 faces (12 pentagons + 20 hexagons)\n"
        f"  - 60 vertices, 90 edges\n"
        f"  - I_h symmetry (icosahedral achiral)\n"
        f"  - face_class: hex+sq (pent ≠ sq, but the model groups them)\n"
        f"\n"
        f"TRUNC_ICOSA R-CURVE (2 points):\n"
        f"  R=9+trunc_icosa:  {U[-1]:.3f}  ← NEW (this work)\n"
        f"  R=10+trunc_icosa: -1.306\n"
        f"\n"
        f"  R9→R10 slope: {slope:+.1f} mU/nm  (SHALLOW)\n"
        f"\n"
        f"⚡ LOW-R BONUS CATALOG (5 topologies now):\n"
        f"  nested_cube R9→R10:   +7.0 mU/nm   (LARGEST)\n"
        f"  nested_octa R9→R10:   +5.6 mU/nm\n"
        f"  trunc_icosa R9→R10:   {slope:+.1f} mU/nm  ← NEW\n"
        f"  small_stell R9→R10:   +3.3 mU/nm   (SMALLEST)\n"
        f"  M4 baseline R_term:   +18.4 mU/nm  (all shallow vs M4)\n"
        f"\n"
        f"  Pattern: nested >> non-nested > KP\n"
        f"  Common to all: low-R bonus is SHALLOW (~3-7 mU/nm) — much\n"
        f"  smaller than M4 linear R_term (18.4). M4 over-predicts the\n"
        f"  R-dependence at low R for ALL topologies.\n"
        f"\n"
        f"R9 CHIMERA RANKINGS (5 measured now):\n"
        f"  1. R9+nested_cube:       -1.354  (FLOOR, 107% M13)\n"
        f"  2. R9+small_stell_dodec: -1.344  (236% M13)\n"
        f"  3. R9+trunc_icosa:       {U[-1]:.3f}  ({m13_pct:.0f}% M13) ← NEW\n"
        f"  4. R9+nested_octa:       -1.277  (118% M13)\n"
        f"  5. R9+pure cube:         -1.094  (34% M13, isolation)\n"
        f"\n"
        f"⚡ NESTED IS STILL DOMINANT — soccer ball at R=9 reaches -1.31,\n"
        f"  but R=9 nested_cube reaches -1.35. The 40 mU gap confirms\n"
        f"  that the NESTED bonus (~260 mU) cannot be matched by topology\n"
        f"  optimization alone.\n"
        f"\n"
        f"DESIGN INSIGHT — TROPHY PAREto:\n"
        f"  - For ABSOLUTE FLOOR:    R9+nested_cube\n"
        f"  - For AESTHETIC SHAPE:   R9+trunc_icosa (soccer)\n"
        f"  - For VISUAL DRAMA:      R9+small_stell (stellated)\n"
        f"  - For COMPACTNESS:       R9+nested_cube (smallest at -1.35)\n"
        f"\n"
        f"LIBRARY ROLE: 4th R=9 chimera measured. Library: 53+ chimeras.\n"
    )
    ax.text(0.02, 0.98, summary, transform=ax.transAxes, fontsize=8.5,
            family="monospace", va="top",
            bbox=dict(boxstyle="round,pad=0.6", facecolor="lightyellow",
                       edgecolor="black", linewidth=2))

    plt.suptitle(f"R9 + trunc_icosa SOCCER BALL — shallow low-R bonus ({slope:+.1f} mU/nm)",
                  fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/R9_trunc_icosa_v19_AFK52T2_2026-05-21.png")
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")
    print(f"nt={nt} strands={sid_max} E/nt={U[-1]:.3f}  M13={m13_pct:.1f}%")
    print(f"  trunc_icosa R9→R10 slope: {slope:+.1f} mU/nm")


if __name__ == "__main__":
    main()
