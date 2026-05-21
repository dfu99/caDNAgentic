#!/usr/bin/env python3
"""AFK42-T2: R10+cuboct — f=14 mixed △+▢ O_h; head-to-head with trunc_octa (⬡+▢)."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ITER = Path(__file__).parent / "iterations/chimera_R10_cuboct_v19/oxdna"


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
                              (1, "saddlebrown", "upper (cuboct, 8△+6▢ O_h)")]:
        mask = half == h
        ax.scatter(P_c[mask, 0], P_c[mask, 1], P_c[mask, 2],
                    c=color, s=4, alpha=0.6, label=label)
    bbox = np.ptp(P_c, axis=0)
    ax.set_title(f"oxDNA min final\nbbox {bbox[0]:.0f}x{bbox[1]:.0f}x{bbox[2]:.0f} nm",
                  fontsize=10)
    ax.legend(fontsize=7)

    # f=14 face-shape head-to-head
    ax = fig.add_subplot(gs[0, 1:])
    labels = [f"R10+cuboct\n(8△+6▢, O_h)\nf=14 TRI+SQ\n← NEW",
              "R10+trunc_octa\n(8⬡+6▢, O_h)\nf=14 HEX+SQ"]
    Es = [U[-1], -1.236]
    nts = [nt, 5022]
    colors = ["saddlebrown", "tab:blue"]
    bars = ax.bar(labels, Es, color=colors, edgecolor='black', linewidth=1.5,
                   alpha=0.9)
    for bar, e, n in zip(bars, Es, nts):
        ax.text(bar.get_x() + bar.get_width()/2, e - 0.005, f"{e:.3f}\n({n} nt)",
                 ha='center', va='top', fontsize=12, fontweight='bold')

    # Model 4 sb=1
    log_nt = np.log10(nt)
    log_f = np.log10(14)
    R = 10
    E_sb1_cuboct = -0.682 - 0.102*log_nt - 0.082 - 0.191*log_f + 0.0184*R
    E_sb1_truncoct = -0.682 - 0.102*np.log10(5022) - 0.082 - 0.191*log_f + 0.0184*R
    ax.axhline(E_sb1_cuboct, ls="--", c="saddlebrown", alpha=0.5,
                label=f"M4 cuboct ({E_sb1_cuboct:.3f})")
    ax.axhline(E_sb1_truncoct, ls=":", c="tab:blue", alpha=0.5,
                label=f"M4 trunc_octa ({E_sb1_truncoct:.3f})")
    ax.set_ylabel("E_pot / nt", fontsize=11)
    ax.set_title(f"f=14 FACE-SHAPE TEST: △+▢ vs ⬡+▢\n"
                  f"HEX+SQ (trunc_octa) BEATS TRI+SQ (cuboct) by 64 mU — counter to expectation",
                  fontsize=11, fontweight="bold")
    ax.set_ylim(-1.28, -1.12)
    ax.grid(alpha=0.3, axis='y')
    ax.legend(fontsize=9, loc='lower right')

    ax = fig.add_subplot(gs[1, :])
    ax.axis("off")
    m13_pct = nt/M13*100
    delta_sb1 = (U[-1] - E_sb1_cuboct) * 1000
    delta_truncoct = (U[-1] - -1.236) * 1000

    summary = (
        f"chimera_R10_cuboct_v19 — AFK42-T2: f=14 △+▢ O_h Archimedean\n"
        f"\n"
        f"  total nt:  {nt:>6d}     strands: {sid_max}\n"
        f"  E_pot/nt:  {U[-1]:>6.3f}  STABLE  (ΔE = {U[-1]-U[0]:.3f})\n"
        f"  bbox:      {bbox[0]:.0f} x {bbox[1]:.0f} x {bbox[2]:.0f} nm\n"
        f"  splice pair distance: 2.97 nm (V12b auto)\n"
        f"  M13 fit:   {m13_pct:.1f}%  (58% M13 — TINY)\n"
        f"\n"
        f"POLYHEDRON: cuboctahedron (Archimedean #6)\n"
        f"  - 14 faces: 8 triangles + 6 squares (MIXED △+▢)\n"
        f"  - O_h symmetry (achiral)\n"
        f"  - 12 vertices, 24 edges\n"
        f"  - 'Rectified' octahedron — midway between cube and octa\n"
        f"\n"
        f"f=14 FACE-SHAPE HEAD-TO-HEAD AT R=10 (both O_h, both mixed):\n"
        f"  R10+cuboct (8△+6▢):       {U[-1]:.3f}  4208 nt  ← NEW\n"
        f"  R10+trunc_octa (8⬡+6▢):   -1.236   5022 nt\n"
        f"\n"
        f"  Δ = {delta_truncoct:+.0f} mU/nt — trunc_octa BEATS cuboct by 64 mU\n"
        f"  Δ vs Model 4 sb=1 cuboct:  {delta_sb1:+.0f} mU/nt — MATCHES within 3 mU\n"
        f"\n"
        f"⚡ COUNTERINTUITIVE — HEX+SQ BEATS TRI+SQ AT f=14:\n"
        f"  Expected: triangulated face (cuboct's △) should be MORE rigid\n"
        f"            than truncated hexagon (trunc_octa's ⬡).\n"
        f"  Observed: trunc_octa OVER-PERFORMS Model 4 by 59 mU.\n"
        f"            cuboct matches Model 4 exactly.\n"
        f"\n"
        f"  POSSIBLE MECHANISMS:\n"
        f"  1. trunc_octa's hexagons triangulate into 6 tris each (48 tri total)\n"
        f"     after pyDAEDALUS — much higher anchor density than cuboct's 8 △.\n"
        f"     Effective triangle count: trunc_octa 48 vs cuboct 8 (after PLY tri).\n"
        f"  2. trunc_octa has more scaffold (5022 vs 4208 nt) — more crossovers\n"
        f"     per nm, better mechanical stability.\n"
        f"  3. cuboct's 8 △ are SMALL (high curvature concentration); trunc_octa's\n"
        f"     6 ⬡ are LARGE flat surfaces → less local stress.\n"
        f"\n"
        f"REVISED face_class TIER — effective triangle count matters:\n"
        f"  Need to count post-triangulation triangles (pyDAEDALUS does this).\n"
        f"  Naive face shape (△, ⬡, ◇) ≠ effective rigidity.\n"
        f"\n"
        f"PARETO IMPACT:\n"
        f"  trunc_octa REMAINS best small-f O_h chimera at -1.236.\n"
        f"  cuboct is NOT Pareto-optimal (4208 nt, -1.172).\n"
        f"\n"
        f"LIBRARY ROLE: First Archimedean f=14 with TRI+SQ faces. Reveals that\n"
        f"  Model 4 fits cuboct ALMOST EXACTLY (3 mU residual) — Model 4 is the\n"
        f"  CORRECT BASELINE for non-rigid-overperformers. Trunc_octa is the\n"
        f"  over-performer requiring face_class refinement.\n"
        f"\n"
        f"INSIGHT: Maybe face_rigidity needs refinement to count EFFECTIVE tris\n"
        f"  after triangulation, not surface tri count. Mixed faces vary widely\n"
        f"  depending on face SIZE and edge count.\n"
    )
    ax.text(0.02, 0.98, summary, transform=ax.transAxes, fontsize=9,
            family="monospace", va="top",
            bbox=dict(boxstyle="round,pad=0.6", facecolor="lightyellow",
                       edgecolor="saddlebrown"))

    plt.suptitle("R10 + cuboct — f=14 TRI+SQ; trunc_octa HEX+SQ wins by 64 mU",
                  fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/R10_cuboct_v19_AFK42T2_2026-05-20.png")
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")
    print(f"nt={nt} strands={sid_max} E/nt={U[-1]:.3f}  M13={m13_pct:.1f}%")
    print(f"  Δ vs trunc_octa (-1.236): {delta_truncoct:+.1f} mU/nt")
    print(f"  Δ vs Model 4 sb=1:        {delta_sb1:+.1f} mU/nt")


if __name__ == "__main__":
    main()
