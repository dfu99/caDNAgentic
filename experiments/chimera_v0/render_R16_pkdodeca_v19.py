#!/usr/bin/env python3
"""AFK31-T3: R16+pkdodeca — fills R-trajectory gap between R=12 and R=20."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ITER = Path(__file__).parent / "iterations/chimera_R16_pkdodeca_v19/oxdna"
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
    half = np.where(sids <= 45, 0, 1)

    log_nt = np.log10(len(P_final))
    log_f = np.log10(60)
    sym = 1.0
    R = 16
    pred = -0.682 - 0.102*log_nt - 0.082*sym - 0.191*log_f + 0.0184*R

    fig = plt.figure(figsize=(15, 11))
    gs = fig.add_gridspec(3, 3, height_ratios=[1, 1, 1.5], width_ratios=[1, 1, 1.1])

    P_final_c = P_final - P_final.mean(axis=0)

    ax = fig.add_subplot(gs[0, 0], projection="3d")
    for h, color, label in [(0, "tab:blue", "lower (R16 hemi)"),
                              (1, "gold", "upper (pkdodeca, 60 △)")]:
        mask = half == h
        ax.scatter(P_final_c[mask, 0], P_final_c[mask, 1], P_final_c[mask, 2],
                    c=color, s=1, alpha=0.4, label=label)
    bbox = np.ptp(P_final_c, axis=0)
    ax.set_title(f"oxDNA min final\nbbox: {bbox[0]:.1f}x{bbox[1]:.1f}x{bbox[2]:.1f} nm",
                  fontsize=10)
    ax.legend(fontsize=7, loc="upper right")

    ax = fig.add_subplot(gs[0, 1])
    ax.plot(steps, U, "o-", c="tab:red", lw=2, markersize=8)
    ax.axhline(pred, ls="--", c="green", alpha=0.7,
                label=f"Model 4 ({pred:.3f})")
    ax.set_xlabel("min step (k)", fontsize=10)
    ax.set_ylabel("E_pot / nt", fontsize=10)
    ax.set_title(f"oxDNA min — {U[-1]:.3f}/nt", fontsize=10)
    ax.legend(fontsize=8); ax.grid(alpha=0.3)

    ax = fig.add_subplot(gs[0, 2])
    ax.axis('off')
    ax.text(0.0, 1.0,
            f"R16 + pkdodeca\n\n"
            f"total nt:  {len(P_final)}\n"
            f"strands:   {sid_max}\n"
            f"E_pot/nt:  {U[-1]:.3f}\n"
            f"pred:      {pred:.3f}\n"
            f"err:       {abs(U[-1]-pred):.3f}\n\n"
            f"R-curve gap filled:\n"
            f"  R=12  -1.287\n"
            f"  R=16  {U[-1]:.3f}\n"
            f"  R=20  -1.179\n"
            f"  slope 12→16: 16 mU/nm\n"
            f"  slope 16→20: 11 mU/nm",
            va='top', family='monospace', fontsize=9)

    # 8-point pkdodeca trajectory now
    ax = fig.add_subplot(gs[1, :])
    R_vals = np.array([9, 10, 11, 12, 16, 20, 22, 25])
    E_actuals = np.array([-1.313, -1.310, -1.308, -1.287, U[-1], -1.179, -1.165, -1.125])
    ax.plot(R_vals, E_actuals, "o-", c="tab:red", lw=3, markersize=16,
             label="actual E_pot/nt (8 R points)")
    # Bowl model 7 fit
    R_fit = np.linspace(8, 27, 100)
    R_min_fit = 13
    E_bowl = -1.32 + 0.0005 * (R_fit - R_min_fit)**2
    ax.plot(R_fit, E_bowl, ":", c="tab:purple", lw=2,
             label="Model 7 bowl: -1.32+0.0005·(R-13)²")
    for x, y in zip(R_vals, E_actuals):
        marker = " ← NEW" if x == 16 else ""
        ax.annotate(f"{y:.3f}{marker}", (x, y), xytext=(0, 12),
                     textcoords="offset points", ha="center",
                     fontsize=10, fontweight='bold' if x == 16 else 'normal')
    ax.axhspan(-1.315, -1.305, alpha=0.12, color='red',
               label='floor (~-1.31)')
    ax.set_xlabel("hemi radius R (nm)", fontsize=11)
    ax.set_ylabel("E_pot / nt", fontsize=11)
    ax.set_title("Pkdodeca R-trajectory — 8 points; transition zone resolved",
                  fontsize=11, fontweight="bold")
    ax.legend(fontsize=10, loc="lower right"); ax.grid(alpha=0.3)

    ax = fig.add_subplot(gs[2, :])
    ax.axis("off")
    slopes = np.diff(E_actuals) / np.diff(R_vals) * 1000
    summary = (
        f"chimera_R16_pkdodeca_v19 — AFK31-T3: 8-point pkdodeca trajectory\n"
        f"\n"
        f"  inputs:    R16 hemi (mid-range) + pkdodeca\n"
        f"  pipeline:  V19 → V18\n"
        f"  total nt:  {len(P_final):>6d}\n"
        f"  strands:   {sid_max:>6d}\n"
        f"  bbox:      {bbox[0]:.1f}x{bbox[1]:.1f}x{bbox[2]:.1f} nm\n"
        f"  E_pot/nt:  {U[-1]:>6.3f}  STABLE\n"
        f"\n"
        f"PKDODECA SATURATION CURVE — 8 R POINTS:\n"
        f"  R= 9  -1.313  ┐\n"
        f"  R=10  -1.310  │ floor (3 mU/nm)\n"
        f"  R=11  -1.308  ┘ (2 mU/nm)\n"
        f"  R=12  -1.287    transition begins (21 mU/nm)\n"
        f"  R=16  {U[-1]:.3f}    ← NEW (16 mU/nm)\n"
        f"  R=20  -1.179    (11 mU/nm)\n"
        f"  R=22  -1.165    (7 mU/nm)\n"
        f"  R=25  -1.125    (13 mU/nm UP-TURN)\n"
        f"\n"
        f"TRANSITION SHAPE (now resolved):\n"
        f"  R=11→12: steep step (21 mU/nm) — sudden leap off plateau\n"
        f"  R=12→22: smooth taper (16, 11, 7 mU/nm)\n"
        f"  R=22→25: rapid up-turn (+13 mU/nm)\n"
        f"\n"
        f"  The curve is NOT a simple bowl OR sigmoid; it's an asymmetric\n"
        f"  shape with a steep initial step, gentle middle, and up-turn.\n"
        f"  Model 4/6/7 all fail to capture this geometry precisely.\n"
        f"\n"
        f"MODEL FITS AT R=16:\n"
        f"  Model 4 linear:  pred {pred:.3f}, err {abs(U[-1]-pred)*1000:.0f} mU\n"
        f"  Model 7 bowl:    pred {-1.32 + 0.0005*(16-13)**2:.3f}, err {abs(U[-1] - (-1.32 + 0.0005*(16-13)**2))*1000:.0f} mU\n"
        f"\n"
        f"DESIGN GUIDE: R=16 sits firmly in the transition zone.\n"
        f"  • R∈[9,11] for maximum stability (-1.31 floor)\n"
        f"  • R∈[12,22] for tunable bbox vs stability trade-off\n"
        f"  • R∈[23,25] starts deteriorating (avoid for max stability)\n"
    )
    ax.text(0.02, 0.98, summary, transform=ax.transAxes, fontsize=8.5,
            family="monospace", va="top",
            bbox=dict(boxstyle="round,pad=0.6", facecolor="lightyellow",
                       edgecolor="tab:orange"))

    plt.suptitle("R16 + pkdodeca — 8-pt curve resolves transition shape",
                  fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/R16_pkdodeca_v19_AFK31T3_2026-05-21.png")
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")
    print(f"nt={len(P_final)} strands={sid_max} E/nt={U[-1]:.3f} predicted={pred:.3f}")
    print(f"  slopes: {slopes}")


if __name__ == "__main__":
    main()
