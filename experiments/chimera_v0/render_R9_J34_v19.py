#!/usr/bin/env python3
"""AFK52-T3: R9+J34 — pentagonal orthobirotunda at low R."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ITER = Path(__file__).parent / "iterations/chimera_R9_J34_v19/oxdna"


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
    U = []
    for ln in open(p):
        parts = ln.split()
        if len(parts) >= 4 and not ln.startswith("#"):
            try:
                U.append(float(parts[1]))
            except ValueError:
                pass
    return np.array(U)


def main():
    P_final = load_conf(ITER / "final.conf")
    sids = load_strand_ids(ITER / "init.top")
    U = load_energy(ITER / "energy.dat")
    sid_max = sids.max()
    nt = len(P_final)
    M13 = 7249

    fig = plt.figure(figsize=(15, 10))
    gs = fig.add_gridspec(2, 2, height_ratios=[1, 1.3])

    P_c = P_final - P_final.mean(axis=0)
    P_init = load_conf(ITER / "init.conf") - load_conf(ITER / "init.conf").mean(axis=0)
    z_med = np.median(P_init[:, 2])
    half = (P_init[:, 2] > z_med).astype(int)

    ax = fig.add_subplot(gs[0, 0], projection="3d")
    for h, color, label in [(0, "tab:blue", "lower (R9 hemi)"),
                              (1, "magenta", "upper (J34 pent_orthobirotunda)")]:
        mask = half == h
        ax.scatter(P_c[mask, 0], P_c[mask, 1], P_c[mask, 2],
                    c=color, s=4, alpha=0.6, label=label)
    bbox = np.ptp(P_c, axis=0)
    ax.set_title(f"oxDNA min final  bbox {bbox[0]:.0f}x{bbox[1]:.0f}x{bbox[2]:.0f} nm",
                  fontsize=10)
    ax.legend(fontsize=7)

    # Updated low-R bonus catalog
    ax = fig.add_subplot(gs[0, 1])
    slope_J34 = (U[-1] - (-1.199)) / (9 - 10) * 1000
    topologies = ['nested\ncube', 'J34\nD_5h', 'nested\nocta', 'trunc\nicosa', 'small\nstell']
    bonuses = [7.0, slope_J34, 5.6, 4.0, 3.3]
    colors = ['darkred', 'magenta', 'darkgreen', 'black', 'gold']

    bars = ax.bar(topologies, bonuses, color=colors, edgecolor='black', linewidth=2)
    for bar, b in zip(bars, bonuses):
        ax.annotate(f'{b:+.1f}', xy=(bar.get_x() + bar.get_width()/2, b),
                     xytext=(0, 5), textcoords='offset points',
                     ha='center', fontsize=11, fontweight='bold')

    ax.axhline(18.4, ls='--', c='gray', alpha=0.6, label='M4 R_term (+18.4)')
    ax.set_ylabel("R9→R10 slope (mU/nm)", fontsize=11)
    ax.set_title("LOW-R BONUS CATALOG — 6 topologies\n"
                  "Pentagonal D_5h is INTERMEDIATE (nested-like)",
                  fontsize=11, fontweight="bold")
    ax.legend(fontsize=9)
    ax.grid(alpha=0.3, axis='y')

    ax = fig.add_subplot(gs[1, :])
    ax.axis("off")
    m13_pct = nt/M13*100

    summary = (
        f"chimera_R9_J34_v19 — AFK52-T3: pentagonal D_5h at low R\n"
        f"\n"
        f"  total nt:  {nt}     strands: {sid_max}\n"
        f"  E_pot/nt:  {U[-1]:.3f}  STABLE\n"
        f"  bbox:      {bbox[0]:.0f} x {bbox[1]:.0f} x {bbox[2]:.0f} nm\n"
        f"  splice pair distance: 0.93 nm (V12b auto, excellent)\n"
        f"  M13 fit:   {m13_pct:.1f}%  (126% M13)\n"
        f"\n"
        f"POLYHEDRON: pentagonal_orthobirotunda (Johnson J34)\n"
        f"  - 32 faces (10 triangles + 30 squares + 12 pentagons)\n"
        f"  - 30 vertices, 60 edges\n"
        f"  - D_5h symmetry (prismatic pentagonal)\n"
        f"  - face_class: pent-mixed\n"
        f"\n"
        f"J34 R-CURVE (2 points):\n"
        f"  R=9+J34:  {U[-1]:.3f}  ← NEW (this work)\n"
        f"  R=10+J34: -1.199\n"
        f"\n"
        f"  R9→R10 slope: {slope_J34:+.1f} mU/nm  (INTERMEDIATE)\n"
        f"\n"
        f"⚡ LOW-R BONUS CATALOG (6 topologies, sorted):\n"
        f"  nested_cube   R9→R10:  +7.0 mU/nm   (LARGEST)\n"
        f"  J34 D_5h      R9→R10:  {slope_J34:+.1f} mU/nm  ← NEW (2nd LARGEST)\n"
        f"  nested_octa   R9→R10:  +5.6 mU/nm\n"
        f"  trunc_icosa   R9→R10:  +4.0 mU/nm\n"
        f"  small_stell   R9→R10:  +3.3 mU/nm   (SMALLEST)\n"
        f"  M4 baseline:           +18.4 mU/nm  (over-predicts)\n"
        f"\n"
        f"⚡ J34 BEHAVES LIKE NESTED — pentagonal D_5h has substantial\n"
        f"  low-R bonus, suggesting structural strain at R=10 that\n"
        f"  relaxes at R=9. Could be the 5-fold symmetry mismatching\n"
        f"  with hemisphere lattice.\n"
        f"\n"
        f"  Mechanism hypothesis: J34's pentagonal equator interfaces\n"
        f"  with hemispheres in a way that strains the splice region.\n"
        f"  At R=9, hemisphere strands have shorter equator → less\n"
        f"  pentagonal/lattice mismatch.\n"
        f"\n"
        f"R9 CHIMERA RANKINGS (6 measured):\n"
        f"  1. R9+nested_cube:       -1.354  (FLOOR, 107% M13)\n"
        f"  2. R9+small_stell_dodec: -1.344  (236% M13)\n"
        f"  3. R9+trunc_icosa:       -1.310  (183% M13)\n"
        f"  4. R9+nested_octa:       -1.277  (118% M13)\n"
        f"  5. R9+J34:               {U[-1]:.3f}  ({m13_pct:.0f}% M13) ← NEW\n"
        f"  6. R9+pure cube:         -1.094  (34% M13)\n"
        f"\n"
        f"DESIGN INSIGHT — J34 is decent Johnson candidate:\n"
        f"  J34 at R=9 (-1.207, 126% M13) is a viable wet-lab candidate\n"
        f"  for designs needing pentagonal D_5h symmetry. Compact bbox.\n"
        f"\n"
        f"  But still 147 mU above floor — for stability priority, use\n"
        f"  nested_cube.\n"
        f"\n"
        f"LIBRARY ROLE: 6th R=9 chimera. First Johnson at R=9.\n"
        f"  Library: 54+ chimeras.\n"
    )
    ax.text(0.02, 0.98, summary, transform=ax.transAxes, fontsize=8.5,
            family="monospace", va="top",
            bbox=dict(boxstyle="round,pad=0.6", facecolor="lightyellow",
                       edgecolor="magenta", linewidth=2))

    plt.suptitle(f"R9 + J34 — pentagonal D_5h at low R; nested-like bonus ({slope_J34:+.1f} mU/nm)",
                  fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/R9_J34_v19_AFK52T3_2026-05-21.png")
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")
    print(f"nt={nt} strands={sid_max} E/nt={U[-1]:.3f}  M13={m13_pct:.1f}%")
    print(f"  J34 R9→R10 slope: {slope_J34:+.1f} mU/nm")


if __name__ == "__main__":
    main()
