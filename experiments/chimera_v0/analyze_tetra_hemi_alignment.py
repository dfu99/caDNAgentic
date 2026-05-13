#!/usr/bin/env python3
"""Analyze hemi vs polyhedron-base footprint alignment at the equator.

Q (PI): "The tetrahedron base is not aligned with the hemisphere radius."

For each hemi-R (R15, R18, R20, R22, R25) and each polyhedron upper cap
(tetra, octa, cube, dodeca, icosa, J34) measure:
  - hemi equator radius (max in-plane radius at z = z_equator)
  - polyhedron base footprint (max in-plane radius at z_min after pair-aware
    z-slice per v4 splicer)
  - radius mismatch in nm
  - splice bridge length implied by mismatch

Produces a heatmap figure: hemi_R × polyhedron → radius_mismatch.

Conclusion: the "tetra is not aligned with the hemisphere" finding will
be quantitative.
"""

from pathlib import Path
import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

OXDNA_NM = 0.8518
HERE = Path(__file__).resolve().parent
ITER = HERE / "iterations"
FIRST = ITER / "pydaedalus_first_runs"
PYD = {
    "tetra":  FIRST / "01_tetrahedron_44_scaf_full_M13_singleXOVs_2026-05-02.cndo.oxdna",
    "octa":   ITER / "pydaedalus_octahedron" / "03_octahedron_44_scaf_full_M13_singleXOVs_2026-05-12.cndo.oxdna",
    "icosa":  FIRST / "05_icosahedron_44_scaf_full_M13_singleXOVs_2026-05-02.cndo.oxdna",
}
# Cube and dodeca may live in pydaedalus_cube / pydaedalus_dodeca:
extras = [
    ("cube",   ITER / "pydaedalus_cube"),
    ("dodeca", ITER / "pydaedalus_dodeca"),
]
for name, p in extras:
    if p.exists():
        for f in p.glob("*.cndo.oxdna"):
            PYD[name] = f
            break

HEMI = {
    "R15": ITER / "dnaxis_hemi_R15" / "hemisphere.oxdna",
    "R18": ITER / "dnaxis_hemi_R18" / "hemisphere.oxdna",
    "R20": ITER / "dnaxis_hemi" / "hemisphere.oxdna",
    "R22": ITER / "dnaxis_hemi_R22" / "hemisphere.oxdna",
    "R25": ITER / "dnaxis_hemi_R25" / "hemisphere.oxdna",
}


def load_oxdna_positions(path):
    pos = []
    with open(path) as f:
        for i, line in enumerate(f):
            if i < 3:
                continue
            v = line.strip().split()
            if len(v) >= 3:
                pos.append([float(v[0]), float(v[1]), float(v[2])])
    return np.array(pos) * OXDNA_NM


def equator_radius_hemi(positions):
    """Hemi's equator = where z is minimum (its flat opening)."""
    z = positions[:, 2]
    # Identify equator band: lowest 5% of z values
    z_min = np.min(z)
    band = positions[z < z_min + 1.5]  # within 1.5 nm of equator
    if len(band) < 5:
        band = positions[z < z_min + 3.0]
    return float(np.linalg.norm(band[:, :2], axis=1).max())


def upper_base_radius(positions):
    """For a polyhedron, take only z >= 0 half (v4 splicer behavior) and
    measure the FOOTPRINT at the splice plane (z = z_min of upper half)."""
    z = positions[:, 2]
    # Center first
    center = positions.mean(axis=0)
    centered = positions - center
    z = centered[:, 2]
    upper = centered[z >= 0]
    if len(upper) < 10:
        upper = centered
    # Splice plane footprint = min-z band of upper half
    z_min = np.min(upper[:, 2])
    band = upper[upper[:, 2] < z_min + 1.5]
    if len(band) < 5:
        band = upper[upper[:, 2] < z_min + 3.0]
    return float(np.linalg.norm(band[:, :2], axis=1).max())


