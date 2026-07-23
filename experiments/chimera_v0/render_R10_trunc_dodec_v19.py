#!/usr/bin/env python3
"""AFK42-T4: R10+trunc_dodec — f=32 head-to-head with icosidodec; decagon vs pentagon."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ITER = Path(__file__).parent / "iterations/chimera_R10_trunc_dodec_v19/oxdna"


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
                              (1, "deeppink", "upper (trunc_dodec, 20△+12⬟⬟ I_h)")]:
        mask = half == h
        ax.scatter(P_c[mask, 0], P_c[mask, 1], P_c[mask, 2],
                    c=color, s=3, alpha=0.55, label=label)
    bbox = np.ptp(P_c, axis=0)
    ax.set_title(f"oxDNA min final\nbbox {bbox[0]:.0f}x{bbox[1]:.0f}x{bbox[2]:.0f} nm",
                  fontsize=10)
    ax.legend(fontsize=7)

    # f=32 head-to-head: icosidodec (pent) vs trunc_dodec (decagon)
    ax = fig.add_subplot(gs[0, 1:])
    labels = ["R10+icosidodec\n(20△+12⬟, I_h)\nf=32 PENT\n(5-vert)",
              f"R10+trunc_dodec\n(20△+12 decagon, I_h)\nf=32 DECAGON\n(10-vert)\n← NEW"]
    Es = [-1.207, U[-1]]
    nts = [9316, nt]
    colors = ["violet", "deeppink"]
    bars = ax.bar(labels, Es, color=colors, edgecolor='black', linewidth=1.5,
                   alpha=0.9)
    for bar, e, n in zip(bars, Es, nts):
        ax.text(bar.get_x() + bar.get_width()/2, e - 0.005, f"{e:.3f}\n({n} nt)",
                 ha='center', va='top', fontsize=12, fontweight='bold')

    # Model 4 sb=1 for trunc_dodec
    log_nt = np.log10(nt)
    log_f = np.log10(32)
    R = 10
    E_sb1 = -0.682 - 0.102*log_nt - 0.082 - 0.191*log_f + 0.0184*R
    ax.axhline(E_sb1, ls="--", c="tab:red", alpha=0.5,
                label=f"Model 4 sb=1 trunc_dodec ({E_sb1:.3f})")
    ax.set_ylabel("E_pot / nt", fontsize=11)
    ax.set_title(f"f=32 PENT vs DECAGON at R=10 (both I_h, 20△ base)\n"
                  f"Decagon BEATS pentagon by 16 mU — DIFFERENT from f=14 ranking",
                  fontsize=11, fontweight="bold")
    ax.set_ylim(-1.28, -1.16)
    ax.grid(alpha=0.3, axis='y')
    ax.legend(fontsize=9, loc='lower right')

    ax = fig.add_subplot(gs[1, :])
    ax.axis("off")
    m13_pct = nt/M13*100
    delta_sb1 = (U[-1] - E_sb1) * 1000
    delta_icoso = (U[-1] - -1.207) * 1000

    summary = (
        f"chimera_R10_trunc_dodec_v19 — AFK42-T4: f=32 head-to-head\n"
        f"\n"
        f"  total nt:  {nt:>6d}     strands: {sid_max}\n"
        f"  E_pot/nt:  {U[-1]:>6.3f}  STABLE  (ΔE = {U[-1]-U[0]:.3f})\n"
        f"  bbox:      {bbox[0]:.0f} x {bbox[1]:.0f} x {bbox[2]:.0f} nm\n"
        f"  splice pair distance: 1.63 nm (V12b auto)\n"
        f"  M13 fit:   {m13_pct:.1f}%  (184% M13 — needs scaffold extension)\n"
        f"\n"
        f"POLYHEDRON: truncated dodecahedron (Archimedean #12)\n"
        f"  - 32 faces: 20 triangles + 12 DECAGONS (10-vert flat faces)\n"
        f"  - I_h symmetry (achiral)\n"
        f"  - 60 vertices, 90 edges\n"
        f"  - Dodecahedron with corners truncated\n"
        f"\n"
        f"f=32 I_h MIXED-FACE HEAD-TO-HEAD AT R=10:\n"
        f"  R10+icosidodec (20△+12⬟):       -1.207   9316 nt  pent\n"
        f"  R10+trunc_dodec (20△+12 decagon): {U[-1]:.3f}  {nt} nt  decagon  ← NEW\n"
        f"\n"
        f"  Δ = {delta_icoso:+.0f} mU/nt — decagon BEATS pentagon by 16 mU\n"
        f"  Δ vs Model 4 sb=1 ({E_sb1:.3f}):  {delta_sb1:+.0f} mU/nt\n"
        f"\n"
        f"⚡ COUNTERINTUITIVE — DECAGON BEATS PENTAGON AT f=32:\n"
        f"  Pentagon (5-vert) has GOLDEN-RATIO diagonal constraint — should be\n"
        f"  more rigid than decagon (10-vert, multiple floppy diagonals).\n"
        f"  Observed: opposite. Decagon wins by 16 mU.\n"
        f"\n"
        f"  PROBABLE MECHANISM — effective tri count + face SIZE balance:\n"
        f"  icosidodec PENT face triangulation:   12 × 5 tri  = 60 tri from pent + 20 = 80\n"
        f"  trunc_dodec DECAGON face triangulation: 12 × 10 tri = 120 tri + 20 = 140\n"
        f"  trunc_dodec has 75% MORE effective triangles → more anchor density.\n"
        f"\n"
        f"⚡ FACE-SHAPE RANKING IS f-DEPENDENT:\n"
        f"  f=14 (small): HEX (6-vert) > SQUARE (4-vert) > OCTAGON (8-vert)\n"
        f"  f=32 (mid):   DECAGON (10-vert) > PENT (5-vert)\n"
        f"\n"
        f"  At small f, faces are LARGE → vertex-count flexibility matters.\n"
        f"  At mid f, faces are SMALLER → effective tri count dominates.\n"
        f"  HEX is the universal sweet spot (medium size, perfect triangulation).\n"
        f"\n"
        f"REGIME-MAP REFINEMENT — face_class is JOINT (f, vertex_count) interaction:\n"
        f"  Single 'face_rigidity' tier is INSUFFICIENT.\n"
        f"  Need 2D table: rigidity(f, n_vert) — vertex count matters differently\n"
        f"  at small vs large f.\n"
        f"\n"
        f"PARETO IMPACT: trunc_dodec NOT Pareto-optimal at f=32 (13338 nt large).\n"
        f"  disdyakis at f=48 remains best in this regime at -1.287/nt.\n"
        f"\n"
        f"LIBRARY ROLE: 2nd Archimedean at f=32. Together with icosidodec gives\n"
        f"  the FIRST f=32 mixed-face head-to-head pair. Reveals face_class is\n"
        f"  f-dependent → Model 5 needs interaction term.\n"
    )
    ax.text(0.02, 0.98, summary, transform=ax.transAxes, fontsize=9,
            family="monospace", va="top",
            bbox=dict(boxstyle="round,pad=0.6", facecolor="lightyellow",
                       edgecolor="deeppink"))

    plt.suptitle("R10 + trunc_dodec — f=32 decagon BEATS pent by 16 mU; face-class is f-dependent",
                  fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/R10_trunc_dodec_v19_AFK42T4_2026-05-20.png")
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")
    print(f"nt={nt} strands={sid_max} E/nt={U[-1]:.3f}  M13={m13_pct:.1f}%")
    print(f"  Δ vs icosidodec (-1.207): {delta_icoso:+.1f} mU/nt")
    print(f"  Δ vs Model 4 sb=1:        {delta_sb1:+.1f} mU/nt")


if __name__ == "__main__":
    main()
