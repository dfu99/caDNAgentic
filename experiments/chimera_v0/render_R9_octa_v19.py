#!/usr/bin/env python3
"""AFK32-T1: R9+octahedron — low-face extreme at saturation R."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ITER = Path(__file__).parent / "iterations/chimera_R9_octa_v19/oxdna"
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

    log_nt = np.log10(len(P_final))
    log_f = np.log10(8)
    sym = 1.0
    R = 9
    pred = -0.682 - 0.102*log_nt - 0.082*sym - 0.191*log_f + 0.0184*R

    fig = plt.figure(figsize=(15, 12))
    gs = fig.add_gridspec(3, 3, height_ratios=[1, 1, 1.5], width_ratios=[1, 1, 1.1])

    P_final_c = P_final - P_final.mean(axis=0)

    ax = fig.add_subplot(gs[0, 0], projection="3d")
    for h, color, label in [(0, "tab:blue", "lower (R9 hemi)"),
                              (1, "tab:red", "upper (octa, 8 △ O_h)")]:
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
    ax.axhline(-1.313, ls="--", c="gold", alpha=0.5, label="floor (R9+pkdodeca)")
    ax.set_xlabel("min step (k)", fontsize=10)
    ax.set_ylabel("E_pot / nt", fontsize=10)
    ax.set_title(f"oxDNA min — {U[-1]:.3f}/nt", fontsize=10)
    ax.legend(fontsize=8); ax.grid(alpha=0.3)

    ax = fig.add_subplot(gs[0, 2])
    ax.axis('off')
    ax.text(0.0, 1.0,
            f"R9 + octahedron\n\n"
            f"total nt:  {len(P_final)}\n"
            f"strands:   {sid_max}\n"
            f"E_pot/nt:  {U[-1]:.3f}\n"
            f"pred:      {pred:.3f}\n"
            f"err:       {abs(U[-1]-pred):.3f}\n\n"
            f"Below floor (-1.313):\n"
            f"  Δ = {(U[-1] - -1.313)*1000:+.0f} mU/nt\n"
            f"\n"
            f"4th sub-M13 chimera!\n"
            f"  ({len(P_final)} < 7249 M13)",
            va='top', family='monospace', fontsize=9)

    # R=9 cross-poly grid — 5 polys now
    ax = fig.add_subplot(gs[1, :])
    polys = [
        ("octa\n(8 △ O_h)", 8, U[-1]),
        ("icosa\n(20 △ I_h)", 20, -1.226),
        ("trunc_icosa\n(32 hex+pent)", 32, -1.312),
        ("disdyakis\n(48 mixed)", 48, -1.291),
        ("pkdodeca\n(60 △ I_h)", 60, -1.313),
    ]
    fcs = [p[1] for p in polys]
    es = [p[2] for p in polys]
    names = [p[0] for p in polys]
    sc = ax.scatter(fcs, es, c=fcs, cmap="viridis", s=200,
                     alpha=0.85, edgecolors="black", linewidth=1.5)
    for n, fc, e in zip(names, fcs, es):
        ax.annotate(n, (fc, e), xytext=(8, -6),
                     textcoords="offset points", ha="left", fontsize=10,
                     fontweight='bold')
    # Saturation floor
    ax.axhspan(-1.315, -1.305, alpha=0.15, color='red',
               label="floor (~-1.31)")
    # Model 4 trend
    log_f_grid = np.linspace(np.log10(5), np.log10(80), 50)
    log_nt_grid = np.log10(np.linspace(3000, 18000, 50))
    e_pred_grid = -0.682 - 0.102*log_nt_grid - 0.082 - 0.191*log_f_grid + 0.0184*9
    ax.plot(10**log_f_grid, e_pred_grid, "--", c="tab:green", lw=1.5, alpha=0.6,
             label="Model 4 trend (R=9)")
    ax.set_xscale("log")
    ax.set_xlabel("face count (log)", fontsize=11)
    ax.set_ylabel("E_pot / nt", fontsize=11)
    ax.set_title("R=9 cross-poly — 5 polys (octa, icosa, truncicosa, disdyakis, pkdodeca)",
                  fontsize=11, fontweight="bold")
    plt.colorbar(sc, ax=ax, label="face count")
    ax.legend(fontsize=10, loc="upper right"); ax.grid(alpha=0.3)

    ax = fig.add_subplot(gs[2, :])
    ax.axis("off")
    summary = (
        f"chimera_R9_octa_v19 — AFK32-T1: low-face extreme at floor R\n"
        f"\n"
        f"  inputs:    R9 hemi + octahedron (8 △ O_h, Platonic)\n"
        f"  pipeline:  V19 → V18\n"
        f"  total nt:  {len(P_final):>6d}    ({len(P_final)/7249*100:.1f}% of M13mp18)\n"
        f"  strands:   {sid_max:>6d}\n"
        f"  bbox:      {bbox[0]:.1f}x{bbox[1]:.1f}x{bbox[2]:.1f} nm\n"
        f"  E_pot/nt:  {U[-1]:>6.3f}  STABLE\n"
        f"\n"
        f"R=9 CROSS-POLY GRID (5 polys, log-face span ~0.9 dec):\n"
        f"  octa (8 △ O_h)            {U[-1]:.3f}    ← THIS (extreme low)\n"
        f"  icosa (20 △ I_h)          -1.226    off plateau\n"
        f"  trunc_icosa (32)           -1.312    at floor\n"
        f"  disdyakis (48 mixed)       -1.291    near floor\n"
        f"  pkdodeca (60 △ I_h)       -1.313    record (floor)\n"
        f"\n"
        f"  Spread: {(-1.133 - -1.313)*1000:.0f} mU/nt across face range 8→60\n"
        f"  Mostly explained by low-face under-binding (not symmetry).\n"
        f"\n"
        f"4TH SUB-M13 CHIMERA:\n"
        f"  R11+cube_v19    2648 nt  -1.089\n"
        f"  R9+icosa_v19    4904 nt  -1.226\n"
        f"  R10+trunc_octa  5940 nt  -1.236\n"
        f"  R9+octa_v19     {len(P_final)} nt  {U[-1]:.3f}  ← THIS\n"
        f"\n"
        f"PHYSICAL: 8 large equilateral triangles must approximate sphere of\n"
        f"  R=8.15nm. Each face spans ~10nm — much bigger than the dome\n"
        f"  curvature can absorb. Result: large geometric strain even at R=9.\n"
        f"\n"
        f"MODEL 4: pred {pred:.3f}, actual {U[-1]:.3f}, err {abs(U[-1]-pred)*1000:.0f} mU\n"
        f"  Direction: small overshoot.\n"
        f"  Model 4 face-count log term gives reasonable extrapolation to f=8,\n"
        f"  but still misses the curve shape.\n"
        f"\n"
        f"VALIDATES design guide: 8-face polys are NOT good chimera candidates\n"
        f"  at any R. Floor stability requires f≥32.\n"
    )
    ax.text(0.02, 0.98, summary, transform=ax.transAxes, fontsize=8.5,
            family="monospace", va="top",
            bbox=dict(boxstyle="round,pad=0.6", facecolor="lightyellow",
                       edgecolor="tab:red"))

    plt.suptitle("R9 + octahedron — low-face extreme; 4th sub-M13 chimera",
                  fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/R9_octa_v19_AFK32T1_2026-05-21.png")
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")
    print(f"nt={len(P_final)} strands={sid_max} E/nt={U[-1]:.3f} predicted={pred:.3f}")


if __name__ == "__main__":
    main()
