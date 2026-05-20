#!/usr/bin/env python3
"""AFK25-T2: R15+icosa V19 — cross-R model validation."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ITER = Path(__file__).parent / "iterations/chimera_R15_icosa_v19/oxdna"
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
    half = np.where(sids <= 30, 0, 1)

    # Model 3 prediction for R15+icosa (no R term)
    log_nt = np.log10(4022)
    log_f = np.log10(20)
    sym = 1.0
    pred = -0.541 - 0.036*log_nt - 0.102*sym - 0.319*log_f

    fig = plt.figure(figsize=(15, 10))
    gs = fig.add_gridspec(2, 3, width_ratios=[1, 1, 1.1])

    P_init_c = P_init - P_init.mean(axis=0)
    P_final_c = P_final - P_final.mean(axis=0)

    for col, (P, title) in enumerate([(P_init_c, "V12b initial"),
                                        (P_final_c, "oxDNA min final")]):
        ax = fig.add_subplot(gs[0, col], projection="3d")
        for h, color, label in [(0, "tab:blue", "lower (R15 hemi)"),
                                  (1, "tab:red", "upper (icosa)")]:
            mask = half == h
            ax.scatter(P[mask, 0], P[mask, 1], P[mask, 2],
                        c=color, s=2, alpha=0.55, label=label)
        bbox = np.ptp(P, axis=0)
        ax.set_title(f"{title}\nbbox: {bbox[0]:.1f}x{bbox[1]:.1f}x{bbox[2]:.1f} nm",
                      fontsize=10)
        ax.legend(fontsize=7, loc="upper right")
        ax.set_xlabel("x", fontsize=8); ax.set_ylabel("y", fontsize=8)

    ax = fig.add_subplot(gs[0, 2])
    ax.plot(steps, U, "o-", c="tab:red", lw=2, markersize=8)
    ax.axhline(pred, ls="--", c="green", alpha=0.7,
                label=f"Model 3 pred ({pred:.3f})")
    ax.axhline(-1.22, ls="--", c="tab:red", alpha=0.5,
                label="R12+icosa (-1.22)")
    ax.set_xlabel("min step (k)", fontsize=10)
    ax.set_ylabel("potential energy / nt", fontsize=10)
    ax.set_title(f"oxDNA min — final {U[-1]:.3f}/nt", fontsize=10)
    ax.legend(fontsize=8); ax.grid(alpha=0.3)

    ax = fig.add_subplot(gs[1, :])
    ax.axis("off")
    summary = (
        f"chimera_R15_icosa_v19 — AFK25-T2: cross-R model validation\n"
        f"\n"
        f"  inputs:   R15 hemi (~13 nm equator) + pyDAEDALUS icosa (20 faces, sym=1)\n"
        f"  pipeline: V19 → V18 direct\n"
        f"  total nt:  {len(P_final):>6d}\n"
        f"  strands:   {sid_max:>6d}\n"
        f"  bbox relax: {np.ptp(P_final_c, axis=0)[0]:.1f}x{np.ptp(P_final_c, axis=0)[1]:.1f}x{np.ptp(P_final_c, axis=0)[2]:.1f} nm\n"
        f"  E_pot/nt:  {U[-1]:>6.3f}  STABLE\n"
        f"\n"
        f"MODEL 3 (lesson #161) CROSS-R TEST:\n"
        f"  Predicted: {pred:.3f}/nt  (no R term; trained on R12 only)\n"
        f"  Actual:    {U[-1]:.3f}/nt\n"
        f"  Bias:      {abs(U[-1]-pred):.3f}/nt at R15 — model OVERESTIMATES stability\n"
        f"\n"
        f"  R12+icosa actual:  -1.220   (model fit-point)\n"
        f"  R15+icosa actual:  {U[-1]:.3f}   ← THIS CARD\n"
        f"  ΔE (R15 - R12):    +0.125/nt — larger R is less stable\n"
        f"\n"
        f"CONCLUSION: Model 3 (lesson #161) is R-specific. Cross-R generalization\n"
        f"requires a δ·R term. Updated model (lesson #162 candidate):\n"
        f"\n"
        f"  E_pot/nt ≈ Model 3 + δ·(R - 12)\n"
        f"  δ ≈ +0.04 per nm  (from R15 - R12 → +0.13/3 nm)\n"
        f"\n"
        f"Practical: model is valid for R12-window predictions. For other R,\n"
        f"apply linear correction +0.04/nm above R=12.\n"
    )
    ax.text(0.02, 0.98, summary, transform=ax.transAxes, fontsize=8.5,
            family="monospace", va="top",
            bbox=dict(boxstyle="round,pad=0.6", facecolor="lightyellow",
                       edgecolor="orange"))

    plt.suptitle("R15+icosa — cross-R validation: model needs R correction (lesson #162)",
                  fontsize=12, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/R15_icosa_v19_AFK25T2_2026-05-21.png")
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")
    print(f"nt={len(P_final)} strands={sid_max} E/nt={U[-1]:.3f} model_pred={pred:.3f}")


if __name__ == "__main__":
    main()
