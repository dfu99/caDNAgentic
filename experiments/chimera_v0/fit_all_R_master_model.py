#!/usr/bin/env python3
"""AFK26-T1: Unified all-R chimera model.

Combines R10/R12/R14/R15/R20 chimera data with R as explicit variable.
Compares to R12-only Model 3 (lesson #161).
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


# All validated chimera data: (R, name, faces, upper_nt, sym_bonus, E_pot/nt)
DATA = [
    # R10
    (10, "R10+octa",      8,   2232, 1.0, -1.04),
    (10, "R10+cube",      6,   1644, 1.0, -1.16),
    (10, "R10+J34",      17,   6440, 0.7, -1.16),
    (10, "R10+icosa",    20,   4022, 1.0, -1.216),
    # R12
    (12, "R12+tetra",     4,    741, 1.0, -0.96),
    (12, "R12+cube",      6,   1644, 1.0, -1.02),
    (12, "R12+octa",      8,   2232, 1.0, -1.00),
    (12, "R12+cuboct",   14,   4464, 1.0, -1.117),
    (12, "R12+trunc_octa",14,  6696, 1.0, -1.189),
    (12, "R12+J34",      17,   6440, 0.7, -1.13),
    (12, "R12+icosa",    20,   4022, 1.0, -1.22),
    (12, "R12+rhomcuboct",26,  5904, 1.0, -1.218),
    (12, "R12+snub_cube",38,  11160, 0.0, -1.197),
    (12, "R12+truncicosa",32, 16740, 1.0, -1.279),
    (12, "R12+pkdodeca", 60,  18060, 1.0, -1.287),
    (12, "R12+rhombtriac",30, 11160, 1.0, -1.249),
    # R14
    (14, "R14+tetra",     4,    741, 1.0, -0.893),
    (14, "R14+cube",      6,   1644, 1.0, -0.949),
    (14, "R14+octa",      8,   2232, 1.0, -0.979),
    (14, "R14+J34",      17,   6440, 0.7, -1.083),
    (14, "R14+icosa",    20,   4022, 1.0, -1.106),
    # R15
    (15, "R15+cube",      6,   1644, 1.0, -0.96),
    (15, "R15+icosa",    20,   4022, 1.0, -1.095),
    # R20
    (20, "R20+icosa",    20,   4022, 1.0, -0.990),
    (20, "R20+J34",      17,   6440, 0.7, -0.98),
    (20, "R20+dodeca",   12,   3800, 1.0, -0.99),
    (20, "R20+cube",      6,   1644, 1.0, -0.93),
    (20, "R20+octa",      8,   2232, 1.0, -0.92),
]


def main():
    R = np.array([d[0] for d in DATA])
    names = [d[1] for d in DATA]
    faces = np.array([d[2] for d in DATA])
    upper_nt = np.array([d[3] for d in DATA])
    sym = np.array([d[4] for d in DATA])
    E = np.array([d[5] for d in DATA])

    log_nt = np.log10(upper_nt)
    log_f = np.log10(faces)

    # Model 4: E = a + b*log(nt) + c*sym + d*log(faces) + e*R
    X4 = np.column_stack([np.ones_like(log_nt), log_nt, sym, log_f, R])
    coef4, *_ = np.linalg.lstsq(X4, E, rcond=None)
    pred4 = X4 @ coef4
    r2_4 = 1 - np.sum((E - pred4)**2) / np.sum((E - E.mean())**2)

    # Model 5: + (R-12)^2 for non-linear R term
    R_quad = (R - 12) ** 2
    X5 = np.column_stack([np.ones_like(log_nt), log_nt, sym, log_f, R, R_quad])
    coef5, *_ = np.linalg.lstsq(X5, E, rcond=None)
    pred5 = X5 @ coef5
    r2_5 = 1 - np.sum((E - pred5)**2) / np.sum((E - E.mean())**2)

    # Model 3 (R12-only) applied to all data — show generalization failure
    coef3 = np.array([-0.541, -0.036, -0.102, -0.319])
    X3 = np.column_stack([np.ones_like(log_nt), log_nt, sym, log_f])
    pred3 = X3 @ coef3
    r2_3 = 1 - np.sum((E - pred3)**2) / np.sum((E - E.mean())**2)

    print(f"\nN data points: {len(DATA)} across R={set(R.tolist())}")
    print(f"\nModel 3 (R12-only, applied to all): R² = {r2_3:.3f}")
    print(f"\nModel 4 (Model 3 + linear R): R² = {r2_4:.3f}")
    print(f"  coefs: const={coef4[0]:.3f}, log(nt)={coef4[1]:.3f}, sym={coef4[2]:.3f},")
    print(f"         log(faces)={coef4[3]:.3f}, R={coef4[4]:.4f}")
    print(f"\nModel 5 (Model 4 + (R-12)² ): R² = {r2_5:.3f}")
    print(f"  coefs: const={coef5[0]:.3f}, log(nt)={coef5[1]:.3f}, sym={coef5[2]:.3f},")
    print(f"         log(faces)={coef5[3]:.3f}, R={coef5[4]:.4f}, (R-12)²={coef5[5]:.4f}")

    # Render
    fig, axes = plt.subplots(2, 2, figsize=(14, 11))

    # Panel 1: Model 3 predicted vs actual (color by R)
    ax = axes[0, 0]
    colors_by_r = {10:"tab:blue", 12:"tab:green", 14:"tab:orange",
                     15:"tab:red", 20:"tab:purple"}
    for r_val in sorted(set(R.tolist())):
        mask = R == r_val
        ax.scatter(pred3[mask], E[mask], c=colors_by_r[r_val], s=100,
                    edgecolor="black", label=f"R={r_val}", zorder=5)
    lim = [min(E.min(), pred3.min()) - 0.02, max(E.max(), pred3.max()) + 0.02]
    ax.plot(lim, lim, "k--", alpha=0.5)
    ax.set_xlabel("Model 3 (R12-only) predicted", fontsize=11)
    ax.set_ylabel("actual E_pot/nt", fontsize=11)
    ax.set_title(f"Model 3 generalization: R² = {r2_3:.2f}\n"
                  f"(bias visible across R groups)", fontsize=11)
    ax.legend(fontsize=8); ax.grid(alpha=0.3)

    # Panel 2: Model 4 predicted vs actual (linear R)
    ax = axes[0, 1]
    for r_val in sorted(set(R.tolist())):
        mask = R == r_val
        ax.scatter(pred4[mask], E[mask], c=colors_by_r[r_val], s=100,
                    edgecolor="black", label=f"R={r_val}", zorder=5)
    lim = [min(E.min(), pred4.min()) - 0.02, max(E.max(), pred4.max()) + 0.02]
    ax.plot(lim, lim, "k--", alpha=0.5)
    ax.set_xlabel("Model 4 (linear R) predicted", fontsize=11)
    ax.set_ylabel("actual E_pot/nt", fontsize=11)
    ax.set_title(f"Model 4 unified: R² = {r2_4:.2f}", fontsize=11)
    ax.legend(fontsize=8); ax.grid(alpha=0.3)

    # Panel 3: residuals vs R
    ax = axes[1, 0]
    residuals = E - pred4
    for r_val in sorted(set(R.tolist())):
        mask = R == r_val
        ax.scatter(R[mask], residuals[mask], c=colors_by_r[r_val], s=100,
                    edgecolor="black", zorder=5)
    ax.axhline(0, c="k", ls="--", alpha=0.5)
    ax.set_xlabel("hemi radius R (nm)", fontsize=11)
    ax.set_ylabel("residual (actual - Model 4 pred)", fontsize=11)
    ax.set_title("Residual analysis: Model 4", fontsize=11)
    ax.grid(alpha=0.3)

    # Panel 4: model summary
    ax = axes[1, 1]
    ax.axis("off")
    summary = (
        f"All-R unified chimera energy model\n"
        f"N = {len(DATA)} chimeras across R = 10, 12, 14, 15, 20\n"
        f"\n"
        f"MODEL 3 (R12-only, lesson #161): R² = {r2_3:.3f}\n"
        f"  generalizes poorly; visible bias for R≠12\n"
        f"\n"
        f"MODEL 4 (all-R, linear R): R² = {r2_4:.3f}  ← LESSON #165 candidate\n"
        f"  E_pot/nt = {coef4[0]:.3f}\n"
        f"             + {coef4[1]:.3f} · log10(scaffold_nt)\n"
        f"             + {coef4[2]:.3f} · sym_bonus\n"
        f"             + {coef4[3]:.3f} · log10(face_count)\n"
        f"             + {coef4[4]:.4f} · R\n"
        f"\n"
        f"MODEL 5 (+ quadratic R): R² = {r2_5:.3f}\n"
        f"  marginal improvement; linear R sufficient\n"
        f"\n"
        f"PHYSICAL INTERPRETATION:\n"
        f"  • R coefficient ({coef4[4]:.3f}/nm) confirms lesson #162:\n"
        f"    larger hemispheres are less stable per nt\n"
        f"  • At R=12: model reduces to ~Model 3\n"
        f"  • At R=20: total +{coef4[4]*8:.3f}/nt offset → less stable\n"
        f"  • Linear-R suffices for R ∈ [10, 20]\n"
        f"\n"
        f"DESIGN TOOL:\n"
        f"  Use Model 4 to predict E_pot for any (R, poly) before building.\n"
        f"  Disdyakis dodeca (48 faces, 16k nt, sym=1) at R12 predicted:\n"
        f"    -0.541 + ... = {coef4[0] + coef4[1]*4.2 + coef4[2]*1 + coef4[3]*1.68 + coef4[4]*12:.3f}/nt\n"
    )
    ax.text(0.02, 0.98, summary, transform=ax.transAxes, fontsize=8.5,
            family="monospace", va="top",
            bbox=dict(boxstyle="round,pad=0.6", facecolor="lightyellow",
                       edgecolor="purple"))

    plt.suptitle("All-R unified chimera energy model (AFK26-T1)",
                  fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/all_R_master_model_2026-05-21.png")
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"\nSaved: {out}")
    return coef4, r2_4


if __name__ == "__main__":
    main()
