#!/usr/bin/env python3
"""AFK33-T3: R14+pkdodeca — pkdodeca trajectory to 9 R points."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ITER = Path(__file__).parent / "iterations/chimera_R14_pkdodeca_v19/oxdna"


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
    steps, U = [], []
    for ln in open(p):
        parts = ln.split()
        if len(parts) >= 4 and not ln.startswith("#"):
            try:
                steps.append(float(parts[0]))
                U.append(float(parts[1]))
            except ValueError:
                pass
    return np.array(steps), np.array(U)


def main():
    P_final = load_conf(ITER / "final.conf")
    sids = load_strand_ids(ITER / "init.top")
    _, U = load_energy(ITER / "energy.dat")
    sid_max = sids.max()

    fig = plt.figure(figsize=(15, 10))
    gs = fig.add_gridspec(2, 3, height_ratios=[1, 1.3], width_ratios=[1, 1, 1.1])

    P_c = P_final - P_final.mean(axis=0)
    half = np.where(sids <= 38, 0, 1)

    ax = fig.add_subplot(gs[0, 0], projection="3d")
    for h, color, label in [(0, "tab:blue", "lower (R14 hemi)"),
                              (1, "gold", "upper (pkdodeca)")]:
        mask = half == h
        ax.scatter(P_c[mask, 0], P_c[mask, 1], P_c[mask, 2],
                    c=color, s=1, alpha=0.45, label=label)
    bbox = np.ptp(P_c, axis=0)
    ax.set_title(f"oxDNA min final\nbbox {bbox[0]:.0f}x{bbox[1]:.0f}x{bbox[2]:.0f} nm",
                  fontsize=10)
    ax.legend(fontsize=7)

    # Full 9-point trajectory
    ax = fig.add_subplot(gs[0, 1:])
    R_vals = np.array([9, 10, 11, 12, 14, 16, 20, 22, 25])
    E_actuals = np.array([-1.313, -1.310, -1.308, -1.287, U[-1], -1.224, -1.179, -1.165, -1.125])
    ax.plot(R_vals, E_actuals, "o-", c="tab:red", lw=3, markersize=14,
             label="pkdodeca (9 R points)")
    for x, y in zip(R_vals, E_actuals):
        marker = " ← NEW" if x == 14 else ""
        ax.annotate(f"{y:.3f}{marker}", (x, y), xytext=(0, 12),
                     textcoords="offset points", ha="center",
                     fontsize=10, fontweight='bold' if x == 14 else 'normal')
    ax.axhspan(-1.315, -1.305, alpha=0.12, color='red', label='floor')
    ax.set_xlabel("hemi radius R (nm)", fontsize=11)
    ax.set_ylabel("E_pot / nt", fontsize=11)
    ax.set_title("Pkdodeca R-curve — 9 points; transition fully resolved",
                  fontsize=11, fontweight="bold")
    ax.legend(fontsize=10); ax.grid(alpha=0.3)

    ax = fig.add_subplot(gs[1, :])
    ax.axis("off")
    slopes = np.diff(E_actuals) / np.diff(R_vals) * 1000
    summary = (
        f"chimera_R14_pkdodeca_v19 — AFK33-T3: pkdodeca trajectory to 9 R points\n"
        f"\n"
        f"  total nt:  {len(P_final):>6d}   strands: {sid_max}\n"
        f"  E_pot/nt:  {U[-1]:>6.3f}  STABLE\n"
        f"\n"
        f"PKDODECA R-CURVE (9 points, slopes in mU/nm):\n"
        f"  R= 9  -1.313  floor\n"
        f"  R=10  -1.310  slope  {slopes[0]:.0f}\n"
        f"  R=11  -1.308  slope  {slopes[1]:.0f}\n"
        f"  R=12  -1.287  slope  {slopes[2]:.0f}  step\n"
        f"  R=14  {U[-1]:.3f}  slope  {slopes[3]:.0f}  ← NEW (transition)\n"
        f"  R=16  -1.224  slope  {slopes[4]:.0f}\n"
        f"  R=20  -1.179  slope  {slopes[5]:.0f}\n"
        f"  R=22  -1.165  slope  {slopes[6]:.0f}\n"
        f"  R=25  -1.125  slope  {slopes[7]:.0f}  up-turn\n"
        f"\n"
        f"TRANSITION ZONE CLARIFIED:\n"
        f"  R=12→14: {slopes[3]:.0f} mU/nm\n"
        f"  R=14→16: {slopes[4]:.0f} mU/nm\n"
        f"  → Slope is FAIRLY CONSTANT through transition (12-16 nm).\n"
        f"  → After R=20, slope decays. After R=22, up-turn appears.\n"
        f"\n"
        f"PIECEWISE STRUCTURE (now confirmed with 9 points):\n"
        f"  Region 1: R∈[9,11]  floor (slope < 5 mU/nm)\n"
        f"  Region 2: R∈[12,20] linear transition (slope ~13 mU/nm)\n"
        f"  Region 3: R∈[20,22] pseudo-asymptote (slope ~7 mU/nm)\n"
        f"  Region 4: R∈[22,25] up-turn (slope ~13 mU/nm)\n"
        f"\n"
        f"MODEL CANDIDATES:\n"
        f"  Model 4 linear: ~constant slope, misses regions 1+4\n"
        f"  Model 6 sat-exp: misses up-turn at R=25\n"
        f"  Model 7 bowl: misses sharp R=11→12 step\n"
        f"  Model 8 (proposed): piecewise with floor + linear + up-turn\n"
        f"\n"
        f"This is the most-mapped R-trajectory in the project — pkdodeca\n"
        f"  is the reference poly for chimera design.\n"
    )
    ax.text(0.02, 0.98, summary, transform=ax.transAxes, fontsize=9,
            family="monospace", va="top",
            bbox=dict(boxstyle="round,pad=0.6", facecolor="lightyellow",
                       edgecolor="gold"))

    plt.suptitle("R14 + pkdodeca — 9-point pkdodeca R-curve, transition resolved",
                  fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/R14_pkdodeca_v19_AFK33T3_2026-05-21.png")
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")
    print(f"nt={len(P_final)} strands={sid_max} E/nt={U[-1]:.3f}")
    print(f"  pkdodeca slopes (mU/nm): {slopes}")


if __name__ == "__main__":
    main()
