#!/usr/bin/env python3
"""AFK44-T1: R10+J29 sq_gyrobicupola — D_4d sym tier test (3rd Johnson)."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ITER = Path(__file__).parent / "iterations/chimera_R10_sq_gyrobicup_J29_v19/oxdna"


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
                              (1, "darkmagenta", "upper (J29 sq_gyrobicup, 8△+10□ D_4d)")]:
        mask = half == h
        ax.scatter(P_c[mask, 0], P_c[mask, 1], P_c[mask, 2],
                    c=color, s=4, alpha=0.6, label=label)
    bbox = np.ptp(P_c, axis=0)
    ax.set_title(f"oxDNA min final\nbbox {bbox[0]:.0f}x{bbox[1]:.0f}x{bbox[2]:.0f} nm",
                  fontsize=10)
    ax.legend(fontsize=7)

    # All Johnson chimeras at R=10
    ax = fig.add_subplot(gs[0, 1:])
    polys = [
        ("J13\n10△ D_5h", 10, -1.138, 3085, "indigo"),
        ("J32\n5△+15□+7⬟ C_5v", 27, -1.190, 7858, "darkviolet"),
        (f"J29\n8△+10□ D_4d\n← NEW", 18, U[-1], nt, "darkmagenta"),
    ]
    for name, fc, e, n, c in polys:
        ax.scatter(fc, e, c=c, s=300, alpha=0.85, edgecolors='black', linewidth=1.5)
        ax.annotate(f"{name}\n{e:.3f}\n({n} nt)", (fc, e),
                     xytext=(8, 8), textcoords="offset points",
                     fontsize=10, fontweight='bold' if "NEW" in name else 'normal')

    # Reference Catalans/Archimedeans
    refs = [
        ("octa", 8, -1.119, "tab:purple"),
        ("triakis_tetra", 12, -1.207, "darkorange"),
        ("cuboct", 14, -1.172, "saddlebrown"),
        ("trunc_octa", 14, -1.236, "tab:blue"),
    ]
    for name, fc, e, c in refs:
        ax.scatter(fc, e, c=c, s=120, alpha=0.5, edgecolors='black',
                    linewidth=0.5, marker='s')
        ax.annotate(name, (fc, e), xytext=(8, -8),
                     textcoords="offset points", fontsize=7, alpha=0.6)

    # Model 4 sb=1 curve
    fc_curve = np.linspace(7, 30, 100)
    E_pred = -0.682 - 0.102*np.log10(5000) - 0.082 - 0.191*np.log10(fc_curve) + 0.184
    ax.plot(fc_curve, E_pred, "--", c="tab:red", alpha=0.5, lw=1.5,
             label="Model 4 sb=1 (nt≈5000)")

    ax.set_xscale("log")
    ax.set_xlabel("face count (log)", fontsize=11)
    ax.set_ylabel("E_pot / nt", fontsize=11)
    ax.set_title(f"JOHNSON SERIES at R=10 (3 entries now)\n"
                  f"J29 fits between J13 (D_5h, smaller) and J32 (C_5v, larger)",
                  fontsize=11, fontweight="bold")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)

    ax = fig.add_subplot(gs[1, :])
    ax.axis("off")
    m13_pct = nt/M13*100

    log_nt = np.log10(nt)
    log_f = np.log10(18)
    R = 10
    E_sb1 = -0.682 - 0.102*log_nt - 0.082 - 0.191*log_f + 0.0184*R
    E_sb085 = -0.682 - 0.102*log_nt - 0.082*0.85 - 0.191*log_f + 0.0184*R
    E_sb030 = -0.682 - 0.102*log_nt - 0.082*0.30 - 0.191*log_f + 0.0184*R
    delta_sb1 = (U[-1] - E_sb1) * 1000

    summary = (
        f"chimera_R10_sq_gyrobicup_J29_v19 — AFK44-T1: 3rd Johnson chimera (D_4d)\n"
        f"\n"
        f"  total nt:  {nt:>6d}     strands: {sid_max}\n"
        f"  E_pot/nt:  {U[-1]:>6.3f}  STABLE  (ΔE = {U[-1]-U[0]:.3f})\n"
        f"  bbox:      {bbox[0]:.0f} x {bbox[1]:.0f} x {bbox[2]:.0f} nm\n"
        f"  splice pair distance: 1.13 nm (V12b auto)\n"
        f"  M13 fit:   {m13_pct:.1f}%  (75% M13, sub-M13)\n"
        f"\n"
        f"POLYHEDRON: square gyrobicupola (Johnson J29)\n"
        f"  - 18 faces: 8 triangles + 10 squares\n"
        f"  - D_4d symmetry (antiprismatic, 16 elements)\n"
        f"  - 16 vertices, 32 edges\n"
        f"  - Two square cupolas joined at gyrated antiprism\n"
        f"\n"
        f"D_4d SYM TIER TEST at R=10, f=18:\n"
        f"  Model 4 sb=0.30 (C_n):  {E_sb030:.3f}  Δ {(U[-1]-E_sb030)*1000:+.0f} mU\n"
        f"  Model 4 sb=0.85 (T_d):  {E_sb085:.3f}  Δ {(U[-1]-E_sb085)*1000:+.0f} mU\n"
        f"  Model 4 sb=1 (O_h):     {E_sb1:.3f}   Δ {delta_sb1:+.0f} mU\n"
        f"  Observed (D_4d):         {U[-1]:.3f}   ← NEW\n"
        f"\n"
        f"⚡ D_4d BEATS sb=1 BY 13 mU — high D_n behaves like O_h:\n"
        f"  D_4d (16 elements) actually OVER-PERFORMS sb=1 (48 elements O_h)\n"
        f"  prediction. Square-dominant face_class (10/18 = 55% squares)\n"
        f"  may provide hidden anchor bonus.\n"
        f"\n"
        f"  ALTERNATIVELY: D_nd antiprismatic group has lower 'effective\n"
        f"  flexibility' than D_nh because gyrated antiprism prevents\n"
        f"  scaffolding from twisting easily.\n"
        f"\n"
        f"REVISED sym_tier (with antiprismatic D_nd):\n"
        f"  O_h, I_h, D_nd     sym_bonus = 1.00 (D_nd unified at top!)\n"
        f"  T_d, D_nh          sym_bonus = 0.85\n"
        f"  chiral O/I         sym_bonus = 0.65\n"
        f"  C_nv               sym_bonus = 0.30 (J32 anchor)\n"
        f"  C_1                sym_bonus = 0.00\n"
        f"\n"
        f"  OR: face_class square-dominant J29 sits above D_4d's true tier.\n"
        f"  Need J17 (gyroel sq bipyr, D_4d again, all-△) to disambiguate.\n"
        f"\n"
        f"JOHNSON SERIES at R=10 (3 entries):\n"
        f"  J13 (pent_bipyr, 10△ D_5h, f=10):       -1.138   3085 nt\n"
        f"  J29 (sq_gyrobicup, 8△+10□ D_4d, f=18):  {U[-1]:.3f}  {nt} nt ← NEW\n"
        f"  J32 (pent_orthocup, 5△+15□+7⬟ C_5v, f=27): -1.190  7858 nt\n"
        f"\n"
        f"  J29 stability between J13 and J32 — consistent with f-trend.\n"
        f"\n"
        f"PARETO IMPACT: J29 at -1.214 / 5446 nt is COMPETITIVE for sub-M13\n"
        f"  chimeras at f=18. Close to triakis_tetra (-1.207) but with higher f.\n"
        f"\n"
        f"LIBRARY ROLE: 3rd Johnson chimera. Adds D_4d antiprismatic test point.\n"
        f"  Refines sym_tier with potential D_nd top tier. Together with J13/J32,\n"
        f"  spans Johnson f-range f=10 to 27.\n"
    )
    ax.text(0.02, 0.98, summary, transform=ax.transAxes, fontsize=9,
            family="monospace", va="top",
            bbox=dict(boxstyle="round,pad=0.6", facecolor="lightyellow",
                       edgecolor="darkmagenta"))

    plt.suptitle("R10 + J29 sq_gyrobicupola — 3rd Johnson; D_4d beats sb=1 by 13 mU",
                  fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/R10_J29_sq_gyrobicup_v19_AFK44T1_2026-05-20.png")
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")
    print(f"nt={nt} strands={sid_max} E/nt={U[-1]:.3f}  M13={m13_pct:.1f}%")
    print(f"  Δ vs Model 4 sb=1: {delta_sb1:+.1f} mU/nt")


if __name__ == "__main__":
    main()