def main():
    # Hemi equator radii
    hemi_rad = {}
    for k, p in HEMI.items():
        if p.exists():
            pos = load_oxdna_positions(p)
            hemi_rad[k] = equator_radius_hemi(pos)
            print(f"hemi {k}: equator radius = {hemi_rad[k]:.2f} nm  (n_nt={len(pos)})")
    # Polyhedron base radii
    poly_rad = {}
    for k, p in PYD.items():
        if p.exists():
            pos = load_oxdna_positions(p)
            poly_rad[k] = upper_base_radius(pos)
            print(f"poly {k}: base radius = {poly_rad[k]:.2f} nm  (n_nt={len(pos)})")
        else:
            print(f"poly {k}: NOT FOUND at {p}")

    # Build mismatch table
    hemis = list(hemi_rad.keys())
    polys = list(poly_rad.keys())
    M = np.zeros((len(hemis), len(polys)))
    for i, h in enumerate(hemis):
        for j, p in enumerate(polys):
            M[i, j] = hemi_rad[h] - poly_rad[p]

    # Render heatmap + radius bars
    _, axes = plt.subplots(1, 2, figsize=(14, 5))

    ax = axes[0]
    im = ax.imshow(M, cmap="RdBu", vmin=-15, vmax=15, aspect="auto")
    ax.set_xticks(range(len(polys)))
    ax.set_xticklabels(polys, fontsize=11)
    ax.set_yticks(range(len(hemis)))
    ax.set_yticklabels(hemis, fontsize=11)
    ax.set_xlabel("upper-cap polyhedron", fontsize=12)
    ax.set_ylabel("hemisphere R", fontsize=12)
    ax.set_title("Radius mismatch (nm)\nR_hemi - R_polybase\n(0 = perfect alignment)", fontsize=11)
    for i in range(len(hemis)):
        for j in range(len(polys)):
            txt = f"{M[i, j]:+.1f}"
            color = "white" if abs(M[i, j]) > 8 else "black"
            ax.text(j, i, txt, ha="center", va="center", color=color, fontsize=10)
    plt.colorbar(im, ax=ax, label="ΔR (nm)")

    ax = axes[1]
    x = np.arange(len(polys))
    for i, h in enumerate(hemis):
        ax.plot(x, [hemi_rad[h]] * len(polys), "--", alpha=0.7, label=f"hemi {h}")
    ax.bar(x - 0.2, [poly_rad[p] for p in polys], width=0.4, color="orange", label="polyhedron base R")
    ax.set_xticks(x)
    ax.set_xticklabels(polys, fontsize=11)
    ax.set_ylabel("equator/base radius (nm)", fontsize=12)
    ax.set_title("Hemi equator vs polyhedron base footprint", fontsize=11)
    ax.legend(fontsize=9, loc="upper right")
    ax.grid(alpha=0.3)

    plt.suptitle("Hemi+Dome equator alignment — PI question 2026-05-13", fontsize=13)
    plt.tight_layout()
    out = HERE.parent.parent / "figures" / "hemi_dome_alignment_2026-05-13.png"
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"\nSaved: {out}")

    # Compute optimal-pair recommendations
    print("\nBest-match hemi for each polyhedron (min |ΔR|):")
    for j, p in enumerate(polys):
        best_i = np.argmin(np.abs(M[:, j]))
        print(f"  {p}: hemi {hemis[best_i]} (ΔR = {M[best_i, j]:+.2f} nm)")

    # And worst mismatch
    print("\nWorst mismatch (informative for PI's concern):")
    worst = np.unravel_index(np.argmax(np.abs(M)), M.shape)
    print(f"  hemi {hemis[worst[0]]} + {polys[worst[1]]}: ΔR = {M[worst]:+.2f} nm")

    # Write CSV
    csv_path = HERE.parent.parent / "figures" / "hemi_dome_alignment_2026-05-13.csv"
    with open(csv_path, "w") as f:
        f.write("hemi," + ",".join(polys) + "\n")
        for i, h in enumerate(hemis):
            f.write(h + "," + ",".join(f"{M[i, j]:.3f}" for j in range(len(polys))) + "\n")
    print(f"CSV: {csv_path}")


if __name__ == "__main__":
    main()
