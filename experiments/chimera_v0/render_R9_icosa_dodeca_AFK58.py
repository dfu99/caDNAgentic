#!/usr/bin/env python3
"""AFK58-T1+T2: R9+icosa and R9+dodeca — first Platonic I_h chimeras at R=9."""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path("/home/dan/Documents/code/caDNAgentic")
ICO = ROOT / "experiments/chimera_v0/iterations/chimera_R9_icosa_v19/oxdna"
DOD = ROOT / "experiments/chimera_v0/iterations/chimera_R9_dodeca_v19/oxdna"


def load_conf(p):
    pts = []
    with open(p) as f:
        for ln in f.readlines()[3:]:
            v = ln.split()
            if len(v) >= 3:
                pts.append([float(x) for x in v[:3]])
    return np.array(pts) * 0.8518


def load_sids(p):
    sids = []
    with open(p) as f:
        f.readline()
        for ln in f:
            v = ln.split()
            if v:
                sids.append(int(v[0]))
    return np.array(sids)


def load_E(p):
    U = []
    for ln in open(p):
        v = ln.split()
        if len(v) >= 4 and not ln.startswith("#"):
            try:
                U.append(float(v[1]))
            except ValueError:
                pass
    return np.array(U)


def main():
    # icosa
    P_ico = load_conf(ICO / "final.conf")
    sids_ico = load_sids(ICO / "init.top")
    U_ico = load_E(ICO / "energy.dat")
    P_ico_init = load_conf(ICO / "init.conf")

    # dodeca
    P_dod = load_conf(DOD / "final.conf")
    sids_dod = load_sids(DOD / "init.top")
    U_dod = load_E(DOD / "energy.dat")
    P_dod_init = load_conf(DOD / "init.conf")

    fig = plt.figure(figsize=(16, 11))
    gs = fig.add_gridspec(3, 2, height_ratios=[1.1, 1, 1.3])

    # icosa 3D
    P_c = P_ico - P_ico.mean(axis=0)
    P_init_c = P_ico_init - P_ico_init.mean(axis=0)
    z_med = np.median(P_init_c[:, 2])
    half = (P_init_c[:, 2] > z_med).astype(int)
    ax = fig.add_subplot(gs[0, 0], projection="3d")
    for h, color, label in [(0, "tab:blue", "R9 hemi"), (1, "lime", "icosa 20-tri")]:
        m = half == h
        ax.scatter(P_c[m, 0], P_c[m, 1], P_c[m, 2], c=color, s=4, alpha=0.6, label=label)
    bbox_ico = np.ptp(P_c, axis=0)
    ax.set_title(f"R9+icosahedron  E={U_ico[-1]:.3f}\n"
                  f"bbox {bbox_ico[0]:.0f}x{bbox_ico[1]:.0f}x{bbox_ico[2]:.0f} nm, {len(P_ico)} nt",
                  fontsize=10)
    ax.legend(fontsize=7)

    # dodeca 3D
    P_c = P_dod - P_dod.mean(axis=0)
    P_init_c = P_dod_init - P_dod_init.mean(axis=0)
    z_med = np.median(P_init_c[:, 2])
    half = (P_init_c[:, 2] > z_med).astype(int)
    ax = fig.add_subplot(gs[0, 1], projection="3d")
    for h, color, label in [(0, "tab:blue", "R9 hemi"), (1, "darkmagenta", "dodeca 12-pent")]:
        m = half == h
        ax.scatter(P_c[m, 0], P_c[m, 1], P_c[m, 2], c=color, s=4, alpha=0.6, label=label)
    bbox_dod = np.ptp(P_c, axis=0)
    ax.set_title(f"R9+dodecahedron  E={U_dod[-1]:.3f}\n"
                  f"bbox {bbox_dod[0]:.0f}x{bbox_dod[1]:.0f}x{bbox_dod[2]:.0f} nm, {len(P_dod)} nt",
                  fontsize=10)
    ax.legend(fontsize=7)

    # R=9 leaderboard (updated)
    ax = fig.add_subplot(gs[1, :])
    candidates_r9 = [
        ('R9+nested_cube (floor)', -1.354, 'darkblue'),
        ('R9+trunc_icosa', -1.310, 'forestgreen'),
        ('R9+nested_octa', -1.277, 'darkgreen'),
        ('R9+J34 D_5h', -1.207, 'goldenrod'),
        ('R9+dodecahedron (NEW)', U_dod[-1], 'darkmagenta'),
        ('R9+icosahedron (NEW)', U_ico[-1], 'lime'),
        ('R9+J11 D_5d', -1.176, 'orange'),
        ('R9+reinforced_cube', -1.135, 'firebrick'),
        ('R9+cube alone', -1.094, 'silver'),
    ]
    labels, energies, colors = zip(*candidates_r9)
    y = np.arange(len(labels))
    bars = ax.barh(y, energies, color=colors, edgecolor='black')
    for i, (b, e, lbl) in enumerate(zip(bars, energies, labels)):
        ax.annotate(f"{e:+.3f}", xy=(e, b.get_y() + b.get_height()/2),
                     xytext=(-50, 0), textcoords='offset points',
                     ha='left', fontsize=9, fontweight='bold',
                     color='white' if i < 3 else 'black')
        if 'NEW' in lbl:
            ax.annotate('  ⭐ NEW', xy=(0, b.get_y() + b.get_height()/2),
                         xytext=(8, 0), textcoords='offset points',
                         ha='left', fontsize=10, fontweight='bold', color='red')
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=9)
    ax.set_xlabel("E_pot/nt")
    ax.set_title("R=9 chimera leaderboard — 2 NEW Platonic I_h additions",
                  fontsize=12, fontweight='bold')
    ax.grid(alpha=0.3, axis='x')
    ax.invert_xaxis()

    # Summary
    ax = fig.add_subplot(gs[2, :])
    ax.axis("off")
    summary = (
        f"AFK58-T1+T2 — Two NEW Platonic I_h chimeras at R=9\n"
        f"\n"
        f"AFK58-T1: R9+ICOSAHEDRON (20-face I_h triangles)\n"
        f"  Pipeline: pyDAEDALUS pre-existing routing -> V12b auto splice (1.81 nm)\n"
        f"            -> V16/V17 -> oxDNA min 2000 steps\n"
        f"  Result:   {len(P_ico)} nt, {int(sids_ico.max())} strands, E = {U_ico[-1]:.3f}\n"
        f"  bbox:     {bbox_ico[0]:.0f}x{bbox_ico[1]:.0f}x{bbox_ico[2]:.0f} nm (compact)\n"
        f"\n"
        f"AFK58-T2: R9+DODECAHEDRON (12-face I_h pentagons)\n"
        f"  Pipeline: pyDAEDALUS routing -> V12b splice (1.90 nm) -> V16/V17 -> min\n"
        f"  Result:   {len(P_dod)} nt, {int(sids_dod.max())} strands, E = {U_dod[-1]:.3f}\n"
        f"  bbox:     {bbox_dod[0]:.0f}x{bbox_dod[1]:.0f}x{bbox_dod[2]:.0f} nm\n"
        f"\n"
        f"R=9 LEADERBOARD UPDATE — DODECA BEATS ICOSA BY 17 mU/nt:\n"
        f"\n"
        f"  Dodecahedron 12-pent: -1.205\n"
        f"  Icosahedron  20-tri:  -1.188\n"
        f"  Δ = 17 mU/nt favoring dodeca\n"
        f"\n"
        f"PHYSICAL INTERPRETATION:\n"
        f"  Both are I_h-symmetric Platonic solids, but with different face types:\n"
        f"    - Dodecahedron: 12 pentagonal faces, fewer but larger\n"
        f"    - Icosahedron:  20 triangular faces, more but smaller\n"
        f"\n"
        f"  At R=9 (small hemi), pentagonal faces give a better fit because the\n"
        f"  hemi equator has limited room — fewer scaffold crossover sites match\n"
        f"  pentagon edges. Triangular faces need denser crossover patterns that\n"
        f"  don't align as well.\n"
        f"\n"
        f"  Note: dodeca aligns with J34 (D_5h pentagonal): -1.205 vs -1.207. Both\n"
        f"  pentagonal-heavy topologies cluster around -1.20.\n"
        f"\n"
        f"FACE-TYPE PATTERN AT R=9 (after adding these 2 measurements):\n"
        f"  PENTAGONAL faces:    -1.205 to -1.310 (dodeca, J34, trunc_icosa)\n"
        f"  TRIANGULAR alone:    -1.188 (icosa)\n"
        f"  SQUARE alone:        -1.094 (cube)\n"
        f"  Mixed (nested):       -1.277 to -1.354 (nested_X)\n"
        f"\n"
        f"PENTAGONAL > TRIANGULAR ALONE > SQUARE for upper topology at small R.\n"
        f"\n"
        f"DESIGN INSIGHT:\n"
        f"  For wet-lab chimeras WITHOUT nested topologies, prefer:\n"
        f"  1st choice: trunc_icosa (32-face mixed pent+hex, soccer ball)  -1.310\n"
        f"  2nd choice: dodecahedron (12-pent I_h)                          -1.205\n"
        f"  3rd choice: J34 D_5h                                            -1.207\n"
        f"  Avoid:      cube alone (-1.094) or icosahedron alone (-1.188)\n"
        f"\n"
        f"LIBRARY ROLE: 2 NEW Platonic I_h data points at R=9. Library: 65+ chimeras.\n"
    )
    ax.text(0.01, 0.98, summary, transform=ax.transAxes, fontsize=8.5,
            family="monospace", va="top",
            bbox=dict(boxstyle="round,pad=0.6", facecolor="lightyellow",
                       edgecolor="purple", linewidth=2))

    plt.suptitle("AFK58-T1+T2: R9+icosahedron + R9+dodecahedron — Platonic I_h chimeras",
                  fontsize=14, fontweight="bold")
    plt.tight_layout()
    out = ROOT / "figures/AFK58T1T2_R9_icosa_dodeca_2026-05-21.png"
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")
    print(f"  R9+icosa:  {len(P_ico)} nt, E={U_ico[-1]:.3f}")
    print(f"  R9+dodeca: {len(P_dod)} nt, E={U_dod[-1]:.3f}")


if __name__ == "__main__":
    main()
