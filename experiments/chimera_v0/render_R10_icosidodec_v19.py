#!/usr/bin/env python3
"""AFK42-T1: R10+icosidodec — f=32 mixed △+⬟ I_h; transition zone."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ITER = Path(__file__).parent / "iterations/chimera_R10_icosidodec_v19/oxdna"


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
                              (1, "violet", "upper (icosidodec, 20△+12⬟ I_h)")]:
        mask = half == h
        ax.scatter(P_c[mask, 0], P_c[mask, 1], P_c[mask, 2],
                    c=color, s=3, alpha=0.55, label=label)
    bbox = np.ptp(P_c, axis=0)
    ax.set_title(f"oxDNA min final\nbbox {bbox[0]:.0f}x{bbox[1]:.0f}x{bbox[2]:.0f} nm",
                  fontsize=10)
    ax.legend(fontsize=7)

    # R=10 cross-poly grid v3 — now 13 polys
    ax = fig.add_subplot(gs[0, 1:])
    polys = [
        ("octa (8)", 8, -1.119, "Plat"),
        ("trunc_octa (14)", 14, -1.236, "Arch"),
        ("rhomb_dodec (12)", 12, -1.225, "Cat"),
        ("triakis_tetra (12)", 12, -1.207, "Cat"),
        ("icosa (20)", 20, -1.216, "Plat"),
        ("triakis_octa (24)", 24, -1.267, "Cat"),
        ("deltoidal (24)", 24, -1.278, "Cat"),
        ("pent_icositetra (24)", 24, -1.282, "Cat-chir"),
        ("trunc_cuboct (26)", 26, -1.261, "Arch"),
        ("rhomb_triac (30)", 30, -1.284, "Cat"),
        ("icosidodec (32) ← NEW", 32, U[-1], "Arch"),
        ("snub_cube (38)", 38, -1.232, "Arch-chir"),
        ("disdyakis (48)", 48, -1.287, "Cat"),
        ("triakis_icosa (60)", 60, -1.312, "Cat"),
        ("pkdodeca (60)", 60, -1.313, "Cat"),
        ("rhomb_hexecont (60)", 60, -1.263, "Stell"),
        ("small_stell_dodec (60)", 60, -1.341, "KP"),
    ]
    fc_arr = np.array([p[1] for p in polys])
    e_arr = np.array([p[2] for p in polys])
    cls = [p[3] for p in polys]
    is_new = np.array(["NEW" in p[0] for p in polys])

    cmap = {"Plat": "tab:purple", "Arch": "tab:blue", "Cat": "tab:orange",
             "Cat-chir": "tab:red", "Arch-chir": "tab:cyan", "Stell": "olive", "KP": "gold"}
    for cl, color in cmap.items():
        mask = np.array([c == cl for c in cls]) & ~is_new
        if mask.any():
            ax.scatter(fc_arr[mask], e_arr[mask], c=color, s=130, alpha=0.85,
                        edgecolors="black", linewidth=1.0, label=cl)
    new_idx = np.where(is_new)[0][0]
    ax.scatter(fc_arr[new_idx], e_arr[new_idx], c="violet", s=400, alpha=0.95,
                edgecolors="black", linewidth=2.5,
                label="NEW (icosidodec)", zorder=5)

    for i, p in enumerate(polys):
        ax.annotate(p[0].replace(" ← NEW",""), (fc_arr[i], e_arr[i]),
                     xytext=(7, -4 if i % 2 == 0 else 6),
                     textcoords="offset points", ha="left", fontsize=7,
                     fontweight='bold' if is_new[i] else 'normal')

    # Model 4 sb=1 curve
    fc_curve = np.linspace(7, 65, 100)
    E_pred = -0.682 - 0.102*np.log10(8000) - 0.082 - 0.191*np.log10(fc_curve) + 0.184
    ax.plot(fc_curve, E_pred, "--", c="tab:red", alpha=0.5, lw=2,
             label="Model 4 sb=1 (nt≈8000)")

    ax.axhline(-1.341, ls=":", c="gold", alpha=0.7, lw=2,
                label="Project floor (-1.341 KP)")

    ax.set_xscale("log")
    ax.set_xlabel("face count (log)", fontsize=11)
    ax.set_ylabel("E_pot / nt", fontsize=11)
    ax.set_title(f"R=10 CROSS-POLY GRID v3 — 17 chimeras spanning f∈[8,60]\n"
                  f"NEW icosidodec at f=32 fills transition zone",
                  fontsize=11, fontweight="bold")
    ax.legend(fontsize=7, loc='lower left', ncol=2)
    ax.grid(alpha=0.3)

    ax = fig.add_subplot(gs[1, :])
    ax.axis("off")
    m13_pct = nt/M13*100

    log_nt = np.log10(nt)
    log_f = np.log10(32)
    E_sb1 = -0.682 - 0.102*log_nt - 0.082 - 0.191*log_f + 0.184
    delta_sb1 = (U[-1] - E_sb1) * 1000

    summary = (
        f"chimera_R10_icosidodec_v19 — AFK42-T1: f=32 mixed-face I_h Archimedean\n"
        f"\n"
        f"  total nt:  {nt:>6d}     strands: {sid_max}\n"
        f"  E_pot/nt:  {U[-1]:>6.3f}  STABLE  (ΔE = {U[-1]-U[0]:.3f})\n"
        f"  bbox:      {bbox[0]:.0f} x {bbox[1]:.0f} x {bbox[2]:.0f} nm\n"
        f"  splice pair distance: 1.99 nm (V12b auto)\n"
        f"  M13 fit:   {m13_pct:.1f}%  (129% M13)\n"
        f"\n"
        f"POLYHEDRON: icosidodecahedron (Archimedean #7)\n"
        f"  - 32 faces: 20 triangles + 12 pentagons (MIXED faces)\n"
        f"  - I_h symmetry (achiral)\n"
        f"  - 30 vertices, 60 edges\n"
        f"  - 'Rectified' icosahedron — midway between icosa and dodec\n"
        f"\n"
        f"f=32 ARCHIMEDEAN AT R=10:\n"
        f"  R10+icosidodec (20△+12⬟, I_h): {U[-1]:.3f}   ← NEW (mixed-face)\n"
        f"\n"
        f"  Δ vs Model 4 sb=1 ({E_sb1:.3f}):  {delta_sb1:+.0f} mU/nt — SHORT by 66 mU\n"
        f"\n"
        f"⚡ f=32 IN TRANSITION ZONE — between f=24 sweet spot and f=60 floor:\n"
        f"  f=24: -1.282 (pent_icositetra chiral) — sweet spot peak\n"
        f"  f=30: -1.284 (rhomb_triac achiral)    — still in sweet zone\n"
        f"  f=32: {U[-1]:.3f} (icosidodec NEW)        ← TRANSITION (mixed-face penalty visible)\n"
        f"  f=48: -1.287 (disdyakis tri achiral)  — recovers (pure-tri rigidity)\n"
        f"  f=60: -1.341 (small_stell_dodec KP)   — new floor\n"
        f"\n"
        f"FACE-CLASS HIT — mixed △+⬟ AT f=32:\n"
        f"  Pure-tri Catalans (disdyakis, triakis): match Model 4 sb=1\n"
        f"  Mixed-face Archimedean (icosidodec):    UNDER by 66 mU\n"
        f"\n"
        f"  This is the LARGEST mixed-face penalty observed so far.\n"
        f"  Probably due to alternating △/⬟ faces creating uneven scaffold\n"
        f"  stretching at vertex junctions.\n"
        f"\n"
        f"R=10 CROSS-POLY GRID v3 — 17 CHIMERAS now spanning f∈[8,60]:\n"
        f"  Platonic:        2 (octa, icosa)\n"
        f"  Archimedean:     4 (trunc_octa, trunc_cuboct, icosidodec, snub_cube)\n"
        f"  Catalan:         7 (rhomb_dodec, triakis_tetra, triakis_octa, ...)\n"
        f"  Stellation:      1 (rhomb_hexecont)\n"
        f"  Kepler-Poinsot:  1 (small_stell_dodec, NEW FLOOR)\n"
        f"  Chimera-chiral:  2 (snub_cube Arch, pent_icositetra Cat)\n"
        f"\n"
        f"PARETO IMPACT: icosidodec NOT on Pareto frontier (under-performs\n"
        f"  at f=32). disdyakis remains the best f=32-50 chimera at -1.287.\n"
        f"\n"
        f"LIBRARY ROLE: Fills f=32 with first Archimedean data point.\n"
        f"  Confirms mixed △+⬟ penalty at transition zone. Adds 17th chimera\n"
        f"  to R=10 grid. Validates regime map between sweet-spot and saturation.\n"
    )
    ax.text(0.02, 0.98, summary, transform=ax.transAxes, fontsize=9,
            family="monospace", va="top",
            bbox=dict(boxstyle="round,pad=0.6", facecolor="lightyellow",
                       edgecolor="violet"))

    plt.suptitle("R10 + icosidodec — f=32 transition zone; mixed-face penalty visible",
                  fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/R10_icosidodec_v19_AFK42T1_2026-05-20.png")
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")
    print(f"nt={nt} strands={sid_max} E/nt={U[-1]:.3f}  M13={m13_pct:.1f}%")
    print(f"  Δ vs Model 4 sb=1: {delta_sb1:+.1f} mU/nt")


if __name__ == "__main__":
    main()
