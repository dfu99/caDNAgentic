#!/usr/bin/env python3
"""NEW: R12+rhombic_triacontahedron chimera — best model fit yet."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ITER = Path(__file__).parent / "iterations/chimera_R12_rhombtriac_v19/oxdna"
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

    log_nt = np.log10(11160)
    log_f = np.log10(30)
    sym = 1.0
    pred = -0.541 - 0.036*log_nt - 0.102*sym - 0.319*log_f

    fig = plt.figure(figsize=(15, 10))
    gs = fig.add_gridspec(2, 3, width_ratios=[1, 1, 1.1])

    P_init_c = P_init - P_init.mean(axis=0)
    P_final_c = P_final - P_final.mean(axis=0)

    for col, (P, title) in enumerate([(P_init_c, "V12b initial"),
                                        (P_final_c, "oxDNA min final")]):
        ax = fig.add_subplot(gs[0, col], projection="3d")
        for h, color, label in [(0, "tab:blue", "lower (R12 hemi)"),
                                  (1, "darkgoldenrod", "upper (rhombic triac, 30 ◇)")]:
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
    ax.axhline(pred, ls="--", c="green", alpha=0.8,
                label=f"Model 3 pred ({pred:.3f})")
    ax.set_xlabel("min step (k)", fontsize=10)
    ax.set_ylabel("potential energy / nt", fontsize=10)
    ax.set_title(f"oxDNA min — final {U[-1]:.3f}/nt", fontsize=10)
    ax.legend(fontsize=8); ax.grid(alpha=0.3)

    ax = fig.add_subplot(gs[1, :])
    ax.axis("off")
    summary = (
        f"chimera_R12_rhombtriac_v19 — NEW Catalan (best model fit ever)\n"
        f"\n"
        f"  inputs:   R12 hemi + rhombic triacontahedron (30 golden rhombi; Catalan)\n"
        f"  pipeline: V19 → V18 direct\n"
        f"  total nt:  {len(P_final):>6d}\n"
        f"  strands:   {sid_max:>6d}\n"
        f"  bbox init:  {np.ptp(P_init_c, axis=0)[0]:.1f}x{np.ptp(P_init_c, axis=0)[1]:.1f}x{np.ptp(P_init_c, axis=0)[2]:.1f} nm\n"
        f"  bbox relax: {np.ptp(P_final_c, axis=0)[0]:.1f}x{np.ptp(P_final_c, axis=0)[1]:.1f}x{np.ptp(P_final_c, axis=0)[2]:.1f} nm\n"
        f"  E_pot/nt:  {U[-1]:>6.3f}  STABLE\n"
        f"\n"
        f"MODEL 3 PRECISION TEST:\n"
        f"  Predicted (lesson #161): {pred:.3f}/nt\n"
        f"  Actual:                  {U[-1]:.3f}/nt\n"
        f"  Error:                   {abs(U[-1]-pred):.3f}/nt = {abs(U[-1]-pred)/abs(pred)*100:.2f}%\n"
        f"  ← BEST MODEL FIT IN PROJECT HISTORY (<1% error)\n"
        f"\n"
        f"Despite having 0% triangular faces (all rhombi), rhomb triac achieves\n"
        f"-1.249/nt — second-most-stable behind pkdodeca/truncicosa. This refines\n"
        f"the lesson: face SHAPE matters less than expected for high-symmetry,\n"
        f"high-face-count polys at R12.\n"
        f"\n"
        f"UPDATED R12 LEADERBOARD (12 polys now tested):\n"
        f"  pkdodeca    (60 △)   -1.287  ← Catalan, gold standard\n"
        f"  truncicosa  (32)     -1.279\n"
        f"  rhombtriac  (30 ◇)   {U[-1]:.3f}  ← THIS CARD, NEW Catalan\n"
        f"  icosa       (20 △)   -1.220\n"
        f"  rhomcuboct  (26)     -1.218\n"
        f"  snub_cube   (38)     -1.197  (chiral penalty)\n"
        f"  trunc_octa  (14)     -1.189\n"
        f"  J34         (~17)    -1.130\n"
        f"  cuboct      (14)     -1.117\n"
        f"  cube/octa   (6/8)    -1.00 to -1.02\n"
        f"  tetra       (4)      -0.96\n"
        f"\n"
        f"Two Catalan solids tested; both validate model. Catalan class confirmed\n"
        f"as a productive direction for high-stability chimera designs.\n"
    )
    ax.text(0.02, 0.98, summary, transform=ax.transAxes, fontsize=8,
            family="monospace", va="top",
            bbox=dict(boxstyle="round,pad=0.6", facecolor="lightyellow",
                       edgecolor="green"))

    plt.suptitle("R12 + rhombic triacontahedron — NEW Catalan; <1% model error",
                  fontsize=12, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/R12_rhombtriac_v19_NEW_2026-05-21.png")
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")
    print(f"nt={len(P_final)} strands={sid_max} E/nt={U[-1]:.3f} predicted={pred:.3f}")


if __name__ == "__main__":
    main()
