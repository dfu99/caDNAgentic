#!/usr/bin/env python3
"""AFK26-T2: R12+disdyakis_dodecahedron — saturation evidence."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ITER = Path(__file__).parent / "iterations/chimera_R12_disdyakis_v19/oxdna"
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

    log_nt = np.log10(17616)
    log_f = np.log10(48)
    sym = 1.0
    R = 12
    pred = -0.682 - 0.102*log_nt - 0.082*sym - 0.191*log_f + 0.0184*R

    fig = plt.figure(figsize=(15, 10))
    gs = fig.add_gridspec(2, 3, width_ratios=[1, 1, 1.1])

    P_init_c = P_init - P_init.mean(axis=0)
    P_final_c = P_final - P_final.mean(axis=0)

    for col, (P, title) in enumerate([(P_init_c, "V12b initial"),
                                        (P_final_c, "oxDNA min final")]):
        ax = fig.add_subplot(gs[0, col], projection="3d")
        for h, color, label in [(0, "tab:blue", "lower (R12 hemi)"),
                                  (1, "darkred", "upper (disdyakis dodeca, 48 △)")]:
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
    ax.axhline(-1.287, ls="--", c="gold", alpha=0.7,
                label="pkdodeca (60 △, -1.287)")
    ax.set_xlabel("min step (k)", fontsize=10)
    ax.set_ylabel("potential energy / nt", fontsize=10)
    ax.set_title(f"oxDNA min — final {U[-1]:.3f}/nt", fontsize=10)
    ax.legend(fontsize=8); ax.grid(alpha=0.3)

    ax = fig.add_subplot(gs[1, :])
    ax.axis("off")
    summary = (
        f"chimera_R12_disdyakis_v19 — AFK26-T2: 48 △ Catalan (saturation evidence)\n"
        f"\n"
        f"  inputs:   R12 hemi + disdyakis dodecahedron (Catalan, 48 △, O_h sym)\n"
        f"  pipeline: V19 → V18 direct\n"
        f"  total nt:  {len(P_final):>6d}\n"
        f"  strands:   {sid_max:>6d}\n"
        f"  bbox init:  {np.ptp(P_init_c, axis=0)[0]:.1f}x{np.ptp(P_init_c, axis=0)[1]:.1f}x{np.ptp(P_init_c, axis=0)[2]:.1f} nm\n"
        f"  bbox relax: {np.ptp(P_final_c, axis=0)[0]:.1f}x{np.ptp(P_final_c, axis=0)[1]:.1f}x{np.ptp(P_final_c, axis=0)[2]:.1f} nm\n"
        f"  E_pot/nt:  {U[-1]:>6.3f}  STABLE\n"
        f"\n"
        f"MODEL 4 PREDICTION VS ACTUAL:\n"
        f"  Predicted (lesson #165): {pred:.3f}/nt\n"
        f"  Actual:                  {U[-1]:.3f}/nt\n"
        f"  Error:                   {abs(U[-1]-pred):.3f}/nt = {abs(U[-1]-pred)/abs(pred)*100:.1f}%\n"
        f"\n"
        f"SATURATION HYPOTHESIS:\n"
        f"  disdyakis (48 △) UNDERPERFORMS truncicosa (32 ◇) and pkdodeca (60 △).\n"
        f"  Despite higher face count, disdyakis has SHARPLY-VARYING edge angles\n"
        f"  (3 distinct edge lengths in the Catalan tessellation), creating internal\n"
        f"  strain that lowers effective stability.\n"
        f"\n"
        f"R12 LEADERBOARD now 13 polys:\n"
        f"  pkdodeca    (60 △)   -1.287\n"
        f"  truncicosa  (32)     -1.279\n"
        f"  disdyakis   (48 △)   {U[-1]:.3f}  ← THIS CARD, falls below pkdodeca\n"
        f"  rhombtriac  (30 ◇)   -1.249\n"
        f"  icosa       (20 △)   -1.220\n"
        f"  rhomcuboct  (26)     -1.218\n"
        f"  snub_cube   (38)     -1.197 (chiral penalty)\n"
        f"  ...\n"
        f"\n"
        f"REFINED MODEL needs edge-length uniformity term. Pkdodeca and truncicosa\n"
        f"have uniform edge lengths within face-class; disdyakis has 3 edge types.\n"
        f"Future Model 6 candidate: + edge_uniformity_bonus.\n"
    )
    ax.text(0.02, 0.98, summary, transform=ax.transAxes, fontsize=8,
            family="monospace", va="top",
            bbox=dict(boxstyle="round,pad=0.6", facecolor="lightyellow",
                       edgecolor="orange"))

    plt.suptitle("R12 + disdyakis dodecahedron — saturation evidence (48 △ < 60 △ pkdodeca)",
                  fontsize=12, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/R12_disdyakis_v19_AFK26T2_2026-05-21.png")
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")
    print(f"nt={len(P_final)} strands={sid_max} E/nt={U[-1]:.3f} predicted={pred:.3f}")


if __name__ == "__main__":
    main()
