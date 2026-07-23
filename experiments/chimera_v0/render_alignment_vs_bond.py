#!/usr/bin/env python3
"""Scatter plot: max scaffold bond vs |ΔR| (hemi radius - poly base radius).

Tests the alignment hypothesis: chimeras where hemi equator matches the
upper-cap base radius produce cleaner splices.

NEW data point: chimera_R10_tetra (|ΔR|=1.31, max_bond=2.00 nm) is the
library-cleanest variant.
"""

from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from collections import Counter

OXDNA_NM = 0.8518
HERE = Path(__file__).resolve().parent
ITER = HERE / "iterations"

# Hemi equator radii and poly base radii from analyze_tetra_hemi_alignment.py
HEMI_R = {"R10": 9.02, "R15": 12.80, "R18": 15.63, "R20": 17.52, "R22": 18.47, "R25": 21.31}
POLY_R = {"tetra": 7.71, "octa": 13.56, "cube": 11.21, "icosa": 16.21, "dodeca": 19.64, "J34": None}

# Map directory names to (hemi_key, poly_key)
VARIANTS = [
    # New & best
    ("chimera_R10_tetra",       "R10", "tetra"),
    ("chimera_R18_icosa_v1",    "R18", "icosa"),
    ("chimera_R22_dodeca_v1",   "R22", "dodeca"),
    # Existing hemi+poly variants
    ("chimera_R15_tetra",       "R15", "tetra"),
    ("chimera_R15_tetra_v4",    "R15", "tetra"),
    ("chimera_R15_octa_v4",     "R15", "octa"),
    ("chimera_R15_octa_v1",     "R15", "octa"),
    ("chimera_R15_cube_v4",     "R15", "cube"),
    ("chimera_R15_dodeca_v4",   "R15", "dodeca"),
    ("chimera_R18_octa_v4",     "R18", "octa"),
    ("chimera_R18_dodeca_v4",   "R18", "dodeca"),
    ("chimera_R20_dodeca_v4",   "R20", "dodeca"),
    ("chimera_R20_icosa_v4",    "R20", "icosa"),
    ("chimera_octa_dome",       "R20", "octa"),
    ("chimera_dodeca_dome",     "R20", "dodeca"),
    ("chimera_cube_dome",       "R20", "cube"),
    ("chimera_R22_octa_v4",     "R22", "octa"),
    ("chimera_R22_cube_v4",     "R22", "cube"),
    ("chimera_R25_octa_v4",     "R25", "octa"),
]


def max_bond(dirname):
    p_top = ITER / dirname / "chimera.top"
    p_conf = ITER / dirname / "chimera.conf"
    if not p_top.exists() or not p_conf.exists():
        return None
    rows = []
    with open(p_top) as f:
        f.readline()
        for line in f:
            v = line.strip().split()
            if len(v) >= 4:
                rows.append([int(v[0]), v[1], int(v[2]), int(v[3])])
    pos = []
    with open(p_conf) as f:
        for i, line in enumerate(f):
            if i < 3:
                continue
            v = line.strip().split()
            if len(v) >= 3:
                pos.append([float(v[0]), float(v[1]), float(v[2])])
    pos = np.array(pos) * OXDNA_NM
    sl = Counter(r[0] for r in rows)
    if not sl:
        return None
    scaf_sid = max(sl.items(), key=lambda x: x[1])[0]
    scaf_idx = [i for i, r in enumerate(rows) if r[0] == scaf_sid]
    bonds = []
    for i in scaf_idx:
        n = rows[i][3]
        if n != -1 and n < len(pos):
            bonds.append(float(np.linalg.norm(pos[i] - pos[n])))
    return max(bonds) if bonds else None


