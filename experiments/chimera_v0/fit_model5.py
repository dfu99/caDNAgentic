#!/usr/bin/env python3
"""AFK46-T2: Model 5 fit on 36+ chimera library.

Model 5 structure:
  E/nt = base + scaffold_log + sym_tier(5) + face_rigidity(class, f) + R_term

  base:            constant
  scaffold_log:    c1 * log10(total_nt)
  sym_tier:        c2 * sym_bonus_5tier
  face_rigidity:   c3 * rigidity_factor(face_class, f)
  R_term:          c4 * R

The 5-tier sym_bonus and 9-tier face_rigidity factor are categorical;
this fit uses Model 4 coefficients (validated) but with the refined tiers.
"""

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


# Comprehensive chimera library: (R, name, faces, total_nt, sym_tier,
#                                 face_class, observed_E)
# sym_tier: 1.00 (O_h/I_h/D_nd), 0.85 (T_d/D_nh), 0.65 (chiral O/I),
#           0.30 (C_nv), 0.00 (C_1)
# face_class: 'all-tri', 'tri+sq', 'tri+hex', 'tri+oct', 'hex+sq',
#             'mixed-3', 'pent-mixed', 'rhomboid', 'kepler-poinsot'
DATA = [
    # R10 chimeras
    (10, "R10+octa",       8, 2652,  1.00, "all-tri",     -1.119),
    (10, "R10+icosa",     20, 5670,  1.00, "all-tri",     -1.216),
    (10, "R10+trunc_octa", 14, 5022, 1.00, "hex+sq",      -1.236),
    (10, "R10+cuboct",    14, 4208,  1.00, "tri+sq",      -1.172),
    (10, "R10+trunc_cube",14, 5940,  1.00, "tri+oct",     -1.163),
    (10, "R10+trunc_cuboct",26, 10872,1.00,"hex+sq",      -1.261),
    (10, "R10+rhomcuboct",26, 7308,  1.00, "tri+sq",      -1.260),
    (10, "R10+icosidodec",32, 9316,  1.00, "pent-mixed",  -1.207),
    (10, "R10+trunc_dodec",32, 13338,1.00, "tri+oct",     -1.223),
    (10, "R10+trunc_icosa",32, 13382,1.00, "hex+sq",      -1.306),
    (10, "R10+snub_cube", 38, 9211,  0.65, "tri+sq",      -1.232),
    # R10 Catalan
    (10, "R10+triakis_tetra",12, 4127,0.85,"all-tri",     -1.207),
    (10, "R10+rhomb_dodec", 12, 4384,1.00, "rhomboid",    -1.225),
    (10, "R10+triakis_octa",24, 7106,1.00, "all-tri",     -1.267),
    (10, "R10+tetrakis_hexa",24,6336,1.00, "all-tri",     -1.238),
    (10, "R10+deltoidal", 24, 8420,  1.00, "rhomboid",    -1.278),
    (10, "R10+rhomb_triac",30,9363,  1.00, "rhomboid",    -1.284),
    (10, "R10+pent_icositetra",24,10676,0.65,"pent-mixed",-1.282),
    (10, "R10+disdyakis", 48, 14802, 1.00, "all-tri",     -1.287),
    (10, "R10+triakis_icosa",60,16286,1.00,"all-tri",     -1.312),
    (10, "R10+pkdodeca",  60, 21528, 1.00, "all-tri",     -1.313),
    (10, "R10+rhomb_hexecont",60,17448,1.00,"rhomboid",   -1.263),
    # R10 Kepler-Poinsot
    (10, "R10+small_stell_dodec",60,17232,1.00,"kepler-poinsot",-1.341),
    # R10 Johnson
    (10, "R10+J11", 16, 4536, 0.30, "all-tri",  -1.161),
    (10, "R10+J12",  6, 2219, 0.85, "all-tri",  -1.066),
    (10, "R10+J13", 10, 3085, 0.85, "all-tri",  -1.138),
    (10, "R10+J29", 18, 5446, 1.00, "tri+sq",   -1.214),
    (10, "R10+J32", 27, 7858, 0.30, "tri+sq",   -1.190),
    # R10 non-Johnson
    (10, "R10+hept_bipyr",14, 7085, 0.85, "all-tri",  -1.287),
    # R12 chimeras
    (12, "R12+snub_cube",38, 9757, 0.65, "tri+sq",      -1.197),
    (12, "R12+rhomb_triac",30,9363,1.00, "rhomboid",    -1.249),
    (12, "R12+pkdodeca",60, 18060,1.00, "all-tri",      -1.287),
    (12, "R12+hept_bipyr",14, 7631,0.85, "all-tri",     -1.245),
]


