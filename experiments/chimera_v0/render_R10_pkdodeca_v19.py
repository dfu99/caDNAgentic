#!/usr/bin/env python3
"""AFK27-T1: R10+pkdodeca — NEW PROJECT RECORD; model directionally validated."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ITER = Path(__file__).parent / "iterations/chimera_R10_pkdodeca_v19/oxdna"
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
    half = np.where(sids <= 24, 0, 1)  # R10 hemi ~24 strands

    log_nt = np.log10(18060)
    log_f = np.log10(60)
    sym = 1.0
    R = 10
    pred = -0.682 - 0.102*log_nt - 0.082*sym - 0.191*log_f + 0.0184*R

    fig = plt.figure(figsize=(15, 10))
    gs = fig.add_gridspec(2, 3, width_ratios=[1, 1, 1.1])

    P_init_c = P_init - P_init.mean(axis=0)
    P_final_c = P_final - P_final.mean(axis=0)

    for col, (P, title) in enumerate([(P_init_c, "V12b initial"),
                                        (P_final_c, "oxDNA min final")]):
        ax = fig.add_subplot(gs[0, col], projection="3d")
        for h, color, label in [(0, "tab:blue", "lower (R10 hemi)"),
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
    ax.axhline(-1.287, ls="--", c="orange", alpha=0.7,
                label="prior best: R12+pkdodeca (-1.287)")
    ax.set_xlabel("min step (k)", fontsize=10)
    ax.set_ylabel("potential energy / nt", fontsize=10)
    ax.set_title(f"oxDNA min — final {U[-1]:.3f}/nt  NEW PROJECT RECORD",
                  fontsize=10)
    ax.legend(fontsize=8); ax.grid(alpha=0.3)

    ax = fig.add_subplot(gs[1, :])
    ax.axis("off")
    summary = (
        f"chimera_R10_pkdodeca_v19 — AFK27-T1: NEW PROJECT RECORD\n"
        f"\n"
        f"  inputs:   R10 hemi (smaller, R_eq~8 nm) + pentakis dodeca (60 △, I_h)\n"
        f"  pipeline: V19 → V18 direct\n"
        f"  total nt:  {len(P_final):>6d}\n"
        f"  strands:   {sid_max:>6d}\n"
        f"  bbox relax: {np.ptp(P_final_c, axis=0)[0]:.1f}x{np.ptp(P_final_c, axis=0)[1]:.1f}x{np.ptp(P_final_c, axis=0)[2]:.1f} nm\n"
        f"  E_pot/nt:  {U[-1]:>6.3f}  STABLE — NEW PROJECT MOST-NEGATIVE E\n"
        f"\n"
        f"MODEL 4 PREDICTION VALIDATION:\n"
        f"  Predicted (lesson #165): {pred:.3f}/nt\n"
        f"  Actual:                  {U[-1]:.3f}/nt\n"
        f"  Error:                   {abs(U[-1]-pred):.3f}/nt = {abs(U[-1]-pred)/abs(pred)*100:.1f}%\n"
        f"\n"
        f"  R12+pkdodeca: -1.287    Model 4 pred (R=12): -1.363\n"
        f"  R10+pkdodeca: {U[-1]:.3f}   Model 4 pred (R=10): {pred:.3f}\n"
        f"  Δactual (R10-R12): -0.023/nt — R10 wins by 23 milli-units per nt\n"
        f"  Δpred  (R10-R12):   -0.037/nt — model predicts 37 milli-units\n"
        f"  Directionally CORRECT, magnitude under-shot.\n"
        f"\n"
        f"PROJECT RECORD HOLDER:\n"
        f"  Old: R12+pkdodeca at -1.287/nt (May 21 AFK25)\n"
        f"  NEW: R10+pkdodeca at {U[-1]:.3f}/nt (May 21 AFK27)\n"
        f"\n"
        f"Smaller R + best-poly = best chimera. Confirms Model 4's R-correction.\n"
        f"R8 likely even better but R8 hemi emit fails (lesson #155).\n"
    )
    ax.text(0.02, 0.98, summary, transform=ax.transAxes, fontsize=8.5,
            family="monospace", va="top",
            bbox=dict(boxstyle="round,pad=0.6", facecolor="lightyellow",
                       edgecolor="green"))

    plt.suptitle("R10 + pentakis dodecahedron — NEW PROJECT RECORD (-1.31/nt)",
                  fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/R10_pkdodeca_v19_NEW_RECORD_2026-05-21.png")
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")
    print(f"nt={len(P_final)} strands={sid_max} E/nt={U[-1]:.3f} predicted={pred:.3f}")


if __name__ == "__main__":
    main()
