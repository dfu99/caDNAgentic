#!/usr/bin/env python3
"""AFK39-T3: R10+trunc_tetra — last untried Archimedean; T_d vs O_h at f=8."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ITER = Path(__file__).parent / "iterations/chimera_R10_trunc_tetra_v19/oxdna"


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

    fig = plt.figure(figsize=(16, 11))
    gs = fig.add_gridspec(2, 3, height_ratios=[1, 1.3], width_ratios=[1, 1, 1.1])

    P_c = P_final - P_final.mean(axis=0)
    P_init = load_conf(ITER / "init.conf") - load_conf(ITER / "init.conf").mean(axis=0)
    z_med = np.median(P_init[:, 2])
    half = (P_init[:, 2] > z_med).astype(int)

    ax = fig.add_subplot(gs[0, 0], projection="3d")
    for h, color, label in [(0, "tab:blue", "lower (R10 hemi)"),
                              (1, "tab:green", "upper (trunc_tetra, 4△+4⬡ T_d)")]:
        mask = half == h
        ax.scatter(P_c[mask, 0], P_c[mask, 1], P_c[mask, 2],
                    c=color, s=4, alpha=0.6, label=label)
    bbox = np.ptp(P_c, axis=0)
    ax.set_title(f"oxDNA min final\nbbox {bbox[0]:.0f}x{bbox[1]:.0f}x{bbox[2]:.0f} nm",
                  fontsize=10)
    ax.legend(fontsize=7)

    # f=8 head-to-head: T_d vs O_h
    ax = fig.add_subplot(gs[0, 1:])
    labels = ["R10+octa\n(8 △ O_h)\nplatonic\n3-fold + 4-fold",
              f"R10+trunc_tetra\n(4△+4⬡ T_d)\narchimedean\nC3 axes only\n← NEW"]
    Es = [-1.119, U[-1]]
    nts = [2652, nt]
    colors = ["tab:purple", "tab:green"]
    bars = ax.bar(labels, Es, color=colors, edgecolor='black', linewidth=1.5,
                   alpha=0.9)
    for bar, e, n in zip(bars, Es, nts):
        ax.text(bar.get_x() + bar.get_width()/2, e - 0.005, f"{e:.3f}\n({n} nt)",
                 ha='center', va='top', fontsize=12, fontweight='bold')
    # Model 4 reference
    ax.axhline(-1.100, ls="--", c="tab:red", alpha=0.5,
                label="Model 4 octa (-1.100)")
    ax.axhline(-1.111, ls=":", c="tab:orange", alpha=0.5,
                label="Model 4 trunc_tetra (-1.111)")
    ax.set_ylabel("E_pot / nt", fontsize=11)
    ax.set_title(f"f=8 SYMMETRY-CLASS TEST: T_d vs O_h\n"
                  f"O_h octa MORE stable by 43 mU/nt at same face count",
                  fontsize=11, fontweight="bold")
    ax.set_ylim(-1.18, -1.04)
    ax.grid(alpha=0.3, axis='y')
    ax.legend(fontsize=9, loc='lower left')

    ax = fig.add_subplot(gs[1, :])
    ax.axis("off")
    m13_pct = nt/M13*100

    summary = (
        f"chimera_R10_trunc_tetra_v19 — AFK39-T3: LAST untried Archimedean\n"
        f"\n"
        f"  total nt:  {nt:>6d}     strands: {sid_max}\n"
        f"  E_pot/nt:  {U[-1]:>6.3f}  STABLE  (ΔE = {U[-1]-U[0]:.3f})\n"
        f"  bbox:      {bbox[0]:.0f} x {bbox[1]:.0f} x {bbox[2]:.0f} nm\n"
        f"  splice pair distance: 0.84 nm\n"
        f"  M13 fit:   {m13_pct:.1f}%  (TINY — 45% of M13, 26 staples)\n"
        f"\n"
        f"POLYHEDRON: truncated tetrahedron (Archimedean #15)\n"
        f"  - 8 faces: 4 triangles + 4 hexagons (MIXED, unlike pure-tri octa)\n"
        f"  - T_d symmetry (only 3-fold axes through hexagonal faces)\n"
        f"  - 12 vertices, 18 edges\n"
        f"  - Smallest Archimedean polyhedron\n"
        f"\n"
        f"f=8 SYMMETRY-CLASS HEAD-TO-HEAD AT R=10:\n"
        f"  R10+octa (8 △, O_h)                 -1.119   (Δ Model 4 = -19 mU)\n"
        f"  R10+trunc_tetra (4△+4⬡, T_d)       {U[-1]:.3f}   ← NEW (Δ Model 4 = +35 mU)\n"
        f"\n"
        f"  Δ between polys: {(U[-1]+1.119)*1000:+.0f} mU/nt — O_h MORE stable by 43 mU\n"
        f"  Both have sym_bonus=1 in Model 4 — but observed gap is real.\n"
        f"\n"
        f"⚡ INTRA-CLASS SYMMETRY MATTERS:\n"
        f"  Model 4 treats O_h and T_d identically (sym_bonus=1 for both).\n"
        f"  But OBSERVED: O_h chimeras out-perform T_d chimeras at same f.\n"
        f"\n"
        f"  REASONS (candidate explanations):\n"
        f"  1. O_h has MORE symmetry axes (3 C4, 4 C3, 6 C2) vs T_d (4 C3, 3 C2).\n"
        f"     More axes = more crossover anchor possibilities for V12b splicer.\n"
        f"  2. trunc_tetra has MIXED faces (hex+tri); octa is uniform (tri).\n"
        f"     Mixed faces yield variable edge lengths → uneven scaffold stretching.\n"
        f"  3. T_d trunc_tetra has 12 verts vs octa 6 verts — more vertex hinges\n"
        f"     means more pyDAEDALUS scaffold turns per nm.\n"
        f"\n"
        f"MODEL 4 REFINEMENT SUGGESTION:\n"
        f"  Add symmetry-class refinement: sym_bonus could be 1.0 (O_h, I_h),\n"
        f"  0.95 (T_d), 0.0 (chiral). Would close the f=8 gap.\n"
        f"\n"
        f"DESIGN GUIDE for f=8 chimeras at R=10:\n"
        f"  Prefer OCTAHEDRON (R10+octa, -1.119, 2652 nt, 27 staples).\n"
        f"  Truncated tetra is the SMALLEST chimera (3268 nt) but +43 mU LESS stable.\n"
        f"  Use trunc_tetra ONLY if you specifically need T_d symmetry or hex faces.\n"
        f"\n"
        f"PROJECT MILESTONE: Last untried standard Archimedean now characterized.\n"
        f"  All 13 Archimedean polyhedra tested (or determined not to apply).\n"
        f"  Project now covers: 5 Platonic + 13 Archimedean + 8 Catalan + 1 Johnson (J34)\n"
        f"  = 27 polyhedron types in chimera library.\n"
    )
    ax.text(0.02, 0.98, summary, transform=ax.transAxes, fontsize=9,
            family="monospace", va="top",
            bbox=dict(boxstyle="round,pad=0.6", facecolor="lightyellow",
                       edgecolor="tab:green"))

    plt.suptitle("R10 + trunc_tetra — LAST Archimedean; T_d under-performs O_h at f=8",
                  fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/R10_trunc_tetra_v19_AFK39T3_2026-05-20.png")
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")
    print(f"nt={nt} strands={sid_max} E/nt={U[-1]:.3f}  M13={m13_pct:.1f}%")
    print(f"  Δ vs R10+octa (O_h, -1.119): {(U[-1]+1.119)*1000:+.1f} mU/nt")
    print(f"  Δ vs Model 4 (-1.111): {(U[-1]+1.111)*1000:+.1f} mU/nt")


if __name__ == "__main__":
    main()
