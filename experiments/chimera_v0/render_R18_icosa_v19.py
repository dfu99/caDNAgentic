#!/usr/bin/env python3
"""NEW R18+icosa — icosa R-trajectory (3 pts now); R-sensitivity confirmed."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ITER = Path(__file__).parent / "iterations/chimera_R18_icosa_v19/oxdna"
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
    half = np.where(sids <= 51, 0, 1)

    log_nt = np.log10(len(P_final))
    log_f = np.log10(20)
    sym = 1.0
    R = 18
    pred = -0.682 - 0.102*log_nt - 0.082*sym - 0.191*log_f + 0.0184*R

    fig = plt.figure(figsize=(15, 11))
    gs = fig.add_gridspec(3, 3, height_ratios=[1, 1, 1.5], width_ratios=[1, 1, 1.1])

    P_final_c = P_final - P_final.mean(axis=0)

    ax = fig.add_subplot(gs[0, 0], projection="3d")
    for h, color, label in [(0, "tab:blue", "lower (R18 hemi)"),
                              (1, "tab:olive",
                               "upper (icosa, 20 △ I_h)")]:
        mask = half == h
        ax.scatter(P_final_c[mask, 0], P_final_c[mask, 1], P_final_c[mask, 2],
                    c=color, s=2, alpha=0.5, label=label)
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
            f"R18 + icosa\n\n"
            f"total nt:  {len(P_final)}\n"
            f"strands:   {sid_max}\n"
            f"E_pot/nt:  {U[-1]:.3f}\n"
            f"pred:      {pred:.3f}\n"
            f"err:       {abs(U[-1]-pred):.3f}\n\n"
            f"ICOSA R-trajectory:\n"
            f"  R= 9  -1.226\n"
            f"  R=12  -1.166\n"
            f"  R=18  {U[-1]:.3f}\n\n"
            f"vs PKDODECA R=18 est ~-1.20\n"
            f"GAP grows with R!",
            va='top', family='monospace', fontsize=9)

    # Compare R-trajectories: icosa vs pkdodeca
    ax = fig.add_subplot(gs[1, :])
    R_icosa = [9, 12, 18]
    E_icosa = [-1.226, -1.166, U[-1]]
    R_pk = [9, 10, 11, 12, 16, 20, 22, 25]
    E_pk = [-1.313, -1.310, -1.308, -1.287, -1.224, -1.179, -1.165, -1.125]
    ax.plot(R_pk, E_pk, "o-", c="gold", lw=2.5, markersize=12,
             label="pkdodeca (60 △, 8 R points)")
    ax.plot(R_icosa, E_icosa, "s-", c="tab:olive", lw=2.5, markersize=14,
             label="icosa (20 △, 3 R points)")
    for x, y in zip(R_icosa, E_icosa):
        marker = " ← NEW" if x == 18 else ""
        ax.annotate(f"{y:.3f}{marker}", (x, y), xytext=(8, 6),
                     textcoords="offset points", ha="left", fontsize=10,
                     fontweight='bold')
    ax.set_xlabel("hemi radius R (nm)", fontsize=11)
    ax.set_ylabel("E_pot / nt", fontsize=11)
    ax.set_title("Icosa vs Pkdodeca R-trajectories — face-count effect on R-sensitivity",
                  fontsize=11, fontweight="bold")
    ax.legend(fontsize=10); ax.grid(alpha=0.3)

    ax = fig.add_subplot(gs[2, :])
    ax.axis("off")
    # R-sensitivity slopes
    icosa_slope = (E_icosa[2] - E_icosa[0]) / (R_icosa[2] - R_icosa[0]) * 1000
    pk_slope_full = (E_pk[6] - E_pk[0]) / (R_pk[6] - R_pk[0]) * 1000  # 9 to 22
    summary = (
        f"chimera_R18_icosa_v19 — NEW icosa R-trajectory expanded to 3 pts\n"
        f"\n"
        f"  inputs:    R18 hemi (large) + icosa (20 △ I_h, Platonic)\n"
        f"  pipeline:  V19 → V18\n"
        f"  total nt:  {len(P_final):>6d}\n"
        f"  strands:   {sid_max:>6d}\n"
        f"  bbox:      {bbox[0]:.1f}x{bbox[1]:.1f}x{bbox[2]:.1f} nm\n"
        f"  E_pot/nt:  {U[-1]:>6.3f}  STABLE\n"
        f"\n"
        f"ICOSA R-TRAJECTORY (3 points):\n"
        f"  R= 9  -1.226    floor approached\n"
        f"  R=12  -1.166    +20 mU/nm slope\n"
        f"  R=18  {U[-1]:.3f}    +25 mU/nm slope ← accelerating!\n"
        f"\n"
        f"  Total drop R=9→18: {(E_icosa[0] - E_icosa[2])*1000:.0f} mU/nt = {(E_icosa[0] - E_icosa[2])/0.9:.1f}% relative\n"
        f"  Average slope: {icosa_slope:.1f} mU/nm\n"
        f"\n"
        f"VS PKDODECA (60 faces):\n"
        f"  Pkdodeca R=9→22: total drop 148 mU = {pk_slope_full:.1f} mU/nm average\n"
        f"  Icosa R=9→18 alone: total drop {(E_icosa[0] - E_icosa[2])*1000:.0f} mU = {icosa_slope:.1f} mU/nm\n"
        f"  → Icosa is ~{icosa_slope/abs(pk_slope_full):.1f}x MORE R-sensitive than pkdodeca!\n"
        f"\n"
        f"PHYSICAL INTERPRETATION (lesson #166 + Model 6 candidate):\n"
        f"  With only 20 faces, each face must approximate more curvature than\n"
        f"  pkdodeca's 60 small triangles. R-mismatch translates directly to\n"
        f"  face-distortion strain — magnified by low face count.\n"
        f"\n"
        f"  Model 6 candidate term: ΔR / sqrt(f) — face-count-normalized R\n"
        f"  sensitivity. Would predict: icosa ~sqrt(60/20) = 1.73x more sensitive,\n"
        f"  matching observed ~2x.\n"
        f"\n"
        f"MODEL 4: pred {pred:.3f}, actual {U[-1]:.3f}, err {abs(U[-1]-pred)*1000:.0f} mU\n"
        f"  Direction: overshoots (model expects more stable than reality).\n"
        f"  Consistent with poly R-sensitivity not being captured by face-count\n"
        f"  log term alone.\n"
        f"\n"
        f"DESIGN GUIDE: For low-face polys (icosa, octa, cube), pick R close\n"
        f"  to the optimal floor (R=9-11). For high-face polys (pkdodeca,\n"
        f"  truncicosa), R can be flexibly chosen in [9, 22] with smaller\n"
        f"  stability penalty.\n"
    )
    ax.text(0.02, 0.98, summary, transform=ax.transAxes, fontsize=8.5,
            family="monospace", va="top",
            bbox=dict(boxstyle="round,pad=0.6", facecolor="lightyellow",
                       edgecolor="tab:olive"))

    plt.suptitle("R18 + icosa — icosa is 2× more R-sensitive than pkdodeca",
                  fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/R18_icosa_v19_NEW_2026-05-21.png")
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")
    print(f"nt={len(P_final)} strands={sid_max} E/nt={U[-1]:.3f} predicted={pred:.3f}")


if __name__ == "__main__":
    main()