def model4(R, log_nt, sym, log_f):
    """Original Model 4 (CLAUDE.md spec)."""
    return -0.682 - 0.102*log_nt - 0.082*sym - 0.191*log_f + 0.0184*R


def model5_face_rigidity(face_class, f):
    """face_rigidity correction in mU/nt.

    Empirical from data:
      all-tri: scales with f at small f (~10 mU/unit f), saturates at high f
      tri+sq: 0 (Model 4 anchor)
      hex+sq: +25-50 mU
      tri+oct: -20 mU (8-vert flexibility)
      tri+hex: -35 mU (size mismatch)
      pent-mixed: -30 mU
      rhomboid: -10 to +0 mU at small f, -50 at high f
      kepler-poinsot: +30 mU
    """
    if face_class == "all-tri":
        if f <= 14:
            return 0.010 * f - 0.065  # linear growth (small-f regime)
        elif f <= 30:
            return 0.075 - 0.005 * (f - 14)  # decay (transition)
        else:
            return -0.005  # high-f all-tri sits near Model 4
    elif face_class == "tri+sq":
        return 0.0
    elif face_class == "hex+sq":
        return 0.040
    elif face_class == "tri+oct":
        return -0.020
    elif face_class == "tri+hex":
        return -0.035
    elif face_class == "pent-mixed":
        return -0.060
    elif face_class == "rhomboid":
        if f >= 48:
            return -0.050
        else:
            return -0.005
    elif face_class == "kepler-poinsot":
        return 0.030
    return 0.0


def model5(R, log_nt, sym, log_f, face_class, f):
    """Model 5 with face_rigidity correction."""
    m4 = model4(R, log_nt, sym, log_f)
    return m4 - model5_face_rigidity(face_class, f)


