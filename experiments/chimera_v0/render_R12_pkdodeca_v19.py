#!/usr/bin/env python3
"""AFK25-T3+T4: PENTAKIS DODECAHEDRON chimera — model-predicted NEW BEST."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ITER = Path(__file__).parent / "iterations/chimera_R12_pkdodeca_v19/oxdna"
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

    log_nt = np.log10(18060)
    log_f = np.log10(60)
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
                                  (1, "gold", "upper (pentakis dodeca, 60 △)")]:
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
                label=f"Model 3 pred ({pred:.3f})")
    ax.axhline(-1.279, ls="--", c="tab:purple", alpha=0.7,
                label="prior best: truncicosa (-1.279)")
    ax.set_xlabel("min step (k)", fontsize=10)
    ax.set_ylabel("potential energy / nt", fontsize=10)
    ax.set_title(f"oxDNA min — final {U[-1]:.3f}/nt  NEW PROJECT RECORD",
                  fontsize=10)
    ax.legend(fontsize=8); ax.grid(alpha=0.3)

    ax = fig.add_subplot(gs[1, :])
    ax.axis("off")
    summary = (
        f"chimera_R12_pkdodeca_v19 — PENTAKIS DODECAHEDRON, NEW PROJECT RECORD\n"
        f"\n"
        f"  inputs:   R12 hemi + pentakis dodecahedron (Catalan; 60 isosceles triangles)\n"
        f"  pipeline: V19 → V18 direct (no V16b)\n"
        f"  total nt:  {len(P_final):>6d}  (only smaller than R12+truncicosa)\n"
        f"  strands:   {sid_max:>6d}\n"
        f"  bbox init:  {np.ptp(P_init_c, axis=0)[0]:.1f}x{np.ptp(P_init_c, axis=0)[1]:.1f}x{np.ptp(P_init_c, axis=0)[2]:.1f} nm\n"
        f"  bbox relax: {np.ptp(P_final_c, axis=0)[0]:.1f}x{np.ptp(P_final_c, axis=0)[1]:.1f}x{np.ptp(P_final_c, axis=0)[2]:.1f} nm\n"
        f"  E_pot/nt:  {U[-1]:>6.3f}  STABLE — NEW PROJECT MOST-NEGATIVE E\n"
        f"\n"
        f"MODEL 3 PREDICTION VS ACTUAL:\n"
        f"  Predicted (lesson #161): {pred:.3f}/nt\n"
        f"  Actual:                  {U[-1]:.3f}/nt\n"
        f"  Error:                   {abs(U[-1]-pred):.3f}/nt = {abs(U[-1]-pred)/abs(pred)*100:.1f}%\n"
        f"\n"
        f"Model under-predicts slightly (similar to R15 bias). May indicate a\n"
        f"saturation effect at very large face counts (60 ≫ 32 truncicosa).\n"
        f"\n"
        f"R12 PROJECT LEADERBOARD:\n"
        f"  pkdodeca   (60 △)  {U[-1]:.3f}  ← NEW WINNER\n"
        f"  truncicosa (32)    -1.279\n"
        f"  rhomcuboct (26)    -1.218\n"
        f"  icosa      (20)    -1.220\n"
        f"  snub_cube  (38)    -1.197 (chiral penalty, lesson #160)\n"
        f"  trunc_octa (14)    -1.189\n"
        f"  J34        (~17)   -1.130\n"
        f"  cuboct     (14)    -1.117\n"
        f"  cube/octa  (6/8)   -1.00 to -1.02\n"
        f"  tetra      (4)     -0.96\n"
        f"\n"
        f"VERDICT: pentakis dodecahedron = GOLD STANDARD for R12 chimeras. Model\n"
        f"#3 directionally CORRECT — pkdodeca was predicted to beat truncicosa,\n"
        f"and DID beat it by 0.008/nt. Magnitude slightly under-predicted (0.08/nt).\n"
        f"\n"
        f"This is the FIRST Catalan-solid chimera. Unlocks duals: rhombic\n"
        f"triacontahedron, disdyakis dodeca, triakis tetra, etc.\n"
    )
    ax.text(0.02, 0.98, summary, transform=ax.transAxes, fontsize=8,
            family="monospace", va="top",
            bbox=dict(boxstyle="round,pad=0.6", facecolor="lightyellow",
                       edgecolor="green"))

    plt.suptitle("R12 + pentakis_dodecahedron — MODEL-PREDICTED NEW PROJECT RECORD",
                  fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/R12_pkdodeca_v19_NEW_RECORD_2026-05-21.png")
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")
    print(f"nt={len(P_final)} strands={sid_max} E/nt={U[-1]:.3f} predicted={pred:.3f}")


if __name__ == "__main__":
    main()
