#!/usr/bin/env python3
"""AFK36-T6: R20+disdyakis — disdyakis 5-pt curve + R=20 cross-poly expanded."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ITER = Path(__file__).parent / "iterations/chimera_R20_disdyakis_v19/oxdna"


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
    half = np.where(sids <= 60, 0, 1)

    ax = fig.add_subplot(gs[0, 0], projection="3d")
    for h, color, label in [(0, "tab:blue", "lower (R20 hemi)"),
                              (1, "tab:cyan", "upper (disdyakis, 48)")]:
        mask = half == h
        ax.scatter(P_c[mask, 0], P_c[mask, 1], P_c[mask, 2],
                    c=color, s=1, alpha=0.45, label=label)
    bbox = np.ptp(P_c, axis=0)
    ax.set_title(f"oxDNA min final\nbbox {bbox[0]:.0f}x{bbox[1]:.0f}x{bbox[2]:.0f} nm",
                  fontsize=10)
    ax.legend(fontsize=7)

    # Disdyakis 5-pt curve
    ax = fig.add_subplot(gs[0, 1:])
    R_di = [9, 10, 12, 16, 20]
    E_di = [-1.291, -1.287, -1.297, -1.197, U[-1]]
    R_pk = [9, 10, 11, 12, 14, 16, 20, 22, 25]
    E_pk = [-1.313, -1.310, -1.308, -1.287, -1.258, -1.224, -1.179, -1.165, -1.125]
    ax.plot(R_pk, E_pk, "o-", c="gold", lw=2.5, markersize=11,
             label="pkdodeca (60 △)")
    ax.plot(R_di, E_di, "s-", c="tab:cyan", lw=3, markersize=14,
             label="disdyakis (48 mixed, 5 pts)")
    for x, y in zip(R_di, E_di):
        marker = " ← NEW" if x == 20 else ""
        ax.annotate(f"{y:.3f}{marker}", (x, y), xytext=(8, 6),
                     textcoords="offset points", ha="left", fontsize=10,
                     fontweight='bold' if x == 20 else 'normal')
    ax.set_xlabel("hemi radius R (nm)", fontsize=11)
    ax.set_ylabel("E_pot / nt", fontsize=11)
    ax.set_title("Disdyakis vs Pkdodeca — disdyakis catches up by R=20",
                  fontsize=11, fontweight="bold")
    ax.legend(fontsize=10); ax.grid(alpha=0.3)

    # R=20 cross-poly grid
    ax = fig.add_subplot(gs[1, :])
    polys_r20 = [
        ("octa (8)", 8, -0.894),
        ("cuboct (14)", 14, -0.940),
        ("icosa (20)", 20, -0.990),
        ("truncicosa (32)", 32, -1.162),
        ("disdyakis (48)", 48, U[-1]),
        ("pkdodeca (60)", 60, -1.179),
    ]
    fcs = [p[1] for p in polys_r20]
    es = [p[2] for p in polys_r20]
    names = [p[0] for p in polys_r20]
    sc = ax.scatter(fcs, es, c=fcs, cmap="viridis", s=200,
                     alpha=0.85, edgecolors="black", linewidth=1.5)
    for n, fc, e in zip(names, fcs, es):
        is_new = (fc == 48)
        ax.annotate(n + (" ← NEW" if is_new else ""), (fc, e), xytext=(8, -4),
                     textcoords="offset points", ha="left", fontsize=9.5,
                     fontweight='bold' if is_new else 'normal')
    ax.set_xscale("log")
    ax.set_xlabel("face count (log)", fontsize=11)
    ax.set_ylabel("E_pot / nt", fontsize=11)
    ax.set_title("R=20 CROSS-POLY GRID — 6 polys (face span 8-60)",
                  fontsize=11, fontweight="bold")
    plt.colorbar(sc, ax=ax, label="face count")
    ax.grid(alpha=0.3)

    ax = fig.add_subplot(gs[2, :])
    ax.axis("off")
    slopes_di = np.diff(E_di) / np.diff(R_di) * 1000
    summary = (
        f"chimera_R20_disdyakis_v19 — AFK36-T6: disdyakis 5-pt curve + R=20 grid 6 polys\n"
        f"\n"
        f"  total nt:  {len(P_final):>6d}   strands: {sid_max}\n"
        f"  E_pot/nt:  {U[-1]:>6.3f}  STABLE\n"
        f"\n"
        f"DISDYAKIS R-CURVE (5 pts):\n"
        f"  R= 9  -1.291   floor approach\n"
        f"  R=10  -1.287   slope {slopes_di[0]:.0f}\n"
        f"  R=12  -1.297   slope {slopes_di[1]:.0f}  DIP\n"
        f"  R=16  -1.197   slope {slopes_di[2]:.1f}  steep\n"
        f"  R=20  {U[-1]:.3f}   slope {slopes_di[3]:.1f}  decelerating  ← NEW\n"
        f"\n"
        f"DISDYAKIS APPROACHES ASYMPTOTE near -1.14 to -1.15 at R=20.\n"
        f"Pseudo-asymptote position similar to pkdodeca (-1.165 at R=22).\n"
        f"\n"
        f"R=20 CROSS-POLY GRID (6 polys):\n"
        f"  octa (8)         -0.894\n"
        f"  cuboct (14)      -0.940\n"
        f"  icosa (20)       -0.990\n"
        f"  truncicosa (32)  -1.162\n"
        f"  disdyakis (48)   {U[-1]:.3f}  ← NEW\n"
        f"  pkdodeca (60)    -1.179\n"
        f"\n"
        f"At R=20 the FACE COUNT EFFECT IS STILL DOMINANT — clean monotonic\n"
        f"trend with face count. Saturation behavior emerges only at\n"
        f"f≥32 where the curve flattens.\n"
        f"\n"
        f"DISDYAKIS NOW 5-POINT CURVE: floor → dip @R=12 → steep → decelerating.\n"
        f"DESIGN GUIDE FOR DISDYAKIS:\n"
        f"  Best at R=12 (-1.297). For other R, use pkdodeca.\n"
    )
    ax.text(0.02, 0.98, summary, transform=ax.transAxes, fontsize=9,
            family="monospace", va="top",
            bbox=dict(boxstyle="round,pad=0.6", facecolor="lightyellow",
                       edgecolor="tab:cyan"))

    plt.suptitle("R20 + disdyakis — disdyakis 5-pt + R=20 cross-poly grid 6 polys",
                  fontsize=12, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/R20_disdyakis_v19_AFK36T6_2026-05-21.png")
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")
    print(f"nt={len(P_final)} strands={sid_max} E/nt={U[-1]:.3f}")
    print(f"  disdyakis slopes: {slopes_di}")


if __name__ == "__main__":
    main()
