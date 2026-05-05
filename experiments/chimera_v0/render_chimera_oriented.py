"""Render chimera with correct orientation:
- Hemisphere = LOWER half (bowl pointing down, equator at z=0)
- J34 upper rotunda = UPPER half (sitting on z=0)
Identify splice candidates at the equator (z=0).
"""

import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401


def read_oxdna_positions(conf_path):
    pos = []
    with open(conf_path) as f:
        for i, line in enumerate(f):
            if i < 3:
                continue
            v = line.strip().split()
            if len(v) >= 3:
                pos.append([float(v[0]), float(v[1]), float(v[2])])
    return np.array(pos) * 0.8518  # oxDNA units to nm


def find_splice_pairs(equator_a, equator_b, n_pairs=10):
    """Greedy matching: for each point in equator_a, find nearest in equator_b.
    Returns list of (idx_a, idx_b, dist) tuples sorted by distance."""
    pairs = []
    for i, p in enumerate(equator_a):
        d = np.linalg.norm(equator_b - p, axis=1)
        j = int(np.argmin(d))
        pairs.append((i, j, float(d[j])))
    pairs.sort(key=lambda x: x[2])
    return pairs[:n_pairs]


def main():
    hemi_path = "experiments/chimera_v0/iterations/dnaxis_hemi/hemisphere.conf"
    j34_path = "experiments/chimera_v0/iterations/j34_singleXO/22_pentagonal_orthobirotunda_(J34)_33_scaf_full_M13_singleXOVs_2026-05-03.cndo.oxdna"

    hemi = read_oxdna_positions(hemi_path)
    j34 = read_oxdna_positions(j34_path)

    # Flip hemisphere: was bowl pointing UP (equator z=0, apex z=+14).
    # Want bowl pointing DOWN (equator z=0 = top, apex z=-14).
    hemi_flipped = hemi.copy()
    hemi_flipped[:, 2] = -hemi_flipped[:, 2]

    # Use only upper rotunda of J34: z >= 0 (decagonal waist at z=0 -> apex at z=+19)
    j34_upper_mask = j34[:, 2] >= -0.5  # tiny slack to keep waist nuclei
    j34_upper = j34[j34_upper_mask].copy()
    # No translation needed: j34 waist is at ~z=0 already, hemisphere equator at z=0

    # Identify splice rings:
    # - hemisphere equator: nuclei within +/- 1nm of z=0
    hemi_eq_mask = np.abs(hemi_flipped[:, 2]) < 1.0
    hemi_eq = hemi_flipped[hemi_eq_mask]
    # - J34 waist (decagonal): take nuclei within +/- 1.5nm of z=0
    j34_waist_mask = np.abs(j34_upper[:, 2]) < 1.5
    j34_waist = j34_upper[j34_waist_mask]

    print(f"hemisphere equator ring: {len(hemi_eq)} nuclei (mean r = {np.linalg.norm(hemi_eq[:,:2],axis=1).mean():.2f} nm)")
    print(f"J34 waist ring         : {len(j34_waist)} nuclei (mean r = {np.linalg.norm(j34_waist[:,:2],axis=1).mean():.2f} nm)")

    # Find splice candidate pairs (closest hemi-equator/J34-waist nuclei)
    pairs = find_splice_pairs(hemi_eq, j34_waist, n_pairs=20)
    print(f"\nTop 10 splice candidates (smallest 3D distance):")
    for k, (i, j, d) in enumerate(pairs[:10]):
        print(f"  pair{k:2d}: hemi_eq[{i:3d}]={hemi_eq[i].round(2)}  <-->  j34_waist[{j:3d}]={j34_waist[j].round(2)}  dist={d:.2f} nm")

    # ============== RENDER ==============
    fig = plt.figure(figsize=(16, 7))

    # Panel 1: oriented chimera composite
    ax1 = fig.add_subplot(121, projection="3d")
    ax1.scatter(hemi_flipped[:, 0], hemi_flipped[:, 1], hemi_flipped[:, 2],
                s=0.5, c="tab:blue", alpha=0.4, label=f"hemisphere ({len(hemi)} nt)")
    ax1.scatter(j34_upper[:, 0], j34_upper[:, 1], j34_upper[:, 2],
                s=0.5, c="tab:orange", alpha=0.4, label=f"J34 upper rotunda ({len(j34_upper)} nt)")
    # Mark equator z=0 plane
    th = np.linspace(0, 2 * np.pi, 64)
    ax1.plot(20 * np.cos(th), 20 * np.sin(th), np.zeros_like(th),
             "k--", lw=1, alpha=0.6, label="equator z=0")
    ax1.set_title(f"Chimera oriented correctly\nhemisphere bowl + J34 upper rotunda")
    ax1.set_xlabel("x (nm)")
    ax1.set_ylabel("y (nm)")
    ax1.set_zlabel("z (nm)")
    ax1.legend(loc="upper left", fontsize=8)
    ax1.view_init(elev=15, azim=30)

    # Panel 2: equator splice candidates (top view + closeup)
    ax2 = fig.add_subplot(122)
    ax2.scatter(hemi_eq[:, 0], hemi_eq[:, 1], s=8, c="tab:blue", alpha=0.5,
                label=f"hemi equator ({len(hemi_eq)} nt)")
    ax2.scatter(j34_waist[:, 0], j34_waist[:, 1], s=20, c="tab:orange", alpha=0.6,
                label=f"J34 waist ({len(j34_waist)} nt)")
    # Draw lines for top 10 splice candidates
    for k, (i, j, d) in enumerate(pairs[:10]):
        ax2.plot([hemi_eq[i, 0], j34_waist[j, 0]],
                 [hemi_eq[i, 1], j34_waist[j, 1]],
                 "r-", lw=1.5, alpha=0.7)
        ax2.scatter([hemi_eq[i, 0]], [hemi_eq[i, 1]], s=40, c="red",
                    edgecolor="black", zorder=5)
        ax2.scatter([j34_waist[j, 0]], [j34_waist[j, 1]], s=40, c="red",
                    edgecolor="black", zorder=5)
    ax2.set_aspect("equal")
    ax2.set_title(f"Equator (z~0) top view\nred lines = top 10 splice candidates\n(mean dist = {np.mean([d for _,_,d in pairs[:10]]):.2f} nm)")
    ax2.set_xlabel("x (nm)")
    ax2.set_ylabel("y (nm)")
    ax2.legend(loc="upper right", fontsize=8)
    ax2.grid(True, alpha=0.3)

    plt.suptitle("Chimera v0: hemisphere + J34 upper rotunda — splice planning", fontsize=13)
    plt.tight_layout()
    out = "figures/chimera_oriented_splice_2026-05-05.png"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    plt.savefig(out, dpi=120, bbox_inches="tight")
    print(f"\nWrote {out}")

    # Save splice pair data
    out_data = "experiments/chimera_v0/iterations/dnaxis_hemi/splice_candidates.txt"
    with open(out_data, "w") as f:
        f.write("# Top 20 splice candidates (hemi-equator <-> J34-waist)\n")
        f.write("# k  hemi_eq_idx  hemi_eq_x  hemi_eq_y  hemi_eq_z  j34_waist_idx  j34_x  j34_y  j34_z  dist_nm\n")
        for k, (i, j, d) in enumerate(pairs[:20]):
            f.write(f"{k} {i} {hemi_eq[i,0]:.3f} {hemi_eq[i,1]:.3f} {hemi_eq[i,2]:.3f} "
                    f"{j} {j34_waist[j,0]:.3f} {j34_waist[j,1]:.3f} {j34_waist[j,2]:.3f} {d:.3f}\n")
    print(f"Wrote {out_data}")


if __name__ == "__main__":
    main()
