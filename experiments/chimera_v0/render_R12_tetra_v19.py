#!/usr/bin/env python3
"""NEW R12+tetrahedron — extreme low face count, 7-poly R=12 grid."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ITER = Path(__file__).parent / "iterations/chimera_R12_tetra_v19/oxdna"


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
    steps, U = load_energy(ITER / "energy.dat")
    sid_max = sids.max()
    half = np.where(sids <= 16, 0, 1)

    log_nt = np.log10(len(P_final))
    log_f = np.log10(4)
    pred_m4 = -0.682 - 0.102*log_nt - 0.082*1 - 0.191*log_f + 0.0184*12

    fig = plt.figure(figsize=(15, 12))
    gs = fig.add_gridspec(3, 3, height_ratios=[1, 1, 1.5], width_ratios=[1, 1, 1.1])

    P_c = P_final - P_final.mean(axis=0)

    ax = fig.add_subplot(gs[0, 0], projection="3d")
    for h, color, label in [(0, "tab:blue", "lower (R12 hemi)"),
                              (1, "magenta",
                               "upper (tetra, 4 △ T_d — SIMPLEST)")]:
        mask = half == h
        ax.scatter(P_c[mask, 0], P_c[mask, 1], P_c[mask, 2],
                    c=color, s=4, alpha=0.6, label=label)
    bbox = np.ptp(P_c, axis=0)
    ax.set_title(f"oxDNA min final\nbbox: {bbox[0]:.1f}x{bbox[1]:.1f}x{bbox[2]:.1f} nm",
                  fontsize=10)
    ax.legend(fontsize=7, loc="upper right")

    ax = fig.add_subplot(gs[0, 1])
    ax.plot(steps, U, "o-", c="tab:red", lw=2, markersize=8)
    ax.axhline(pred_m4, ls="--", c="green", alpha=0.7,
                label=f"Model 4 ({pred_m4:.3f})")
    ax.axhline(-0.5, ls=":", c="gray", alpha=0.6, label="stable threshold")
    ax.set_xlabel("min step (k)", fontsize=10)
    ax.set_ylabel("E_pot / nt", fontsize=10)
    ax.set_title(f"oxDNA min — {U[-1]:.3f}/nt (BARELY STABLE)", fontsize=10)
    ax.legend(fontsize=8); ax.grid(alpha=0.3)

    ax = fig.add_subplot(gs[0, 2])
    ax.axis('off')
    ax.text(0.0, 1.0,
            f"R12 + tetrahedron\n\n"
            f"total nt:  {len(P_final)}\n"
            f"strands:   {sid_max}\n"
            f"E_pot/nt:  {U[-1]:.3f}\n"
            f"pred:      {pred_m4:.3f}\n"
            f"err:       {abs(U[-1]-pred_m4):.3f}\n\n"
            f"WEAKEST chimera\n"
            f"in library!\n\n"
            f"Tetra: 4 faces, T_d\n"
            f"SIMPLEST poly possible.\n\n"
            f"Each face spans 100% of\n"
            f"the dome curvature.",
            va='top', family='monospace', fontsize=9)

    # 7-poly R=12 grid
    ax = fig.add_subplot(gs[1, :])
    polys = [
        ("tetra (4 △ T_d)", 4, U[-1]),
        ("octa (8 △ O_h)", 8, -1.051),
        ("icosa (20 △ I_h)", 20, -1.166),
        ("trunc_cuboct (26 mix)", 26, -1.230),
        ("truncicosa (32 hex+pent)", 32, -1.230),
        ("disdyakis (48 mixed)", 48, -1.297),
        ("pkdodeca (60 △)", 60, -1.287),
    ]
    fcs = [p[1] for p in polys]
    es = [p[2] for p in polys]
    names = [p[0] for p in polys]
    sc = ax.scatter(fcs, es, c=fcs, cmap="viridis", s=200,
                     alpha=0.85, edgecolors="black", linewidth=1.5)
    for n, fc, e in zip(names, fcs, es):
        ax.annotate(n, (fc, e), xytext=(8, -4),
                     textcoords="offset points", ha="left", fontsize=9,
                     fontweight='bold')
    # Log-linear fit
    coef = np.polyfit(np.log10(fcs), es, 1)
    log_f_grid = np.linspace(np.log10(3), np.log10(80), 60)
    ax.plot(10**log_f_grid, coef[0]*log_f_grid + coef[1], "--", c="tab:red",
             lw=2, alpha=0.7, label=f"log-f fit: {coef[0]*1000:.0f} mU/dec")
    ax.set_xscale("log")
    ax.set_xlabel("face count (log)", fontsize=11)
    ax.set_ylabel("E_pot / nt", fontsize=11)
    ax.set_title("R=12 CROSS-POLY GRID — 7 polys spanning faces 4-60",
                  fontsize=11, fontweight="bold")
    plt.colorbar(sc, ax=ax, label="face count")
    ax.legend(fontsize=10); ax.grid(alpha=0.3)

    ax = fig.add_subplot(gs[2, :])
    ax.axis("off")
    summary = (
        f"chimera_R12_tetra_v19 — NEW: extreme low face count, 7-poly R=12 grid\n"
        f"\n"
        f"  inputs:    R12 hemi + tetrahedron (4 △ T_d, simplest Platonic)\n"
        f"  pipeline:  V19 → V18\n"
        f"  total nt:  {len(P_final):>6d}\n"
        f"  strands:   {sid_max:>6d}\n"
        f"  bbox:      {bbox[0]:.1f}x{bbox[1]:.1f}x{bbox[2]:.1f} nm\n"
        f"  E_pot/nt:  {U[-1]:>6.3f}  STABLE (but weakest in library!)\n"
        f"\n"
        f"R=12 CROSS-POLY GRID (7 polys, most complete at any R):\n"
        f"  tetra (4 △ T_d)            {U[-1]:.3f}    ← THIS (extreme low)\n"
        f"  octa (8 △ O_h)             -1.051\n"
        f"  icosa (20 △ I_h)           -1.166\n"
        f"  trunc_cuboct (26 mix)       -1.230\n"
        f"  truncicosa (32 hex+pent)    -1.230\n"
        f"  disdyakis (48 mixed)        -1.297\n"
        f"  pkdodeca (60 △ I_h)        -1.287\n"
        f"\n"
        f"  log-f fit: ΔE ≈ {coef[0]*1000:.0f} mU per decade(faces)\n"
        f"  Range: -0.954 (4 faces) → -1.297 (48 faces) = {(-0.954 - -1.297)*1000:.0f} mU/nt span\n"
        f"\n"
        f"PHYSICAL: 4-face tetrahedron has each face spanning ~100% of dome\n"
        f"  curvature radius. Curvature mismatch at every face = maximum\n"
        f"  geometric strain. R=12 hemi is too tight for 4 large triangles.\n"
        f"\n"
        f"MODEL 4: pred {pred_m4:.3f}, actual {U[-1]:.3f}, err {abs(U[-1]-pred_m4)*1000:.0f} mU\n"
        f"  Model 4 overshoots at f=4 (predicts more stable). Confirms log(f)\n"
        f"  term needs floor in actual model (Model 6).\n"
        f"\n"
        f"WET-LAB INSIGHT: Tetra chimeras at R=12 will struggle to fold cleanly.\n"
        f"  Below threshold for reliable folding. NOT recommended.\n"
        f"\n"
        f"PROJECT FACE-COUNT FLOOR FOR STABILITY:\n"
        f"  f ≥ 32   → at saturation floor (-1.31)\n"
        f"  f = 8-20 → solidly stable but off floor (-1.05 to -1.23)\n"
        f"  f = 4    → marginally stable (-0.95) — boundary of design space\n"
        f"\n"
        f"FIRST EVER: R12+tetrahedron in TRUE-chimera library.\n"
    )
    ax.text(0.02, 0.98, summary, transform=ax.transAxes, fontsize=8.5,
            family="monospace", va="top",
            bbox=dict(boxstyle="round,pad=0.6", facecolor="lightyellow",
                       edgecolor="magenta"))

    plt.suptitle("R12 + tetrahedron — extreme low-face limit; 7-poly grid at R=12",
                  fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/R12_tetra_v19_NEW_2026-05-21.png")
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")
    print(f"nt={len(P_final)} strands={sid_max} E/nt={U[-1]:.3f}")
    print(f"  log-f fit slope: {coef[0]*1000:.1f} mU/dec")


if __name__ == "__main__":
    main()
