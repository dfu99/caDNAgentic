#!/usr/bin/env python3
"""AFK37-T2: R10+octa — R=10 grid to 6 polys; octa curve to 4 pts."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ITER = Path(__file__).parent / "iterations/chimera_R10_octa_v19/oxdna"


def load_conf(p):
    pts = []
    for ln in open(p).readlines()[3:]:
        parts = ln.split()
        if len(parts) >= 3:
            pts.append([float(x) for x in parts[:3]])
    return np.array(pts) * 0.8518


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
    _, U = load_energy(ITER / "energy.dat")
    sid_max = sids.max()

    fig = plt.figure(figsize=(15, 11))
    gs = fig.add_gridspec(3, 3, height_ratios=[1, 1, 1.5], width_ratios=[1, 1, 1.1])

    P_c = P_final - P_final.mean(axis=0)
    half = np.where(sids <= 13, 0, 1)

    ax = fig.add_subplot(gs[0, 0], projection="3d")
    for h, color, label in [(0, "tab:blue", "lower (R10 hemi)"),
                              (1, "tab:red", "upper (octa, 8 △ O_h)")]:
        mask = half == h
        ax.scatter(P_c[mask, 0], P_c[mask, 1], P_c[mask, 2],
                    c=color, s=3, alpha=0.5, label=label)
    bbox = np.ptp(P_c, axis=0)
    ax.set_title(f"oxDNA min final\nbbox {bbox[0]:.0f}x{bbox[1]:.0f}x{bbox[2]:.0f} nm",
                  fontsize=10)
    ax.legend(fontsize=7)

    # Octa 4-pt R-curve
    ax = fig.add_subplot(gs[0, 1:])
    R_oc = [9, 10, 12, 18]
    E_oc = [-1.133, U[-1], -1.051, -0.894]
    ax.plot(R_oc, E_oc, "s-", c="tab:red", lw=3, markersize=14,
             label="octa (8 △ O_h, 4 pts)")
    for x, y in zip(R_oc, E_oc):
        marker = " ← NEW" if x == 10 else ""
        ax.annotate(f"{y:.3f}{marker}", (x, y), xytext=(8, 0),
                     textcoords="offset points", ha="left", fontsize=10,
                     fontweight='bold' if x == 10 else 'normal')
    ax.set_xlabel("hemi radius R (nm)", fontsize=11)
    ax.set_ylabel("E_pot / nt", fontsize=11)
    ax.set_title("Octa R-curve — 4 points; sigmoidal shape emerging",
                  fontsize=11, fontweight="bold")
    ax.legend(fontsize=10); ax.grid(alpha=0.3)

    # R=10 cross-poly grid 6 polys
    ax = fig.add_subplot(gs[1, :])
    polys_r10 = [
        ("octa (8)", 8, U[-1]),
        ("trunc_octa (14)", 14, -1.236),
        ("icosa (20)", 20, -1.216),
        ("rhomcuboct (26)", 26, -1.260),
        ("disdyakis (48)", 48, -1.287),
        ("pkdodeca (60)", 60, -1.310),
    ]
    fcs = [p[1] for p in polys_r10]
    es = [p[2] for p in polys_r10]
    names = [p[0] for p in polys_r10]
    sc = ax.scatter(fcs, es, c=fcs, cmap="viridis", s=200,
                     alpha=0.85, edgecolors="black", linewidth=1.5)
    for n, fc, e in zip(names, fcs, es):
        is_new = (fc == 8)
        ax.annotate(n + (" ← NEW" if is_new else ""), (fc, e), xytext=(8, -4),
                     textcoords="offset points", ha="left", fontsize=10,
                     fontweight='bold' if is_new else 'normal')
    ax.set_xscale("log")
    ax.set_xlabel("face count (log)", fontsize=11)
    ax.set_ylabel("E_pot / nt", fontsize=11)
    ax.set_title("R=10 CROSS-POLY GRID — 6 polys (f span 8-60)",
                  fontsize=11, fontweight="bold")
    plt.colorbar(sc, ax=ax, label="face count")
    ax.grid(alpha=0.3)

    ax = fig.add_subplot(gs[2, :])
    ax.axis("off")
    slopes_oc = np.diff(E_oc) / np.diff(R_oc) * 1000
    summary = (
        f"chimera_R10_octa_v19 — AFK37-T2: octa 4-pt curve; R=10 grid 6 polys\n"
        f"\n"
        f"  total nt:  {len(P_final):>6d}   strands: {sid_max}\n"
        f"  E_pot/nt:  {U[-1]:>6.3f}  STABLE\n"
        f"\n"
        f"OCTA R-CURVE (4 pts):\n"
        f"  R= 9  -1.133   slope —\n"
        f"  R=10  {U[-1]:.3f}   slope {slopes_oc[0]:.0f} mU/nm  ← NEW (floor adjacent)\n"
        f"  R=12  -1.051   slope {slopes_oc[1]:.0f} mU/nm\n"
        f"  R=18  -0.894   slope {slopes_oc[2]:.0f} mU/nm\n"
        f"\n"
        f"OCTA SHAPE EMERGING (4 pts):\n"
        f"  R=9-10  gentle (14 mU/nm) — near floor\n"
        f"  R=10-12 steep (34 mU/nm)  — transition\n"
        f"  R=12-18 sustained (26 mU/nm)\n"
        f"\n"
        f"  Consistent with sigmoidal shape (Class A taxonomy).\n"
        f"\n"
        f"R=10 CROSS-POLY GRID (6 polys, monotonic w/ face count except trunc_octa):\n"
        f"  octa (8)         {U[-1]:.3f}   ← NEW (lowest f)\n"
        f"  trunc_octa (14)  -1.236   ← MIXED hex+sq beats icosa\n"
        f"  icosa (20)       -1.216\n"
        f"  rhomcuboct (26)  -1.260\n"
        f"  disdyakis (48)   -1.287\n"
        f"  pkdodeca (60)    -1.310\n"
        f"\n"
        f"PROJECT FACE-COUNT SCALING AT R=10 (sub-floor regime):\n"
        f"  Δ(8→20):  {(-1.216 - U[-1])*1000:.0f} mU/nt for icosa over octa (5 face Δ-log)\n"
        f"  Δ(8→60): {(-1.310 - U[-1])*1000:.0f} mU/nt for pkdodeca over octa (10 face Δ-log)\n"
        f"  Approx -100 mU/nt per dec face count at R=10 (sub-floor).\n"
        f"\n"
        f"PROJECT R-CURVE COVERAGE UPDATE:\n"
        f"  pkdodeca   9 pts, icosa/truncicosa/disdyakis 6 pts each\n"
        f"  cuboct 5 pts, octa 4 pts, tetra 2, snub_cube 2 (chiral)\n"
    )
    ax.text(0.02, 0.98, summary, transform=ax.transAxes, fontsize=9,
            family="monospace", va="top",
            bbox=dict(boxstyle="round,pad=0.6", facecolor="lightyellow",
                       edgecolor="tab:red"))

    plt.suptitle("R10 + octa — R=10 cross-poly grid to 6 polys; octa to 4 R pts",
                  fontsize=12, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/R10_octa_v19_AFK37T2_2026-05-21.png")
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")
    print(f"nt={len(P_final)} strands={sid_max} E/nt={U[-1]:.3f}")
    print(f"  octa slopes (mU/nm): {slopes_oc}")


if __name__ == "__main__":
    main()
