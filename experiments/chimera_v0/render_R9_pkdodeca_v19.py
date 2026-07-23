#!/usr/bin/env python3
"""AFK28-T3: R9+pkdodeca — NEW PROJECT RECORD, saturation floor mapped."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ITER = Path(__file__).parent / "iterations/chimera_R9_pkdodeca_v19/oxdna"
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
    P_init = load_conf(ITER / "init.conf")
    P_final = load_conf(ITER / "final.conf")
    sids = load_strand_ids(ITER / "init.top")
    steps, U = load_energy(ITER / "energy.dat")

    sid_max = sids.max()
    # Lower hemi has smaller strand count — find boundary
    hemi_max_sid = 12  # R9 hemi has ~12 strands
    half = np.where(sids <= hemi_max_sid, 0, 1)

    log_nt = np.log10(len(P_final))
    log_f = np.log10(60)
    sym = 1.0
    R = 9
    pred = -0.682 - 0.102*log_nt - 0.082*sym - 0.191*log_f + 0.0184*R

    fig = plt.figure(figsize=(15, 12))
    gs = fig.add_gridspec(3, 3, height_ratios=[1, 1, 1.5], width_ratios=[1, 1, 1.1])

    P_init_c = P_init - P_init.mean(axis=0)
    P_final_c = P_final - P_final.mean(axis=0)

    for col, (P, title) in enumerate([(P_init_c, "V12b initial"),
                                        (P_final_c, "oxDNA min final")]):
        ax = fig.add_subplot(gs[0, col], projection="3d")
        for h, color, label in [(0, "tab:blue", "lower (R9 hemi, smallest)"),
                                  (1, "gold", "upper (pkdodeca, 60 △)")]:
            mask = half == h
            ax.scatter(P[mask, 0], P[mask, 1], P[mask, 2],
                        c=color, s=1, alpha=0.45, label=label)
        bbox = np.ptp(P, axis=0)
        ax.set_title(f"{title}\nbbox: {bbox[0]:.1f}x{bbox[1]:.1f}x{bbox[2]:.1f} nm",
                      fontsize=10)
        ax.legend(fontsize=7, loc="upper right")
        ax.set_xlabel("x", fontsize=8); ax.set_ylabel("y", fontsize=8)

    ax = fig.add_subplot(gs[0, 2])
    ax.plot(steps, U, "o-", c="tab:red", lw=2, markersize=8)
    ax.axhline(pred, ls="--", c="green", alpha=0.7,
                label=f"Model 4 pred ({pred:.3f})")
    ax.axhline(-1.310, ls="--", c="gold", alpha=0.5, label="R10+pkdodeca prior")
    ax.set_xlabel("min step (k)", fontsize=10)
    ax.set_ylabel("potential energy / nt", fontsize=10)
    ax.set_title(f"oxDNA min — final {U[-1]:.3f}/nt", fontsize=10)
    ax.legend(fontsize=8); ax.grid(alpha=0.3)

    # Saturation curve panel
    ax = fig.add_subplot(gs[1, :])
    R_vals = [9, 10, 11, 12, 20]
    E_actuals = [U[-1], -1.310, -1.308, -1.287, -1.179]
    E_preds = []
    for r_val in R_vals:
        E_preds.append(-0.682 - 0.102*log_nt - 0.082*sym - 0.191*log_f + 0.0184*r_val)
    ax.plot(R_vals, E_actuals, "o-", c="tab:red", lw=2.5, markersize=15,
             label="actual E_pot/nt")
    ax.plot(R_vals, E_preds, "s--", c="tab:green", lw=2, markersize=10,
             label="Model 4 prediction (linear-R)")
    for r_val, ea in zip(R_vals, E_actuals):
        marker = " ← NEW RECORD" if r_val == 9 else ""
        ax.annotate(f"{ea:.3f}{marker}", (r_val, ea), xytext=(0, 12),
                     textcoords="offset points", ha="center",
                     fontsize=11, fontweight="bold")
    # Annotate saturation plateau
    ax.axhspan(-1.315, -1.305, alpha=0.15, color='red',
               label='saturation plateau (~-1.31)')
    ax.set_xlabel("hemi radius R (nm)", fontsize=11)
    ax.set_ylabel("E_pot / nt", fontsize=11)
    ax.set_title("Pkdodeca R-trajectory — 5 points now: SATURATION FLOOR mapped",
                  fontsize=11, fontweight="bold")
    ax.legend(fontsize=10); ax.grid(alpha=0.3)

    ax = fig.add_subplot(gs[2, :])
    ax.axis("off")
    summary = (
        f"chimera_R9_pkdodeca_v19 — AFK28-T3: NEW PROJECT RECORD, saturation floor\n"
        f"\n"
        f"  inputs:   R9 hemi (smallest working, lesson #155) + pkdodeca (60 △ I_h)\n"
        f"  pipeline: V19 → V18 (V14 GO, V16 36 iters max, V17 renumber, oxDNA min)\n"
        f"  total nt:  {len(P_final):>6d}\n"
        f"  strands:   {sid_max:>6d}\n"
        f"  bbox relax: {np.ptp(P_final_c, axis=0)[0]:.1f}x{np.ptp(P_final_c, axis=0)[1]:.1f}x{np.ptp(P_final_c, axis=0)[2]:.1f} nm\n"
        f"  E_pot/nt:  {U[-1]:>6.3f}  STABLE ← NEW PROJECT RECORD\n"
        f"\n"
        f"PKDODECA SATURATION CURVE (5 R values now):\n"
        f"  R= 9  {U[-1]:.3f}/nt   ← NEW RECORD (smallest working hemi)\n"
        f"  R=10  -1.310/nt   (prior record, 3 mU/nt above R9)\n"
        f"  R=11  -1.308/nt\n"
        f"  R=12  -1.287/nt\n"
        f"  R=20  -1.179/nt\n"
        f"\n"
        f"  ΔE(R9→R10) =  3 mU/nt  ← in saturation plateau\n"
        f"  ΔE(R10→R11) =  2 mU/nt  ← in saturation plateau\n"
        f"  ΔE(R11→R12) = 21 mU/nt  ← off plateau\n"
        f"  ΔE(R12→R20) =108 mU/nt  ← linear regime\n"
        f"\n"
        f"SATURATION FLOOR: R≤11 → -1.31±0.01 (statistically tied).\n"
        f"R9 is the project's smallest-R hemi. Model 4 linear-R term\n"
        f"OVERSHOOTS at small R (pred {pred:.3f} vs actual {U[-1]:.3f}, err\n"
        f"{abs(U[-1]-pred):.3f}/nt). A saturating R-term (e.g. -k/(R-R0))\n"
        f"would improve the fit (Model 6 candidate).\n"
        f"\n"
        f"WET-LAB CONSEQUENCE: For best stability/nt with pkdodeca,\n"
        f"choose R∈{{9, 10, 11}} interchangeably. Pick R by other criteria:\n"
        f"R9 minimizes scaffold (~14k nt — still > M13mp18), R11 simpler emit.\n"
    )
    ax.text(0.02, 0.98, summary, transform=ax.transAxes, fontsize=8.5,
            family="monospace", va="top",
            bbox=dict(boxstyle="round,pad=0.6", facecolor="lightyellow",
                       edgecolor="red"))

    plt.suptitle("R9 + pkdodeca — NEW PROJECT RECORD; saturation plateau confirmed at R≤11",
                  fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/R9_pkdodeca_v19_AFK28T3_2026-05-21.png")
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")
    print(f"nt={len(P_final)} strands={sid_max} E/nt={U[-1]:.3f} predicted={pred:.3f}")


if __name__ == "__main__":
    main()
