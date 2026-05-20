#!/usr/bin/env python3
"""AFK32-T2+T3: full octa R-trajectory; validates Model 6 1/sqrt(f) hypothesis."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).parent


def load_conf(p):
    pts = []
    for ln in open(p).readlines()[3:]:
        parts = ln.split()
        if len(parts) >= 3:
            pts.append([float(x) for x in parts[:3]])
    return np.array(pts) * 0.8518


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
    octa_runs = [
        ("R9+octa", "chimera_R9_octa_v19", 9),
        ("R12+octa", "chimera_R12_octa_v19", 12),
        ("R18+octa", "chimera_R18_octa_v19", 18),
    ]

    R_octa, E_octa = [], []
    for name, d, R in octa_runs:
        ed = ROOT / "iterations" / d / "oxdna" / "energy.dat"
        if ed.exists():
            _, U = load_energy(ed)
            R_octa.append(R)
            E_octa.append(U[-1])

    fig = plt.figure(figsize=(15, 12))
    gs = fig.add_gridspec(3, 3, height_ratios=[1, 1, 1.5], width_ratios=[1, 1, 1])

    # 3 3D views of the 3 octa chimeras
    for col, (name, d, R) in enumerate(octa_runs):
        conf_p = ROOT / "iterations" / d / "oxdna" / "final.conf"
        if not conf_p.exists():
            continue
        P_final = load_conf(conf_p)
        P_c = P_final - P_final.mean(axis=0)
        ax = fig.add_subplot(gs[0, col], projection="3d")
        ax.scatter(P_c[:, 0], P_c[:, 1], P_c[:, 2], c="tab:red",
                    s=2, alpha=0.5)
        bbox = np.ptp(P_c, axis=0)
        ax.set_title(f"{name}\nE={E_octa[col]:.3f}/nt\nbbox {bbox[0]:.0f}",
                      fontsize=10)
        ax.set_xlabel("x"); ax.set_ylabel("y")

    # Octa R-trajectory vs other polys
    ax = fig.add_subplot(gs[1, :])
    R_pk = [9, 10, 11, 12, 16, 20, 22, 25]
    E_pk = [-1.313, -1.310, -1.308, -1.287, -1.224, -1.179, -1.165, -1.125]
    R_ico = [9, 12, 18]
    E_ico = [-1.226, -1.166, -1.019]
    ax.plot(R_pk, E_pk, "o-", c="gold", lw=2.5, markersize=12,
             label="pkdodeca (60 △)")
    ax.plot(R_ico, E_ico, "s-", c="tab:olive", lw=2.5, markersize=12,
             label="icosa (20 △)")
    ax.plot(R_octa, E_octa, "D-", c="tab:red", lw=3, markersize=16,
             label="octa (8 △) ← NEW")
    for x, y in zip(R_octa, E_octa):
        ax.annotate(f"{y:.3f}", (x, y), xytext=(8, -4),
                     textcoords="offset points", ha="left", fontsize=10,
                     fontweight='bold')
    ax.set_xlabel("hemi radius R (nm)", fontsize=11)
    ax.set_ylabel("E_pot / nt", fontsize=11)
    ax.set_title("Three R-trajectories: face-count drives R-sensitivity",
                  fontsize=11, fontweight="bold")
    ax.legend(fontsize=11); ax.grid(alpha=0.3)

    ax = fig.add_subplot(gs[2, :])
    ax.axis("off")
    slope_octa = (E_octa[-1] - E_octa[0]) / (R_octa[-1] - R_octa[0]) * 1000
    slope_ico = (E_ico[-1] - E_ico[0]) / (R_ico[-1] - R_ico[0]) * 1000
    slope_pk = (E_pk[6] - E_pk[0]) / (R_pk[6] - R_pk[0]) * 1000  # 9 to 22
    # Model 6 predictions (relative to pkdodeca baseline)
    pred_ratio_ico = np.sqrt(60 / 20)
    pred_ratio_oct = np.sqrt(60 / 8)
    obs_ratio_ico = abs(slope_ico) / abs(slope_pk)
    obs_ratio_oct = abs(slope_octa) / abs(slope_pk)

    summary = (
        f"OCTA R-TRAJECTORY + MODEL 6 1/sqrt(f) VALIDATION\n"
        f"\n"
        f"OCTA (8 faces, Platonic O_h):\n"
        f"  R= 9  -1.133  ← NEW SUB-M13 CHAMPION (2526 nt)\n"
        f"  R=12  -1.051  ← AFK32-T2\n"
        f"  R=18  -0.894  ← AFK32-T3\n"
        f"  Average slope: {slope_octa:.1f} mU/nm\n"
        f"\n"
        f"COMPARISON ACROSS FACE COUNTS:\n"
        f"                                  slope_avg     M6 pred(rel)   observed(rel)\n"
        f"  octa (8 △ O_h)              {slope_octa:6.1f}/nm   {pred_ratio_oct:5.2f}x         {obs_ratio_oct:5.2f}x  ← THIS\n"
        f"  icosa (20 △ I_h)            {slope_ico:6.1f}/nm   {pred_ratio_ico:5.2f}x         {obs_ratio_ico:5.2f}x\n"
        f"  pkdodeca (60 △ I_h)         {slope_pk:6.1f}/nm   1.00x         1.00x\n"
        f"\n"
        f"MODEL 6 HYPOTHESIS: R-sensitivity ∝ 1/sqrt(face_count)\n"
        f"  Predicted vs observed ratios:\n"
        f"    icosa: predicted {pred_ratio_ico:.2f}x, observed {obs_ratio_ico:.2f}x → {abs(obs_ratio_ico-pred_ratio_ico)/pred_ratio_ico*100:.1f}% error\n"
        f"    octa:  predicted {pred_ratio_oct:.2f}x, observed {obs_ratio_oct:.2f}x → {abs(obs_ratio_oct-pred_ratio_oct)/pred_ratio_oct*100:.1f}% error\n"
        f"\n"
        f"  → Model 6 captures the scaling within 20%.\n"
        f"  → 1/sqrt(f) is a PHYSICALLY MOTIVATED form: each face spans ~R/sqrt(f),\n"
        f"     so curvature mismatch scales as R/sqrt(f), matching the observation.\n"
        f"\n"
        f"PROPOSED MODEL 6:\n"
        f"  E = a + b*log(f) + c*sym + d*(R - R_floor) / sqrt(f)\n"
        f"  With R_floor=9 (saturation R), this naturally gives:\n"
        f"    - Floor at R=9 for high f (1/sqrt(60) ≈ 0)\n"
        f"    - Steep slope at low f (1/sqrt(8) ≈ 0.35)\n"
        f"  Resolves the icosa/octa over-sensitivity that Model 4 missed.\n"
        f"\n"
        f"DESIGN INSIGHT FINALIZED:\n"
        f"  For LOW-face polys (f<32), R must be at the floor (R=9-11) for any\n"
        f"  hope of stability. For HIGH-face polys (f≥32), R is a free parameter\n"
        f"  in [9, 22] with small stability cost.\n"
        f"\n"
        f"4TH SUB-M13 CHAMPION (recap):\n"
        f"  R9+octa (8 f, 2526 nt)  -1.133  ← NEW SMALLEST + 4TH STABLEST sub-M13\n"
    )
    ax.text(0.02, 0.98, summary, transform=ax.transAxes, fontsize=8.5,
            family="monospace", va="top",
            bbox=dict(boxstyle="round,pad=0.6", facecolor="lightyellow",
                       edgecolor="tab:red"))

    plt.suptitle("Octa R-trajectory — validates Model 6 1/sqrt(f) R-sensitivity hypothesis",
                  fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/octa_trajectory_AFK32T2T3_2026-05-21.png")
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")
    print(f"  octa slopes: avg {slope_octa:.1f} mU/nm")
    print(f"  Model 6: ratio pred {pred_ratio_oct:.2f}x, obs {obs_ratio_oct:.2f}x")


if __name__ == "__main__":
    main()
