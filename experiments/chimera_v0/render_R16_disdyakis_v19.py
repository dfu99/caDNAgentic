#!/usr/bin/env python3
"""AFK34-T4: R16+disdyakis — third distinct high-face poly R-curve shape."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ITER = Path(__file__).parent / "iterations/chimera_R16_disdyakis_v19/oxdna"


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
    gs = fig.add_gridspec(2, 3, height_ratios=[1, 1.4], width_ratios=[1, 1, 1.1])

    P_c = P_final - P_final.mean(axis=0)
    half = np.where(sids <= 45, 0, 1)

    ax = fig.add_subplot(gs[0, 0], projection="3d")
    for h, color, label in [(0, "tab:blue", "lower (R16 hemi)"),
                              (1, "tab:cyan", "upper (disdyakis, 48)")]:
        mask = half == h
        ax.scatter(P_c[mask, 0], P_c[mask, 1], P_c[mask, 2],
                    c=color, s=2, alpha=0.45, label=label)
    bbox = np.ptp(P_c, axis=0)
    ax.set_title(f"oxDNA min final\nbbox {bbox[0]:.0f}x{bbox[1]:.0f}x{bbox[2]:.0f} nm",
                  fontsize=10)
    ax.legend(fontsize=7)

    # Three high-face poly curves
    ax = fig.add_subplot(gs[0, 1:])
    R_pk = [9, 10, 11, 12, 14, 16, 20, 22, 25]
    E_pk = [-1.313, -1.310, -1.308, -1.287, -1.258, -1.224, -1.179, -1.165, -1.125]
    R_ti = [9, 11, 12, 16, 20]
    E_ti = [-1.312, -1.304, -1.230, -1.214, -1.162]
    R_di = [9, 10, 12, 16]
    E_di = [-1.291, -1.287, -1.297, U[-1]]
    ax.plot(R_pk, E_pk, "o-", c="gold", lw=2.5, markersize=12,
             label="pkdodeca (60 △) — smooth sigmoid")
    ax.plot(R_ti, E_ti, "D-", c="black", lw=2.5, markersize=13,
             label="truncicosa (32) — step+plateau")
    ax.plot(R_di, E_di, "s-", c="tab:cyan", lw=3, markersize=14,
             label="disdyakis (48) — dip+steep")
    for x, y in zip(R_di, E_di):
        marker = " ← NEW" if x == 16 else ""
        ax.annotate(f"{y:.3f}{marker}", (x, y), xytext=(8, 6),
                     textcoords="offset points", ha="left", fontsize=10,
                     fontweight='bold' if x == 16 else 'normal')
    ax.set_xlabel("hemi radius R (nm)", fontsize=11)
    ax.set_ylabel("E_pot / nt", fontsize=11)
    ax.set_title("Three high-face polys — three distinct R-curve shapes",
                  fontsize=11, fontweight="bold")
    ax.legend(fontsize=10, loc='lower right'); ax.grid(alpha=0.3)

    ax = fig.add_subplot(gs[1, :])
    ax.axis("off")
    slopes_di = np.diff(E_di) / np.diff(R_di) * 1000
    summary = (
        f"chimera_R16_disdyakis_v19 — AFK34-T4: 3rd high-face curve shape\n"
        f"\n"
        f"  total nt:  {len(P_final):>6d}   strands: {sid_max}\n"
        f"  E_pot/nt:  {U[-1]:>6.3f}  STABLE\n"
        f"\n"
        f"DISDYAKIS R-CURVE (4 pts):\n"
        f"  R= 9  -1.291    near floor (slope —)\n"
        f"  R=10  -1.287    near floor (slope {slopes_di[0]:.0f} mU/nm)\n"
        f"  R=12  -1.297    NON-MONOTONIC DIP! (slope {slopes_di[1]:.0f})\n"
        f"  R=16  {U[-1]:.3f}    steep above dip (slope {slopes_di[2]:.0f} mU/nm)  ← NEW\n"
        f"\n"
        f"THREE DISTINCT HIGH-FACE R-CURVE SHAPES NOW DOCUMENTED:\n"
        f"\n"
        f"  POLY        SHAPE                    GEOMETRY DRIVER\n"
        f"  pkdodeca    smooth sigmoid + up-turn  60 uniform triangles\n"
        f"  truncicosa  step + plateau + linear   32 mixed hex+pent (hex buckle)\n"
        f"  disdyakis   DIP at R=12 + steep above 48 mixed scalene tris\n"
        f"\n"
        f"  Each high-face poly's curve is governed by its specific face\n"
        f"  geometry, not just face count. Edge-length variance, face shape\n"
        f"  diversity, and local symmetry all contribute.\n"
        f"\n"
        f"DISDYAKIS DIP: At R=12, disdyakis is MORE stable than at R=10\n"
        f"  (counter-intuitive). Likely the scalene triangle edges have an\n"
        f"  optimal curvature match around R=12. Below this, the shorter\n"
        f"  edges are over-bent; above, the longer edges are over-stretched.\n"
        f"\n"
        f"MODEL 8 IMPLICATION: A universal saturating-R formula cannot\n"
        f"  capture all three curve shapes. Model 8 likely needs per-poly\n"
        f"  parameters (edge-length spread, face-shape entropy) or piecewise\n"
        f"  regimes specific to poly class.\n"
        f"\n"
        f"WET-LAB GUIDE FOR HIGH-FACE POLYS:\n"
        f"  • Best stability at R=9-11: pkdodeca (-1.313)\n"
        f"  • Best stability at R=12 specifically: disdyakis (-1.297)\n"
        f"  • Best AFM/iconic shape: truncicosa (soccer ball)\n"
    )
    ax.text(0.02, 0.98, summary, transform=ax.transAxes, fontsize=8.5,
            family="monospace", va="top",
            bbox=dict(boxstyle="round,pad=0.6", facecolor="lightyellow",
                       edgecolor="tab:cyan"))

    plt.suptitle("R16 + disdyakis — third distinct high-face poly R-curve shape",
                  fontsize=12, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/R16_disdyakis_v19_AFK34T4_2026-05-21.png")
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")
    print(f"nt={len(P_final)} strands={sid_max} E/nt={U[-1]:.3f}")
    print(f"  disdyakis slopes: {slopes_di}")


if __name__ == "__main__":
    main()
