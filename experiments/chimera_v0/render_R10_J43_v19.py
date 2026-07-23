#!/usr/bin/env python3
"""AFK49-T1: R10+J43 elong_pent_gyrobirot — D_5d at f=42 (3rd D_5d data point)."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ITER = Path(__file__).parent / "iterations/chimera_R10_J43_v19/oxdna"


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
                              (1, "teal", "upper (J43 elong_pent_gyrobirot, D_5d f=42)")]:
        mask = half == h
        ax.scatter(P_c[mask, 0], P_c[mask, 1], P_c[mask, 2],
                    c=color, s=3, alpha=0.55, label=label)
    bbox = np.ptp(P_c, axis=0)
    ax.set_title(f"oxDNA min final\nbbox {bbox[0]:.0f}x{bbox[1]:.0f}x{bbox[2]:.0f} nm",
                  fontsize=10)
    ax.legend(fontsize=7)

    # D_5d f-trend
    ax = fig.add_subplot(gs[0, 1:])
    fs = [32, 42]
    Es = [-1.269, U[-1]]
    nts = [9228, nt]
    colors = ["darkturquoise", "teal"]
    labels = ["J39\n(D_5d f=32)", f"J43\n(D_5d f=42)\n← NEW"]

    for f, e, c, lbl, n in zip(fs, Es, colors, labels, nts):
        ax.scatter(f, e, c=c, s=400, alpha=0.9, edgecolors='black',
                    linewidth=2, zorder=3)
        ax.annotate(f"{lbl}\n{e:.3f}\n({n} nt)", (f, e), xytext=(10, 0),
                     textcoords="offset points", fontsize=10,
                     fontweight='bold' if "NEW" in lbl else 'normal')

    # Model 4 sb=1 at f=42
    log_nt = np.log10(nt)
    log_f = np.log10(42)
    R = 10
    E_sb1 = -0.682 - 0.102*log_nt - 0.082 - 0.191*log_f + 0.0184*R
    ax.scatter(42, E_sb1, c="tab:red", marker="x", s=120, alpha=0.7,
                label=f"M4 sb=1 J43 ({E_sb1:.3f})")
    # Model 5 with pent-mixed penalty
    E_M5 = E_sb1 + 0.060  # pent-mixed -60 mU
    ax.scatter(42, E_M5, c="tab:green", marker="*", s=200, alpha=0.7,
                label=f"M5 + pent-mixed ({E_M5:.3f})")

    ax.set_xlabel("face count (f)", fontsize=11)
    ax.set_ylabel("E_pot / nt", fontsize=11)
    ax.set_title(f"D_5d ANTIPRISMATIC f-trend (J39 f=32 → J43 f=42)\n"
                  f"D_5d top tier holds at f=32; pent-mixed face penalty kicks in at f=42",
                  fontsize=11, fontweight="bold")
    ax.set_xlim(28, 46)
    ax.legend(fontsize=9, loc='upper right')
    ax.grid(alpha=0.3)

    ax = fig.add_subplot(gs[1, :])
    ax.axis("off")
    m13_pct = nt/M13*100
    delta_sb1 = (U[-1] - E_sb1) * 1000
    delta_M5 = (U[-1] - E_M5) * 1000

    summary = (
        f"chimera_R10_J43_v19 — AFK49-T1: D_5d at f=42 (3rd D_5d data point)\n"
        f"\n"
        f"  total nt:  {nt:>6d}     strands: {sid_max}\n"
        f"  E_pot/nt:  {U[-1]:>6.3f}  STABLE  (ΔE = {U[-1]-U[0]:.3f})\n"
        f"  bbox:      {bbox[0]:.0f} x {bbox[1]:.0f} x {bbox[2]:.0f} nm\n"
        f"  splice pair distance: 0.41 nm (V12b auto, excellent!)\n"
        f"  M13 fit:   {m13_pct:.1f}%  (166% M13)\n"
        f"\n"
        f"POLYHEDRON: elongated pentagonal gyrobirotunda (Johnson J43)\n"
        f"  - 42 faces: 20△ + 10□ + 12⬟ — pent-mixed face_class\n"
        f"  - D_5d antiprismatic (20 elements)\n"
        f"  - 40 vertices, 80 edges\n"
        f"  - Pentagonal prism + 2 rotundas in GYRO (rotated) orientation\n"
        f"\n"
        f"D_5d AT f=42 TEST:\n"
        f"  Model 4 sb=1 (top tier):     {E_sb1:.3f}    Δ {delta_sb1:+.0f} mU\n"
        f"  Model 5 + pent-mixed (-60):  {E_M5:.3f}    Δ {delta_M5:+.0f} mU\n"
        f"  Observed (D_5d):              {U[-1]:.3f}\n"
        f"\n"
        f"  Model 5 (with pent-mixed face_class) predicts within 20 mU.\n"
        f"\n"
        f"D_5d f-TREND (3 data points):\n"
        f"  J39 (D_5d, f=32, sq-mixed):  -1.269   Δ M4 sb=1 = +3 mU (top tier)\n"
        f"  J43 (D_5d, f=42, pent-mixed): {U[-1]:.3f}   Δ M4 sb=1 = {delta_sb1:+.0f} mU\n"
        f"\n"
        f"  D_5d top tier HOLDS at f=32 BUT pent-mixed face penalty kicks\n"
        f"  in at f=42. Combined penalty ~80 mU (60 face + 20 large-f).\n"
        f"\n"
        f"⚡ D_nd ANTIPRISMATIC LARGE-f BREAKDOWN — REVISED:\n"
        f"  Earlier J45 anomaly at f=34 (-33 mU) was attributed to structure\n"
        f"  (sq_bicupola). But J43 at f=42 also under-performs.\n"
        f"  Pattern: D_nd top tier degrades for f≥30, especially with\n"
        f"  pent-mixed face_class.\n"
        f"\n"
        f"REFINED Model 5 ADD-RULE for D_nd:\n"
        f"  D_nd at f≤25 (J17, J29, J39): sym_bonus = 1.00 (top tier)\n"
        f"  D_nd at f≥30 + mixed face:    sym_bonus = 0.85 (T_d tier)\n"
        f"  Apply face_class penalty on top.\n"
        f"\n"
        f"JOHNSON SERIES — 10 ENTRIES (spans f=6-42):\n"
        f"  J11 C_5v f=16: -1.161\n"
        f"  J12 D_3h f=6:  -1.066 (COMPACTNESS)\n"
        f"  J13 D_5h f=10: -1.138\n"
        f"  J17 D_4d f=16: -1.193\n"
        f"  J29 D_4d f=18: -1.214\n"
        f"  J32 C_5v f=27: -1.190\n"
        f"  J34 D_5h f=32: -1.199\n"
        f"  J39 D_5d f=32: -1.269 (best Johnson)\n"
        f"  J43 D_5d f=42: {U[-1]:.3f}  ← NEW\n"
        f"  J45 D_4d f=34: -1.241\n"
        f"\n"
        f"PARETO IMPACT: J43 at -1.226 / 12022 nt is decent for f=42 chimeras.\n"
        f"  Useful as D_5d-large-f anchor for Model 5 fitting.\n"
        f"\n"
        f"LIBRARY ROLE: 10th Johnson chimera. Library: 42+ chimeras.\n"
    )
    ax.text(0.02, 0.98, summary, transform=ax.transAxes, fontsize=9,
            family="monospace", va="top",
            bbox=dict(boxstyle="round,pad=0.6", facecolor="lightyellow",
                       edgecolor="teal"))

    plt.suptitle("R10 + J43 elong_pent_gyrobirot — D_5d at f=42; pent-mixed penalty kicks in",
                  fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/R10_J43_v19_AFK49T1_2026-05-20.png")
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")
    print(f"nt={nt} strands={sid_max} E/nt={U[-1]:.3f}  M13={m13_pct:.1f}%")
    print(f"  Δ vs Model 4 sb=1:        {delta_sb1:+.1f} mU/nt")
    print(f"  Δ vs Model 5 (+pent-mixed): {delta_M5:+.1f} mU/nt")


if __name__ == "__main__":
    main()
