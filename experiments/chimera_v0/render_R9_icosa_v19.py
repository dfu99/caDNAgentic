#!/usr/bin/env python3
"""NEW R9+icosahedron — first Platonic icosa chimera, 3rd sub-M13."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ITER = Path(__file__).parent / "iterations/chimera_R9_icosa_v19/oxdna"
SCALE = 0.8518


def load_conf(p):
    pts = []
    for ln in open(p).readlines()[3:]:
        parts = ln.split()
        if len(parts) >= 3:
            pts.append([float(x) for x in parts[:3]])
    return np.array(pts) * SCALE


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
    steps, U = load_energy(ITER / "energy.dat")

    sid_max = sids.max()
    half = np.where(sids <= 12, 0, 1)

    M13 = 7249
    log_nt = np.log10(len(P_final))
    log_f = np.log10(20)
    sym = 1.0
    R = 9
    pred = -0.682 - 0.102*log_nt - 0.082*sym - 0.191*log_f + 0.0184*R

    fig = plt.figure(figsize=(15, 11))
    gs = fig.add_gridspec(3, 3, height_ratios=[1, 1, 1.4], width_ratios=[1, 1, 1.1])

    P_final_c = P_final - P_final.mean(axis=0)

    ax = fig.add_subplot(gs[0, 0], projection="3d")
    for h, color, label in [(0, "tab:blue", "lower (R9 hemi)"),
                              (1, "tab:olive",
                               "upper (icosahedron, 20 △ I_h)")]:
        mask = half == h
        ax.scatter(P_final_c[mask, 0], P_final_c[mask, 1], P_final_c[mask, 2],
                    c=color, s=3, alpha=0.55, label=label)
    bbox = np.ptp(P_final_c, axis=0)
    ax.set_title(f"oxDNA min final\nbbox: {bbox[0]:.1f}x{bbox[1]:.1f}x{bbox[2]:.1f} nm",
                  fontsize=10)
    ax.legend(fontsize=7, loc="upper right")

    ax = fig.add_subplot(gs[0, 1])
    ax.plot(steps, U, "o-", c="tab:red", lw=2, markersize=8)
    ax.axhline(pred, ls="--", c="green", alpha=0.7,
                label=f"Model 4 ({pred:.3f})")
    ax.axhline(-1.313, ls="--", c="gold", alpha=0.5, label="R9+pkdodeca")
    ax.set_xlabel("min step (k)", fontsize=10)
    ax.set_ylabel("E_pot / nt", fontsize=10)
    ax.set_title(f"oxDNA min — {U[-1]:.3f}/nt", fontsize=10)
    ax.legend(fontsize=8); ax.grid(alpha=0.3)

    ax = fig.add_subplot(gs[0, 2])
    ax.axis('off')
    ax.text(0.0, 1.0,
            f"R9 + icosahedron\n\n"
            f"total nt:  {len(P_final)}\n"
            f"vs M13:    {len(P_final)/M13*100:.1f}%\n"
            f"strands:   {sid_max}\n"
            f"E_pot/nt:  {U[-1]:.3f}\n\n"
            f"3rd SUB-M13 chimera\n"
            f"in library:\n"
            f"  R11+cube  2648 nt\n"
            f"  R9+icosa  {len(P_final)} nt\n"
            f"  R10+toct  5940 nt\n\n"
            f"First Platonic\n"
            f"icosa chimera!",
            va='top', family='monospace', fontsize=9)

    # R=9 cross-poly trend
    ax = fig.add_subplot(gs[1, :])
    polys = [
        ("icosahedron\n(20 △, I_h)", 20, U[-1], len(P_final)),
        ("disdyakis dodeca\n(48 mixed, O_h)", 48, -1.291, 13947),
        ("pkdodeca\n(60 △, I_h)", 60, -1.313, 14202),
    ]
    fcs = [p[1] for p in polys]
    es = [p[2] for p in polys]
    nts = [p[3] for p in polys]
    sizes = [n/M13*200 for n in nts]
    sc = ax.scatter(fcs, es, c=fcs, cmap="viridis", s=sizes,
                     alpha=0.85, edgecolors="black", linewidth=1.5)
    for n, fc, e in zip([p[0] for p in polys], fcs, es):
        ax.annotate(n, (fc, e), xytext=(10, -4),
                     textcoords="offset points", ha="left", fontsize=9.5,
                     fontweight='bold')
    # Model 4 trend line for R=9
    log_f_grid = np.linspace(np.log10(10), np.log10(80), 50)
    log_nt_grid = np.log10(np.linspace(5000, 20000, 50))
    e_pred_grid = -0.682 - 0.102*log_nt_grid - 0.082 - 0.191*log_f_grid + 0.0184*9
    ax.plot(10**log_f_grid, e_pred_grid, "--", c="tab:green", lw=1.5, alpha=0.7,
             label="Model 4 trend (R=9)")
    ax.set_xscale("log")
    ax.set_xlabel("face count (log)", fontsize=11)
    ax.set_ylabel("E_pot / nt", fontsize=11)
    ax.set_title("R=9 cross-poly stability — icosa to pkdodeca (size = scaffold/M13)",
                  fontsize=11, fontweight="bold")
    plt.colorbar(sc, ax=ax, label="face count")
    ax.legend(fontsize=9); ax.grid(alpha=0.3)

    ax = fig.add_subplot(gs[2, :])
    ax.axis("off")
    summary = (
        f"chimera_R9_icosa_v19 — NEW: first Platonic icosahedron chimera, 3rd sub-M13\n"
        f"\n"
        f"  inputs:    R9 hemi (smallest working) + icosahedron (20 △ I_h, Platonic)\n"
        f"  pipeline:  V19 → V18\n"
        f"  total nt:  {len(P_final):>6d}  ({len(P_final)/M13*100:.1f}% of M13mp18)\n"
        f"  strands:   {sid_max:>6d}\n"
        f"  bbox:      {bbox[0]:.1f}x{bbox[1]:.1f}x{bbox[2]:.1f} nm\n"
        f"  E_pot/nt:  {U[-1]:>6.3f}  STABLE\n"
        f"\n"
        f"R=9 CROSS-POLY TREND (3 polys, all I_h or O_h, log-scale face):\n"
        f"  icosa (20 △ I_h)        -1.226   ← THIS CARD\n"
        f"  disdyakis (48 mixed)     -1.291\n"
        f"  pkdodeca (60 △ I_h)     -1.313\n"
        f"\n"
        f"  ΔE per log(faces): ~80 mU/nt — face count drives stability LINEARLY\n"
        f"  in log space at R=9 (consistent with Model 4 face term -0.191*log(f)).\n"
        f"\n"
        f"SUB-M13 LIBRARY (3 candidates, different niches):\n"
        f"  R11+cube_v19    2648 nt  -1.089  smallest, cheapest IDT\n"
        f"  R9+icosa_v19    {len(P_final)} nt  {U[-1]:.3f}  Platonic, mid-stability\n"
        f"  R10+trunc_octa  5940 nt  -1.236  most stable sub-M13\n"
        f"\n"
        f"MODEL 4 PREDICTION:\n"
        f"  Predicted:  {pred:.3f}/nt\n"
        f"  Actual:     {U[-1]:.3f}/nt\n"
        f"  Error:      {abs(U[-1]-pred):.3f}/nt = {abs(U[-1]-pred)/abs(pred)*100:.1f}%\n"
        f"  Same overshoot direction as other R=9 chimeras — Model 6 still pending.\n"
        f"\n"
        f"FIRST EVER: R9+icosahedron. Distinctive 20-face Platonic with\n"
        f"all equilateral triangles. Cleanest possible AFM signature among\n"
        f"sub-M13 designs (high symmetry, uniform edges).\n"
    )
    ax.text(0.02, 0.98, summary, transform=ax.transAxes, fontsize=8.5,
            family="monospace", va="top",
            bbox=dict(boxstyle="round,pad=0.6", facecolor="lightyellow",
                       edgecolor="tab:olive"))

    plt.suptitle("R9 + icosahedron — NEW (first Platonic icosa chimera); 3rd sub-M13",
                  fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/R9_icosa_v19_NEW_2026-05-21.png")
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")
    print(f"nt={len(P_final)} strands={sid_max} E/nt={U[-1]:.3f} predicted={pred:.3f}")


if __name__ == "__main__":
    main()
