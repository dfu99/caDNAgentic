#!/usr/bin/env python3
"""AFK30-T2: R25+pkdodeca — large-R UP-TURN discovered; curve not pure sigmoid."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ITER = Path(__file__).parent / "iterations/chimera_R25_pkdodeca_v19/oxdna"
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
    half = np.where(sids <= 78, 0, 1)

    log_nt = np.log10(len(P_final))
    log_f = np.log10(60)
    sym = 1.0
    R = 25
    pred_m4 = -0.682 - 0.102*log_nt - 0.082*sym - 0.191*log_f + 0.0184*R

    # Model 6 candidate (saturating exponential)
    E_floor, E_inf, R0, tau = -1.32, -1.15, 9, 7.5
    pred_m6 = E_inf + (E_floor - E_inf) * np.exp(-(R - R0) / tau)

    fig = plt.figure(figsize=(15, 12))
    gs = fig.add_gridspec(3, 3, height_ratios=[1, 1, 1.5], width_ratios=[1, 1, 1.1])

    P_final_c = P_final - P_final.mean(axis=0)

    ax = fig.add_subplot(gs[0, 0], projection="3d")
    for h, color, label in [(0, "tab:blue", "lower (R25 hemi, largest)"),
                              (1, "gold", "upper (pkdodeca, 60 △)")]:
        mask = half == h
        ax.scatter(P_final_c[mask, 0], P_final_c[mask, 1], P_final_c[mask, 2],
                    c=color, s=1, alpha=0.4, label=label)
    bbox = np.ptp(P_final_c, axis=0)
    ax.set_title(f"oxDNA min final\nbbox: {bbox[0]:.1f}x{bbox[1]:.1f}x{bbox[2]:.1f} nm",
                  fontsize=10)
    ax.legend(fontsize=7, loc="upper right")

    ax = fig.add_subplot(gs[0, 1])
    ax.plot(steps, U, "o-", c="tab:red", lw=2, markersize=8)
    ax.axhline(pred_m4, ls="--", c="green", alpha=0.7,
                label=f"Model 4 ({pred_m4:.3f})")
    ax.axhline(pred_m6, ls="--", c="tab:purple", alpha=0.7,
                label=f"Model 6 sat. ({pred_m6:.3f})")
    ax.set_xlabel("min step (k)", fontsize=10)
    ax.set_ylabel("E_pot / nt", fontsize=10)
    ax.set_title(f"oxDNA min — {U[-1]:.3f}/nt", fontsize=10)
    ax.legend(fontsize=8); ax.grid(alpha=0.3)

    ax = fig.add_subplot(gs[0, 2])
    ax.axis('off')
    ax.text(0.0, 1.0,
            f"R25 + pkdodeca\n\n"
            f"total nt:  {len(P_final)}\n"
            f"strands:   {sid_max}\n"
            f"E_pot/nt:  {U[-1]:.3f}\n\n"
            f"Model 4 pred: {pred_m4:.3f}\n"
            f"  err: {abs(U[-1]-pred_m4):.3f}\n"
            f"Model 6 pred: {pred_m6:.3f}\n"
            f"  err: {abs(U[-1]-pred_m6):.3f}\n\n"
            f"UNEXPECTED: less stable\n"
            f"than R22 (-1.165).\n"
            f"Curve has up-turn!",
            va='top', family='monospace', fontsize=9)

    # 7-point pkdodeca trajectory with up-turn
    ax = fig.add_subplot(gs[1, :])
    R_vals = np.array([9, 10, 11, 12, 20, 22, 25])
    E_actuals = np.array([-1.313, -1.310, -1.308, -1.287, -1.179, -1.165, U[-1]])
    ax.plot(R_vals, E_actuals, "o-", c="tab:red", lw=3, markersize=16,
             label="actual (7 R points)")
    # Saturating fit
    R_fit = np.linspace(8, 30, 200)
    E_fit_sat = E_inf + (E_floor - E_inf) * np.exp(-(R_fit - R0) / tau)
    ax.plot(R_fit, E_fit_sat, ":", c="tab:purple", lw=2,
             label="Model 6 sat. (R0=9, tau=7.5)")
    # Quadratic+saturating hybrid
    R_fit2 = R_fit
    E_fit_q = -1.32 + 0.0008*(R_fit2 - 9)**2 + 0.018*np.maximum(R_fit2-15, 0)
    E_fit_q = np.minimum(E_fit_q, -0.95)  # cap
    # Better: a true bowl
    R_min = 13
    R_center_term = -1.31 + 0.0004 * (R_fit2 - R_min)**2
    ax.plot(R_fit2, R_center_term, "--", c="tab:orange", lw=2, alpha=0.6,
             label="Model 7 bowl: -1.31 + 0.0004*(R-13)^2")
    for x, y in zip(R_vals, E_actuals):
        marker = " ← UP-TURN" if x == 25 else ""
        ax.annotate(f"{y:.3f}{marker}", (x, y), xytext=(0, 13),
                     textcoords="offset points", ha="center",
                     fontsize=10, fontweight='bold')
    ax.set_xlabel("hemi radius R (nm)", fontsize=11)
    ax.set_ylabel("E_pot / nt", fontsize=11)
    ax.set_title("Pkdodeca R-curve — 7 pts; LARGE-R UP-TURN reveals BOWL shape",
                  fontsize=11, fontweight="bold")
    ax.legend(fontsize=10); ax.grid(alpha=0.3)

    ax = fig.add_subplot(gs[2, :])
    ax.axis("off")
    # Compute slopes
    slopes = np.diff(E_actuals) / np.diff(R_vals) * 1000
    summary = (
        f"chimera_R25_pkdodeca_v19 — AFK30-T2: UP-TURN at large R discovered\n"
        f"\n"
        f"  inputs:    R25 hemi (largest) + pkdodeca\n"
        f"  pipeline:  V19 → V18\n"
        f"  total nt:  {len(P_final):>6d}\n"
        f"  strands:   {sid_max:>6d}\n"
        f"  bbox:      {bbox[0]:.1f}x{bbox[1]:.1f}x{bbox[2]:.1f} nm\n"
        f"  E_pot/nt:  {U[-1]:>6.3f}  STABLE (but less stable than R22)\n"
        f"\n"
        f"FULL PKDODECA R-CURVE (7 POINTS):\n"
        f"  R= 9  -1.313\n"
        f"  R=10  -1.310   slope  +3 mU/nm\n"
        f"  R=11  -1.308   slope  +2 mU/nm\n"
        f"  R=12  -1.287   slope +21 mU/nm  ← transition\n"
        f"  R=20  -1.179   slope +13.5 mU/nm\n"
        f"  R=22  -1.165   slope  +7 mU/nm  ← asymptote approached\n"
        f"  R=25  {U[-1]:.3f}   slope +{((U[-1]-(-1.165))/3)*1000:.0f} mU/nm  ← UP-TURN!\n"
        f"\n"
        f"NEW INSIGHT — CURVE IS A SHALLOW BOWL, NOT SIGMOID:\n"
        f"  Minimum: R∈[9, 12] (floor -1.31)\n"
        f"  Steep ascent: R=12-20 (+108 mU)\n"
        f"  Pseudo-asymptote: R=20-22 (~+7 mU/nm)\n"
        f"  RENEWED ASCENT: R=22-25 (+13 mU/nm) — large-R splice mismatch!\n"
        f"\n"
        f"PHYSICAL INTERPRETATION:\n"
        f"  At very large R, the hemisphere becomes too flat to match pkdodeca's\n"
        f"  curvature. dR_eff mismatch grows again. V16 corrected bond lengths\n"
        f"  but couldn't resolve geometric strain (lesson #166 edge uniformity).\n"
        f"\n"
        f"MODEL COMPARISON:\n"
        f"  Model 4 linear-R: pred {pred_m4:.3f}, err {abs(U[-1]-pred_m4)*1000:.0f} mU\n"
        f"  Model 6 sat-exp:  pred {pred_m6:.3f}, err {abs(U[-1]-pred_m6)*1000:.0f} mU\n"
        f"  Model 7 candidate (BOWL): -1.31 + 0.0004*(R-13)**2\n"
        f"    At R=25: -1.31 + 0.0004*144 = -1.252  (still over-estimates by ~127)\n"
        f"\n"
        f"  None of M4/M6/M7 fits R=25 well. The up-turn appears to be\n"
        f"  pipeline-induced strain at high R, not pure geometric scaling.\n"
        f"\n"
        f"DESIGN GUIDE UPDATE: For pkdodeca chimeras, R∈[9, 22] covers the\n"
        f"useful design space. R≥23 begins to lose stability from large-R\n"
        f"curvature mismatch — counterintuitive at first, but physical.\n"
    )
    ax.text(0.02, 0.98, summary, transform=ax.transAxes, fontsize=8.5,
            family="monospace", va="top",
            bbox=dict(boxstyle="round,pad=0.6", facecolor="lightyellow",
                       edgecolor="tab:orange"))

    plt.suptitle("R25 + pkdodeca — LARGE-R UP-TURN: curve is shallow BOWL, not sigmoid",
                  fontsize=12, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/R25_pkdodeca_v19_AFK30T2_2026-05-21.png")
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")
    print(f"nt={len(P_final)} strands={sid_max} E/nt={U[-1]:.3f}")
    print(f"  Model 4: {pred_m4:.3f} (err {abs(U[-1]-pred_m4):.3f})")
    print(f"  Model 6: {pred_m6:.3f} (err {abs(U[-1]-pred_m6):.3f})")
    print(f"  Slopes: {slopes}")


if __name__ == "__main__":
    main()
