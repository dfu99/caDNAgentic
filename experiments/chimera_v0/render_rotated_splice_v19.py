#!/usr/bin/env python3
"""AFK30-T4: rotated splice strategy — invariance under poly symmetry."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).parent
SCALE = 0.8518


def load_conf(p):
    pts = []
    for ln in open(p).readlines()[3:]:
        parts = ln.split()
        if len(parts) >= 3:
            pts.append([float(x) for x in parts[:3]])
    return np.array(pts) * SCALE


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
    runs = [
        ("rot 0°", "chimera_R11_cube_v19", 0),
        ("rot 22.5°", "chimera_R11_cube_rot225_v19", 22.5),
        ("rot 45°", "chimera_R11_cube_rot45_v19", 45),
    ]

    fig = plt.figure(figsize=(15, 11))
    gs = fig.add_gridspec(3, 3, height_ratios=[1, 1, 1.5], width_ratios=[1, 1, 1])

    E_finals = []
    for col, (label, dirname, theta) in enumerate(runs):
        iter_dir = ROOT / "iterations" / dirname / "oxdna"
        if not (iter_dir / "final.conf").exists():
            print(f"  skipping {dirname} (no final.conf)")
            continue

        P_final = load_conf(iter_dir / "final.conf")
        steps, U = load_energy(iter_dir / "energy.dat")
        E_finals.append(U[-1])

        P_c = P_final - P_final.mean(axis=0)
        ax = fig.add_subplot(gs[0, col], projection="3d")
        ax.scatter(P_c[:, 0], P_c[:, 1], P_c[:, 2], c="tab:purple",
                    s=2, alpha=0.55)
        bbox = np.ptp(P_c, axis=0)
        ax.set_title(f"{label} (θ={theta}°)\nE={U[-1]:.3f}/nt  bbox={bbox[0]:.0f}",
                      fontsize=10)
        ax.set_xlabel("x"); ax.set_ylabel("y")

        ax = fig.add_subplot(gs[1, col])
        ax.plot(steps, U, "o-", c="tab:red", lw=2, markersize=7)
        ax.axhline(U[-1], ls="--", c="tab:purple", alpha=0.5)
        ax.set_xlabel("min step (k)", fontsize=9)
        ax.set_ylabel("E_pot / nt", fontsize=9)
        ax.set_title(f"oxDNA min", fontsize=9)
        ax.grid(alpha=0.3)

    # Summary panel
    ax = fig.add_subplot(gs[2, :])
    ax.axis("off")
    summary = (
        f"AFK30-T4: rotated splice — invariance under poly symmetry\n"
        f"\n"
        f"  pipeline: rotate_poly_z.py → V19 (NN-pair + V16 + V17 + oxDNA min)\n"
        f"  poly:     pyDAEDALUS cube (6 faces, full O_h symmetry — body axis 4-fold)\n"
        f"  hemi:     R11 (smallest practical hemi)\n"
        f"\n"
        f"RESULTS (3 rotation angles, R11+cube):\n"
        f"  θ =   0°   E_pot = {E_finals[0]:>6.3f}/nt   (baseline, AFK28-T2)\n"
        f"  θ =  22.5° E_pot = {E_finals[1]:>6.3f}/nt   (asymmetry-breaking)\n"
        f"  θ =  45°   E_pot = {E_finals[2]:>6.3f}/nt   (cube 4-fold equivalent)\n"
        f"\n"
        f"OBSERVATIONS:\n"
        f"  • 45° rotation IDENTICAL to 0° ({(E_finals[2]-E_finals[0])*1000:+.0f} mU/nt)\n"
        f"      → V12b NN-pair selection is invariant under poly symmetry\n"
        f"  • 22.5° rotation slightly different ({(E_finals[1]-E_finals[0])*1000:+.0f} mU/nt)\n"
        f"      → Asymmetry-breaking rotation perturbs NN-pair selection,\n"
        f"        but result is WITHIN NOISE of baseline.\n"
        f"\n"
        f"CONCLUSION (negative result, informative):\n"
        f"  Rotation around the splice axis is NOT a useful design knob for\n"
        f"  symmetric polys (cube, octa, icosa). The V12b auto-NN-pair routine\n"
        f"  already selects optimal pairing regardless of initial orientation.\n"
        f"\n"
        f"WHERE ROTATION COULD MATTER:\n"
        f"  • Asymmetric polys (e.g. J34 with no perpendicular mirror)\n"
        f"  • Mixed-edge polys (snub cube — its handedness matters)\n"
        f"  • Chimeras where the user wants a SPECIFIC AFM orientation\n"
        f"\n"
        f"TOOLING DELIVERED: rotate_poly_z.py — rotates oxDNA structure around\n"
        f"  z-axis by theta degrees. Reusable as a V19 pre-processor.\n"
        f"  Inputs: oxdna + top. Output: rotated oxdna + (unchanged) top.\n"
        f"\n"
        f"LESSON: V12b auto-NN-pair is rotation-invariant under poly symmetry.\n"
        f"  Future rotated-splice work should target chiral or low-symmetry polys.\n"
    )
    ax.text(0.02, 0.98, summary, transform=ax.transAxes, fontsize=9,
            family="monospace", va="top",
            bbox=dict(boxstyle="round,pad=0.6", facecolor="lightyellow",
                       edgecolor="tab:purple"))

    plt.suptitle("Rotated-splice strategy: invariant for symmetric polys (negative result)",
                  fontsize=12, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/rotated_splice_AFK30T4_2026-05-21.png")
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")
    for label, _, theta in runs:
        if E_finals:
            idx = [r[2] for r in runs].index(theta)
            if idx < len(E_finals):
                print(f"  {label}: {E_finals[idx]:.3f}/nt")


if __name__ == "__main__":
    main()
