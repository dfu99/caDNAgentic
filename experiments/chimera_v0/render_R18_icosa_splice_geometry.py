#!/usr/bin/env python3
"""Render: WHY does R18+icosa V12 give 8 nm pair distance despite |delta R|=0.58?

Plots hemi-eq scaffold nt and icosa-base scaffold nt in xy at z ≈ splice plane.
Reveals the geometric mismatch.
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


def load(top_p, conf_p):
    rows = []
    with open(top_p) as f:
        f.readline()
        for line in f:
            v = line.strip().split()
            if len(v) >= 4:
                rows.append([int(v[0]), v[1], int(v[2]), int(v[3])])
    pos = []
    with open(conf_p) as f:
        for i, line in enumerate(f):
            if i < 3:
                continue
            v = line.strip().split()
            if len(v) >= 3:
                pos.append([float(v[0]), float(v[1]), float(v[2])])
    pos = np.array(pos) * OXDNA_NM
    sl = Counter(r[0] for r in rows)
    scaf_sid = max(sl.items(), key=lambda x: x[1])[0]
    return rows, pos, scaf_sid


def main():
    # Hemi R18 (flipped so eq at z=0.51)
    h_rows, h_pos, h_sid = load(ITER / "dnaxis_hemi_R18" / "hemisphere.top",
                                  ITER / "dnaxis_hemi_R18" / "hemisphere.conf")
    h_pos[:, 2] *= -1  # flip z
    h_zmax = h_pos[:, 2].max()
    h_band = np.array([h_pos[i] for i, r in enumerate(h_rows)
                       if r[0] == h_sid and abs(h_pos[i, 2] - h_zmax) < 2.0])

    # Icosa upper-half (centered, kept z >= 0)
    i_rows, i_pos, i_sid = load(ITER / "pydaedalus_first_runs" /
                                  "05_icosahedron_44_scaf_full_M13_singleXOVs_2026-05-02.cndo.top",
                                  ITER / "pydaedalus_first_runs" /
                                  "05_icosahedron_44_scaf_full_M13_singleXOVs_2026-05-02.cndo.oxdna")
    i_pos -= i_pos.mean(axis=0)
    # Upper-half = strands with centroid z >= 0
    strand_zs = {}
    for k, r in enumerate(i_rows):
        strand_zs.setdefault(r[0], []).append(i_pos[k, 2])
    keep_sids = {sid for sid, zs in strand_zs.items() if np.mean(zs) >= 0 or sid == i_sid}
    upper_idx = [k for k, r in enumerate(i_rows) if r[0] in keep_sids]
    i_pos_u = i_pos[upper_idx]
    i_top_u = [i_rows[k] for k in upper_idx]
    # Translate so z_min = h_zmax
    z_shift = h_zmax - i_pos_u[:, 2].min()
    i_pos_u = i_pos_u + np.array([0, 0, z_shift])
    # Filter scaffold nt within z_window of splice plane
    i_scaf_band = np.array([i_pos_u[k] for k, r in enumerate(i_top_u)
                            if r[0] == i_sid and abs(i_pos_u[k, 2] - h_zmax) < 2.0])

    print(f"R18 hemi: {len(h_band)} eq-scaffold nt in z_window")
    print(f"icosa: {len(i_scaf_band)} upper-base-scaffold nt in z_window")

    # Find closest pair
    best_d = 1e9
    best_h, best_i = None, None
    for hp in h_band:
        dists = np.linalg.norm(i_scaf_band - hp, axis=1)
        j = int(np.argmin(dists))
        if dists[j] < best_d:
            best_d = float(dists[j])
            best_h = hp
            best_i = i_scaf_band[j]
    print(f"Closest pair distance: {best_d:.2f} nm")

    # Plot xy
    _, axes = plt.subplots(1, 2, figsize=(12, 6))

    ax = axes[0]
    ax.scatter(h_band[:, 0], h_band[:, 1], s=12, c="tab:blue", alpha=0.6,
               label=f"R18 hemi-eq scaffold ({len(h_band)} nt)")
    ax.scatter(i_scaf_band[:, 0], i_scaf_band[:, 1], s=30, c="tab:orange",
               alpha=0.7, label=f"icosa upper-base scaffold ({len(i_scaf_band)} nt)")
    ax.plot([best_h[0], best_i[0]], [best_h[1], best_i[1]], "r-", lw=2.5,
            label=f"closest pair: {best_d:.2f} nm")
    ax.scatter([best_h[0]], [best_h[1]], s=200, c="red", marker="*", edgecolor="black", zorder=10)
    ax.scatter([best_i[0]], [best_i[1]], s=200, c="red", marker="*", edgecolor="black", zorder=10)
    ax.set_aspect("equal")
    ax.set_xlabel("x (nm)", fontsize=11)
    ax.set_ylabel("y (nm)", fontsize=11)
    ax.set_title(f"R18+icosa V12: xy at splice plane (z={h_zmax:.2f} nm)\nhemi-eq forms ring; icosa scaffold sparse",
                 fontsize=10)
    ax.legend(fontsize=9, loc="upper right")
    ax.grid(alpha=0.3)

    # Polar / angular view
    ax = axes[1]
    theta_h = np.arctan2(h_band[:, 1], h_band[:, 0]) * 180 / np.pi
    r_h = np.linalg.norm(h_band[:, :2], axis=1)
    theta_i = np.arctan2(i_scaf_band[:, 1], i_scaf_band[:, 0]) * 180 / np.pi
    r_i = np.linalg.norm(i_scaf_band[:, :2], axis=1)
    ax.scatter(theta_h, r_h, s=12, c="tab:blue", alpha=0.6, label="R18 hemi-eq")
    ax.scatter(theta_i, r_i, s=30, c="tab:orange", alpha=0.7, label="icosa upper-base")
    ax.set_xlabel("theta (deg)", fontsize=11)
    ax.set_ylabel("r (nm)", fontsize=11)
    ax.set_title("Angular distribution (theta, r)\nicosa nt cluster at 5 vertex angles", fontsize=10)
    ax.legend(fontsize=9)
    ax.grid(alpha=0.3)
    ax.set_xlim(-180, 180)

    plt.suptitle("R18+icosa V12 pair distance 8.11 nm — geometry explanation\n"
                 "Even with |ΔR|=0.58 nm, icosa's 5-vertex angular clustering mismatches dnaxis's 21-bp-multiple ring spacing",
                 fontsize=12, fontweight="bold")
    plt.tight_layout()
    out = HERE.parent.parent / "figures" / "R18_icosa_splice_geometry_2026-05-13.png"
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