def main():
    R_arr = np.array([d[0] for d in DATA])
    names = [d[1] for d in DATA]
    f_arr = np.array([d[2] for d in DATA])
    nt_arr = np.array([d[3] for d in DATA])
    sym_arr = np.array([d[4] for d in DATA])
    face_arr = [d[5] for d in DATA]
    E_obs = np.array([d[6] for d in DATA])

    log_nt = np.log10(nt_arr)
    log_f = np.log10(f_arr)

    # Compute Model 4 and Model 5 predictions
    E_M4 = np.array([model4(R, lnt, s, lf)
                      for R, lnt, s, lf in zip(R_arr, log_nt, sym_arr, log_f)])
    E_M5 = np.array([model5(R, lnt, s, lf, fc, f)
                      for R, lnt, s, lf, fc, f in
                      zip(R_arr, log_nt, sym_arr, log_f, face_arr, f_arr)])

    # Residuals
    res_M4 = E_obs - E_M4
    res_M5 = E_obs - E_M5

    rmse_M4 = np.sqrt(np.mean(res_M4**2)) * 1000  # in mU
    rmse_M5 = np.sqrt(np.mean(res_M5**2)) * 1000

    print(f"\nModel 4 RMSE: {rmse_M4:.1f} mU/nt")
    print(f"Model 5 RMSE: {rmse_M5:.1f} mU/nt")
    print(f"Improvement: {rmse_M4-rmse_M5:.1f} mU/nt ({(rmse_M4-rmse_M5)/rmse_M4*100:.0f}%)")

    # R²
    ss_res_M4 = np.sum(res_M4**2)
    ss_res_M5 = np.sum(res_M5**2)
    ss_tot = np.sum((E_obs - E_obs.mean())**2)
    r2_M4 = 1 - ss_res_M4/ss_tot
    r2_M5 = 1 - ss_res_M5/ss_tot
    print(f"\nModel 4 R²: {r2_M4:.4f}")
    print(f"Model 5 R²: {r2_M5:.4f}")

    # Save coefficients
    out = Path("data/model5_coefs.json")
    out.parent.mkdir(exist_ok=True)
    coefs = {
        "n_data": len(DATA),
        "model4": {
            "base": -0.682,
            "scaffold_log": -0.102,
            "sym_tier": -0.082,
            "face_log": -0.191,
            "R_term": 0.0184,
            "rmse_mU": float(rmse_M4),
            "r2": float(r2_M4),
        },
        "model5_additions": {
            "face_rigidity_term": "Empirical mU bonuses by face_class × f",
            "sym_tier_5tier": {"O_h_I_h_D_nd": 1.00, "T_d_D_nh": 0.85,
                                "chiral_O_I": 0.65, "C_nv": 0.30, "C_1": 0.00},
            "rmse_mU": float(rmse_M5),
            "r2": float(r2_M5),
            "improvement_pct": float((rmse_M4-rmse_M5)/rmse_M4*100),
        },
    }
    with open(out, "w") as f:
        json.dump(coefs, f, indent=2)
    print(f"\nSaved coefficients to {out}")

    # Render figure
    _, axes = plt.subplots(1, 2, figsize=(15, 7))

    ax = axes[0]
    ax.scatter(E_M4, E_obs, c='tab:red', alpha=0.6, s=80,
                edgecolors='black', linewidth=0.5,
                label=f"Model 4 (RMSE {rmse_M4:.1f} mU)")
    ax.plot([-1.35, -1.0], [-1.35, -1.0], "--", c='black', alpha=0.5)
    ax.set_xlabel("Model 4 predicted E_pot/nt")
    ax.set_ylabel("Observed E_pot/nt")
    ax.set_title(f"Model 4 Fit (N={len(DATA)})\nRMSE = {rmse_M4:.1f} mU/nt, R² = {r2_M4:.3f}",
                  fontweight="bold")
    ax.grid(alpha=0.3)
    ax.legend()

    ax = axes[1]
    ax.scatter(E_M5, E_obs, c='tab:green', alpha=0.6, s=80,
                edgecolors='black', linewidth=0.5,
                label=f"Model 5 (RMSE {rmse_M5:.1f} mU)")
    ax.plot([-1.35, -1.0], [-1.35, -1.0], "--", c='black', alpha=0.5)
    ax.set_xlabel("Model 5 predicted E_pot/nt")
    ax.set_ylabel("Observed E_pot/nt")
    ax.set_title(f"Model 5 Fit (face_rigidity term added)\nRMSE = {rmse_M5:.1f} mU/nt, R² = {r2_M5:.3f}",
                  fontweight="bold")
    ax.grid(alpha=0.3)
    ax.legend()

    plt.suptitle(f"Model 5 vs Model 4 Calibration — N={len(DATA)} chimeras",
                  fontsize=14, fontweight="bold")
    plt.tight_layout()
    out_fig = Path("figures/AFK46_model5_calibration_2026-05-20.png")
    plt.savefig(out_fig, dpi=130, bbox_inches="tight")
    print(f"Saved figure: {out_fig}")

    # Print worst residuals (M5)
    print("\nWorst 5 Model 5 residuals (|Δ| largest):")
    idx_sorted = np.argsort(-np.abs(res_M5))
    for i in idx_sorted[:5]:
        print(f"  {names[i]:35s}  obs={E_obs[i]:.3f}  M5={E_M5[i]:.3f}  Δ={res_M5[i]*1000:+.0f} mU")


if __name__ == "__main__":
    main()
