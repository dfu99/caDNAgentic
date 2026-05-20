#!/usr/bin/env python3
"""NEW R9+disdyakis — cross-Catalan comparison at small-R saturation."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ITER = Path(__file__).parent / "iterations/chimera_R9_disdyakis_v19/oxdna"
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
    half = np.where(sids <= 12, 0, 1)

    log_nt = np.log10(len(P_final))
    log_f = np.log10(48)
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
        for h, color, label in [(0, "tab:blue", "lower (R9 hemi)"),
                                  (1, "tab:cyan",
                                   "upper (disdyakis dodeca, 48 faces, O_h)")]:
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
    ax.axhline(-1.313, ls="--", c="gold", alpha=0.5, label="R9+pkdodeca (record)")
    ax.set_xlabel("min step (k)", fontsize=10)
    ax.set_ylabel("potential energy / nt", fontsize=10)
    ax.set_title(f"oxDNA min — final {U[-1]:.3f}/nt", fontsize=10)
    ax.legend(fontsize=8); ax.grid(alpha=0.3)

    # Cross-poly comparison at R9
    ax = fig.add_subplot(gs[1, :])
    # Pkdodeca vs disdyakis across R values
    R_vals = [9, 12]
    pkdodeca_E = [-1.313, -1.287]
    disdyakis_E = [U[-1], -1.297]
    ax.plot(R_vals, pkdodeca_E, "o-", c="gold", lw=2.5, markersize=14,
             label="pkdodeca (60 △, I_h)")
    ax.plot(R_vals, disdyakis_E, "s-", c="tab:cyan", lw=2.5, markersize=14,
             label="disdyakis dodeca (48 mixed, O_h)")
    for x, y in zip(R_vals + R_vals, pkdodeca_E + disdyakis_E):
        ax.annotate(f"{y:.3f}", (x, y), xytext=(8, 6),
                     textcoords="offset points", ha="left", fontsize=10,
                     fontweight='bold')
    ax.set_xlabel("hemi radius R (nm)", fontsize=11)
    ax.set_ylabel("E_pot / nt", fontsize=11)
    ax.set_title("Cross-Catalan: pkdodeca (60 △) vs disdyakis dodeca (48 mixed)",
                  fontsize=11, fontweight="bold")
    ax.legend(fontsize=10); ax.grid(alpha=0.3)
    ax.set_xticks(R_vals)

    ax = fig.add_subplot(gs[2, :])
    ax.axis("off")
    summary = (
        f"chimera_R9_disdyakis_v19 — NEW cross-Catalan comparison at small-R\n"
        f"\n"
        f"  inputs:   R9 hemi (smallest working) + disdyakis dodeca (48 mixed, O_h)\n"
        f"  pipeline: V19 → V18 (V14 GO, V16, V17, oxDNA min)\n"
        f"  total nt:  {len(P_final):>6d}\n"
        f"  strands:   {sid_max:>6d}\n"
        f"  bbox relax: {np.ptp(P_final_c, axis=0)[0]:.1f}x{np.ptp(P_final_c, axis=0)[1]:.1f}x{np.ptp(P_final_c, axis=0)[2]:.1f} nm\n"
        f"  E_pot/nt:  {U[-1]:>6.3f}  STABLE (not new record)\n"
        f"\n"
        f"CROSS-CATALAN R-INTERACTION (4 points now):\n"
        f"                       R=9        R=12     ΔE(R=9 vs 12)\n"
        f"  pkdodeca (60 △ I_h)  -1.313    -1.287    +26 mU/nt\n"
        f"  disdyakis (48 O_h)   {U[-1]:.3f}    -1.297    {(U[-1]-(-1.297))*1000:+.0f} mU/nt\n"
        f"\n"
        f"CROSS-OVER OBSERVED:\n"
        f"  At R=9:  pkdodeca > disdyakis  (gap 22 mU/nt)\n"
        f"  At R=12: disdyakis > pkdodeca  (gap 10 mU/nt)\n"
        f"  → Face-count alone doesn't predict winner; structural detail matters.\n"
        f"\n"
        f"PHYSICAL INTERPRETATION (lesson #166 — edge uniformity):\n"
        f"  Pkdodeca: 60 IDENTICAL triangular faces, uniform 11-bp edges\n"
        f"  Disdyakis dodeca: 48 SCALENE triangles, edge-length variance is large\n"
        f"  → At small R (high curvature mismatch), uniform edges relax more\n"
        f"    smoothly. At larger R, the disdyakis's tighter face count wins.\n"
        f"\n"
        f"MODEL 4 PREDICTION:\n"
        f"  Predicted: {pred:.3f}/nt\n"
        f"  Actual:    {U[-1]:.3f}/nt\n"
        f"  Error:     {abs(U[-1]-pred):.3f}/nt = {abs(U[-1]-pred)/abs(pred)*100:.1f}%\n"
        f"  → Same direction of error as R9+pkdodeca: Model 4 overshoots at R≤10.\n"
        f"\n"
        f"NEW DATA: Strengthens case for Model 6 (saturating R-term + edge\n"
        f"uniformity term). This is the first time we've mapped cross-poly\n"
        f"behavior at R=9; reveals R-poly interaction is non-trivial.\n"
    )
    ax.text(0.02, 0.98, summary, transform=ax.transAxes, fontsize=8.5,
            family="monospace", va="top",
            bbox=dict(boxstyle="round,pad=0.6", facecolor="lightyellow",
                       edgecolor="tab:cyan"))

    plt.suptitle("R9 + disdyakis dodecahedron — cross-Catalan R-poly interaction revealed",
                  fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/R9_disdyakis_v19_NEW_2026-05-21.png")
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")
    print(f"nt={len(P_final)} strands={sid_max} E/nt={U[-1]:.3f} predicted={pred:.3f}")


if __name__ == "__main__":
    main()