def main():
    data = []
    for name, h, p in VARIANTS:
        mb = max_bond(name)
        if mb is None or POLY_R[p] is None:
            continue
        delta_r = HEMI_R[h] - POLY_R[p]
        data.append({"name": name, "hemi": h, "poly": p,
                     "delta_r": delta_r, "abs_dr": abs(delta_r),
                     "max_bond": mb})

    _, axes = plt.subplots(1, 2, figsize=(13, 5.5))

    ax = axes[0]
    # Color by polyhedron
    poly_color = {"tetra": "red", "octa": "tab:blue", "cube": "purple",
                  "icosa": "green", "dodeca": "orange"}
    for d in data:
        ax.scatter(d["abs_dr"], d["max_bond"],
                   s=120 if "R10" in d["name"] else 80,
                   c=poly_color[d["poly"]],
                   edgecolor="black", linewidth=1.5 if "R10" in d["name"] else 0.5,
                   zorder=5)
        offset = (0.3, 0.1)
        if "R10" in d["name"]:
            offset = (-0.5, 1.0)
        ax.annotate(d["name"].replace("chimera_", ""),
                    (d["abs_dr"], d["max_bond"]),
                    xytext=(d["abs_dr"]+offset[0], d["max_bond"]+offset[1]),
                    fontsize=7.5, alpha=0.85)
    # Annotate R10+tetra specially
    for d in data:
        if "R10" in d["name"]:
            ax.annotate("★ NEW LEADER\n2.00 nm max bond",
                        (d["abs_dr"], d["max_bond"]),
                        xytext=(2.5, 4.5),
                        fontsize=10, color="red", fontweight="bold",
                        arrowprops=dict(arrowstyle="->", color="red", lw=1.5))
    # Reference lines
    ax.axhline(5.0, ls="--", c="gray", alpha=0.6, label="5 nm splice quality threshold")
    ax.axhline(2.0, ls=":", c="red", alpha=0.6, label="R10+tetra")
    ax.set_xlabel("|ΔR|  =  |R_hemi - R_polybase|  (nm)", fontsize=12)
    ax.set_ylabel("max scaffold bond length (nm)", fontsize=12)
    ax.set_title("Splice quality vs hemi/poly alignment\n(lower = better)", fontsize=12)
    ax.legend(fontsize=8, loc="upper left")
    ax.grid(alpha=0.3)
    # Legend for polyhedron colors
    from matplotlib.patches import Patch
    leg2 = [Patch(facecolor=v, label=k) for k, v in poly_color.items()]
    ax.add_artist(ax.legend(handles=leg2, fontsize=9, loc="lower right", title="upper cap"))

    # right panel: bar by variant
    ax = axes[1]
    data_sorted = sorted(data, key=lambda d: d["max_bond"])
    names = [d["name"].replace("chimera_", "") for d in data_sorted]
    bonds = [d["max_bond"] for d in data_sorted]
    drs = [d["abs_dr"] for d in data_sorted]
    colors = ["red" if "R10" in n else "tab:blue" for n in names]
    y = np.arange(len(names))
    ax.barh(y, bonds, color=colors, edgecolor="black", linewidth=0.5)
    for i, (b, dr) in enumerate(zip(bonds, drs)):
        ax.text(b + 0.2, i, f"{b:.2f} nm  (|ΔR|={dr:.1f})", va="center", fontsize=8)
    ax.set_yticks(y)
    ax.set_yticklabels(names, fontsize=8)
    ax.set_xlabel("max bond (nm)", fontsize=11)
    ax.set_title("All hemi+poly variants ranked by max bond", fontsize=12)
    ax.invert_yaxis()
    ax.set_xlim(0, max(bonds) * 1.3)
    ax.grid(alpha=0.2, axis="x")

    plt.suptitle("Hemi+Dome alignment vs splice quality — 2026-05-13\nNEW chimera_R10_tetra is LIBRARY-CLEANEST",
                 fontsize=12, fontweight="bold")
    plt.tight_layout()
    out = HERE.parent.parent / "figures" / "alignment_vs_bond_2026-05-13.png"
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")

    # CSV
    csv_out = HERE.parent.parent / "figures" / "alignment_vs_bond_2026-05-13.csv"
    with open(csv_out, "w") as f:
        f.write("variant,hemi,poly,delta_r_nm,abs_dr_nm,max_bond_nm\n")
        for d in data_sorted:
            f.write(f"{d['name']},{d['hemi']},{d['poly']},{d['delta_r']:.2f},{d['abs_dr']:.2f},{d['max_bond']:.3f}\n")
    print(f"CSV:   {csv_out}")

    # Correlation
    drs_arr = np.array([d["abs_dr"] for d in data])
    bonds_arr = np.array([d["max_bond"] for d in data])
    if len(drs_arr) > 2:
        corr = np.corrcoef(drs_arr, bonds_arr)[0, 1]
        print(f"\nPearson correlation |ΔR| vs max_bond: r = {corr:.3f}  (n={len(drs_arr)})")


if __name__ == "__main__":
    main()
