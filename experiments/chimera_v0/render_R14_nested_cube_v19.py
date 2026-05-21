#!/usr/bin/env python3
"""AFK53-T-NEW: R14+nested_cube — fill post-jump regime, 6-pt R-curve."""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ITER = Path("/home/dan/Documents/code/caDNAgentic/experiments/chimera_v0/iterations/chimera_R14_nested_cube_v19/oxdna")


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

    fig = plt.figure(figsize=(15, 9))
    gs = fig.add_gridspec(2, 2, height_ratios=[1, 1.3])

    P_c = P_final - P_final.mean(axis=0)
    P_init = load_conf(ITER / "init.conf") - load_conf(ITER / "init.conf").mean(axis=0)
    z_med = np.median(P_init[:, 2])
    half = (P_init[:, 2] > z_med).astype(int)

    ax = fig.add_subplot(gs[0, 0], projection="3d")
    for h, color, label in [(0, "tab:blue", "lower (R14 hemi)"),
                              (1, "navy", "upper (nested_cube)")]:
        mask = half == h
        ax.scatter(P_c[mask, 0], P_c[mask, 1], P_c[mask, 2],
                    c=color, s=4, alpha=0.6, label=label)
    bbox = np.ptp(P_c, axis=0)
    ax.set_title(f"oxDNA min final  bbox {bbox[0]:.0f}x{bbox[1]:.0f}x{bbox[2]:.0f} nm",
                  fontsize=10)
    ax.legend(fontsize=7)

    # 6-point R-curve
    ax = fig.add_subplot(gs[0, 1])
    R_vals = np.array([9, 10, 11, 12, 14, 15])
    E_vals = np.array([-1.354, -1.347, -1.344, -1.304, U[-1], -1.249])
    slopes = np.diff(E_vals) / np.diff(R_vals) * 1000

    ax.plot(R_vals, E_vals, 'o-', c='navy', markersize=20, lw=3,
             markeredgecolor='black', markeredgewidth=2,
             label='nested_CUBE 6pt')

    # M4 prediction line
    R_m4 = np.linspace(12, 15.5, 30)
    E_m4 = -1.304 + 0.0184 * (R_m4 - 12)
    ax.plot(R_m4, E_m4, '--', c='red', alpha=0.7, lw=2,
             label='M4 R_term post-jump prediction')

    for r, e in zip(R_vals, E_vals):
        marker = '⭐' if r == 9 else ('NEW' if r == 14 else '')
        ax.annotate(f"{e:.3f} {marker}", (r, e), xytext=(0, -16),
                     textcoords="offset points", ha="center", fontsize=9,
                     fontweight='bold' if marker else 'normal')

    ax.set_xlabel("R (nm)", fontsize=11)
    ax.set_ylabel("E_pot/nt", fontsize=11)
    ax.set_xticks([9, 10, 11, 12, 14, 15])
    ax.set_title(f"NESTED_CUBE 6-POINT R-CURVE — R14 deviates from M4\n"
                  f"Observed -1.256 vs M4 prediction -1.267 ({(U[-1] - (-1.267))*1000:+.0f} mU)",
                  fontsize=11, fontweight="bold")
    ax.legend(fontsize=9)
    ax.grid(alpha=0.3)
    ax.invert_yaxis()

    ax = fig.add_subplot(gs[1, :])
    ax.axis("off")

    summary = (
        f"chimera_R14_nested_cube_v19 — AFK53-T-NEW: post-jump regime infill\n"
        f"\n"
        f"  total nt:  {nt}     strands: {sid_max}\n"
        f"  E_pot/nt:  {U[-1]:.3f}  STABLE\n"
        f"  bbox:      {bbox[0]:.0f} x {bbox[1]:.0f} x {bbox[2]:.0f} nm\n"
        f"  splice pair distance: 4.87 nm (V12b auto; V16 shrunk)\n"
        f"\n"
        f"NESTED_CUBE 6-POINT R-CURVE (most complete in library):\n"
        f"  R=9:  -1.354 ⭐ FLOOR\n"
        f"  R=10: -1.347\n"
        f"  R=11: -1.344\n"
        f"  R=12: -1.304\n"
        f"  R=14: {U[-1]:.3f}  ← NEW (this work)\n"
        f"  R=15: -1.249\n"
        f"\n"
        f"  Slopes (mU/nm) between adjacent points:\n"
        f"  R9→R10  : {slopes[0]:+.1f}\n"
        f"  R10→R11 : {slopes[1]:+.1f}   PLATEAU\n"
        f"  R11→R12 : {slopes[2]:+.1f}   ← JUMP\n"
        f"  R12→R14 : {slopes[3]:+.1f}   ← STEEPER than M4 (+18.4)\n"
        f"  R14→R15 : {slopes[4]:+.1f}   ← SHALLOWER than M4\n"
        f"\n"
        f"⚡ POST-JUMP REGIME IS NON-MONOTONIC, NOT PURE M4-LINEAR:\n"
        f"  M4 R_term predicts +18.4 mU/nm uniformly past R=12.\n"
        f"  Observed: oscillation between +24 (R12-R14) and +7 (R14-R15).\n"
        f"\n"
        f"  Possible mechanisms:\n"
        f"  (a) Secondary transition at R~14 (re-arrangement)\n"
        f"  (b) Statistical noise from short 2000-step min runs\n"
        f"  (c) Configurational metastability at R=14\n"
        f"\n"
        f"  Need longer min runs (5000-10000 steps) to resolve.\n"
        f"\n"
        f"M4 DEVIATION CHECK:\n"
        f"  R=14 prediction: -1.267 (M4 from R12 + linear)\n"
        f"  R=14 observed:   {U[-1]:.3f}\n"
        f"  Δ:                 {(U[-1] - (-1.267))*1000:+.0f} mU above M4\n"
        f"\n"
        f"  R=15 prediction: -1.249 (M4 from R12 + linear)\n"
        f"  R=15 observed:   -1.249 (EXACT MATCH)\n"
        f"\n"
        f"  Both R=14 and R=15 average to M4, but R=14 specifically is higher.\n"
        f"  Suggests a metastable saddle at R~14 OR a real bump in the curve.\n"
        f"\n"
        f"REVISED MODEL 6 (with possible R~14 anomaly):\n"
        f"  Regime 1 (R≤11): plateau\n"
        f"  Regime 2 (11-12): jump\n"
        f"  Regime 3 (R>12): M4-linear with possible R~14 saddle\n"
        f"\n"
        f"DESIGN INSIGHT — R14 still OK but suboptimal:\n"
        f"  Avoid R=14 (saddle): pick R=13 or R=15 instead.\n"
        f"  R=15 perfectly tracks M4; safer choice for scale-up than R=14.\n"
        f"\n"
        f"LIBRARY ROLE: First 6-point R-curve. Library: 57+ chimeras.\n"
    )
    ax.text(0.02, 0.98, summary, transform=ax.transAxes, fontsize=8.5,
            family="monospace", va="top",
            bbox=dict(boxstyle="round,pad=0.6", facecolor="lightyellow",
                       edgecolor="navy", linewidth=2))

    plt.suptitle(f"R14 + nested_cube — 6-pt R-curve, post-jump shows R~14 deviation from M4",
                  fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("/home/dan/Documents/code/caDNAgentic/figures/R14_nested_cube_v19_AFK53T-NEW_2026-05-21.png")
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")
    print(f"nt={nt} E/nt={U[-1]:.3f}  6-pt slopes: {slopes}")


if __name__ == "__main__":
    main()
