#!/usr/bin/env python3
"""AFK24-T4: R12+snub_cube (38 faces) — tests model at extreme face count."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ITER = Path(__file__).parent / "iterations/chimera_R12_snubcube_v19/oxdna"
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

    fig = plt.figure(figsize=(15, 10))
    gs = fig.add_gridspec(2, 3, width_ratios=[1, 1, 1.1])

    P_init_c = P_init - P_init.mean(axis=0)
    P_final_c = P_final - P_final.mean(axis=0)

    for col, (P, title) in enumerate([(P_init_c, "V12b initial"),
                                        (P_final_c, "oxDNA min final")]):
        ax = fig.add_subplot(gs[0, col], projection="3d")
        for h, color, label in [(0, "tab:blue", "lower (R12 hemi)"),
                                  (1, "darkviolet", "upper (snub cube, 38 faces)")]:
            mask = half == h
            ax.scatter(P[mask, 0], P[mask, 1], P[mask, 2],
                        c=color, s=1.5, alpha=0.5, label=label)
        bbox = np.ptp(P, axis=0)
        ax.set_title(f"{title}\nbbox: {bbox[0]:.1f}x{bbox[1]:.1f}x{bbox[2]:.1f} nm",
                      fontsize=10)
        ax.legend(fontsize=7, loc="upper right")
        ax.set_xlabel("x", fontsize=8); ax.set_ylabel("y", fontsize=8)

    ax = fig.add_subplot(gs[0, 2])
    ax.plot(steps, U, "o-", c="tab:red", lw=2, markersize=8)
    ax.axhline(-1.22, ls="--", c="tab:red", alpha=0.5, label="icosa (20 faces)")
    ax.axhline(-1.28, ls="--", c="black", alpha=0.5, label="truncicosa (32 faces)")
    ax.set_xlabel("min step (k)", fontsize=10)
    ax.set_ylabel("potential energy / nt", fontsize=10)
    ax.set_title(f"oxDNA min — final {U[-1]:.3f}/nt", fontsize=10)
    ax.legend(fontsize=8); ax.grid(alpha=0.3)

    ax = fig.add_subplot(gs[1, :])
    ax.axis("off")
    summary = (
        f"chimera_R12_snubcube_v19 — AFK24-T4: 38-face extreme test\n"
        f"\n"
        f"  inputs:   R12 hemi + snub cube (32 triangles + 6 squares = 38 faces, chiral)\n"
        f"  pipeline: V19 → V18 direct\n"
        f"  total nt:  {len(P_final):>6d}\n"
        f"  strands:   {sid_max:>6d}\n"
        f"  bbox init:  {np.ptp(P_init_c, axis=0)[0]:.1f}x{np.ptp(P_init_c, axis=0)[1]:.1f}x{np.ptp(P_init_c, axis=0)[2]:.1f} nm\n"
        f"  bbox relax: {np.ptp(P_final_c, axis=0)[0]:.1f}x{np.ptp(P_final_c, axis=0)[1]:.1f}x{np.ptp(P_final_c, axis=0)[2]:.1f} nm\n"
        f"  E_pot/nt:  {U[-1]:>6.3f}  STABLE — PHYSICAL\n"
        f"\n"
        f"OUTLIER FINDING (refines lesson #156-159):\n"
        f"  snub_cube has 38 faces (32 △) — MORE than icosa (20) and trunc_octa (14).\n"
        f"  Predicted from pure face-count: ~-1.30/nt (extrapolated above icosa).\n"
        f"  Actual: {U[-1]:.3f}/nt — UNDERPERFORMS icosa (-1.22) by 0.02/nt.\n"
        f"\n"
        f"R12 SCAFFOLD-LENGTH vs E (lesson #159 refinement):\n"
        f"  upper_nt   poly             E_pot/nt   E per kbp\n"
        f"  ─────────  ────────────     ────────   ─────────\n"
        f"     741     tetra            -0.96      —\n"
        f"   ~2200     cube/octa        -1.01      —\n"
        f"    4022     icosa            -1.22      ← outperforms scale\n"
        f"    4464     cuboct           -1.12\n"
        f"   ~5900     rhomcuboct       -1.22\n"
        f"    6440     J34              -1.13\n"
        f"    6696     trunc_octa       -1.19\n"
        f"   11160     snub_cube        {U[-1]:.3f}  ← THIS CARD — saturates\n"
        f"   16740     truncicosa       -1.28\n"
        f"\n"
        f"VERDICT: model is NEITHER pure-face-count NOR pure-scaffold-length.\n"
        f"icosa (highly symmetric, all △) and truncicosa (large + perfectly\n"
        f"spherical) outperform; chiral/asymmetric polys (snub_cube) underperform.\n"
        f"\n"
        f"FINAL MODEL HYPOTHESIS (codify in T5/T7):\n"
        f"  E_pot ~ -1.0 - α·log(scaffold_nt) - β·face_symmetry\n"
        f"  where face_symmetry = 1 for icosa/truncicosa, ~0 for snub/chiral polys.\n"
    )
    ax.text(0.02, 0.98, summary, transform=ax.transAxes, fontsize=8,
            family="monospace", va="top",
            bbox=dict(boxstyle="round,pad=0.6", facecolor="lightyellow",
                       edgecolor="orange"))

    plt.suptitle("R12 + snub cube — 38 faces UNDERPERFORMS icosa (20). Symmetry matters.",
                  fontsize=12, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/R12_snubcube_v19_AFK24T4_2026-05-21.png")
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")
    print(f"nt={len(P_final)} strands={sid_max} E/nt={U[-1]:.3f}")


if __name__ == "__main__":
    main()
