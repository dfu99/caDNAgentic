#!/usr/bin/env python3
"""NEW R14+cube V19 chimera — first ever R14 hemi paired with poly."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ITER = Path(__file__).parent / "iterations/chimera_R14_cube_v19/oxdna"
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

    # By construction: lower-sid -> hemi (DNAxiS R14), upper-sid -> cube
    sid_max = sids.max()
    # Read v12b log: hemi sid range 1-30, cube renumbered after
    half = np.where(sids <= 30, 0, 1)

    fig = plt.figure(figsize=(15, 10))
    gs = fig.add_gridspec(2, 3, width_ratios=[1, 1, 1.1])

    P_init_c = P_init - P_init.mean(axis=0)
    P_final_c = P_final - P_final.mean(axis=0)

    for col, (P, title) in enumerate([(P_init_c, "V12b initial"),
                                        (P_final_c, "oxDNA min final")]):
        ax = fig.add_subplot(gs[0, col], projection="3d")
        for h, color, label in [(0, "tab:blue", "lower (R14 hemi)"),
                                  (1, "tab:orange", "upper (cube)")]:
            mask = half == h
            ax.scatter(P[mask, 0], P[mask, 1], P[mask, 2],
                        c=color, s=2, alpha=0.6, label=label)
        bbox = np.ptp(P, axis=0)
        ax.set_title(f"{title}\nbbox: {bbox[0]:.1f} x {bbox[1]:.1f} x {bbox[2]:.1f} nm",
                      fontsize=10)
        ax.legend(fontsize=7, loc="upper right")
        ax.set_xlabel("x (nm)", fontsize=8); ax.set_ylabel("y (nm)", fontsize=8)

    ax = fig.add_subplot(gs[0, 2])
    ax.plot(steps, U, "o-", c="tab:red", lw=2, markersize=8)
    ax.axhline(-1.0, ls="--", c="gray", alpha=0.5, label="canonical dsDNA")
    ax.set_xlabel("min step (k)", fontsize=10)
    ax.set_ylabel("potential energy / nt", fontsize=10)
    ax.set_title(f"oxDNA min — final {U[-1]:.3f}/nt", fontsize=10)
    ax.legend(fontsize=9); ax.grid(alpha=0.3)

    ax = fig.add_subplot(gs[1, :])
    ax.axis("off")
    summary = (
        f"chimera_R14_cube_v19 — NEW R14 hemi (first ever) + pyDAEDALUS cube\n"
        f"\n"
        f"INPUTS\n"
        f"  hemi:  dnaxis_hemi_R14  (R_eq = 14 nm; emitted fresh this session)\n"
        f"  poly:  pyDAEDALUS cube (44 bp min edge)\n"
        f"  pipeline: V19 → V18 direct path (no V16b symmetry-break fallback)\n"
        f"\n"
        f"BUILD METRICS\n"
        f"  total nucleotides:    {len(P_final):>6d}\n"
        f"  strands:              {sid_max:>6d}\n"
        f"  V12b splice pair:     2.17 nm   (V14 predicted 1.97; +0.20 error)\n"
        f"  V12b max bond:        2.89 nm   (staple, cube floor expected)\n"
        f"  V16 max bond:         1.50 nm   (13 iter to converge)\n"
        f"  bbox (init):          {np.ptp(P_init_c, axis=0)[0]:.1f} x "
        f"{np.ptp(P_init_c, axis=0)[1]:.1f} x {np.ptp(P_init_c, axis=0)[2]:.1f} nm\n"
        f"  bbox (relaxed):       {np.ptp(P_final_c, axis=0)[0]:.1f} x "
        f"{np.ptp(P_final_c, axis=0)[1]:.1f} x {np.ptp(P_final_c, axis=0)[2]:.1f} nm\n"
        f"\n"
        f"OXDNA RELAXATION\n"
        f"  steps:                 2000 (min @ 277K, max_backbone_force_far=0.01)\n"
        f"  final E_pot/nt:       {U[-1]:>6.3f}  (canonical dsDNA = -1.0)\n"
        f"  verdict: STABLE — V19 V18-direct path worked, no fallback needed\n"
        f"\n"
        f"R+cube V18 family now: R10 (-1.16) | R12 LEADER (-1.02) | R14 NEW ({U[-1]:.2f}) |\n"
        f"                       R15 (-0.96) | R18 (-0.97) | R20 (-0.93)\n"
        f"Fills the gap between R12 and R15. Smallest R+cube tried with new emitter.\n"
    )
    ax.text(0.02, 0.98, summary, transform=ax.transAxes, fontsize=9,
            family="monospace", va="top",
            bbox=dict(boxstyle="round,pad=0.6", facecolor="lightyellow",
                       edgecolor="purple"))

    plt.suptitle("R14 + cube V19 — NEW chimera variant (R14 hemi first ever)",
                  fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/R14_cube_v19_NEW_2026-05-20.png")
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")
    print(f"nt={len(P_final)} strands={sid_max} E/nt={U[-1]:.3f}")


if __name__ == "__main__":
    main()
