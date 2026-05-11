"""Phase 1 of unified-routing pipeline: identify hemi↔rotunda contact nodes.

For chimera_v4_upper:
  1. Find J34-rotunda nucleotides at the splice plane (lowest-z J34 nt within
     2 nm of the dome floor).
  2. Find hemi-equator nucleotides at the splice plane (highest-z hemi nt
     within 2 nm of the bowl rim).
  3. Pair them by 3D proximity (≤ 1 nm). Each pair = one routing node where
     the scaffold should pass between hemi and rotunda.
  4. Render: top-down + side-view scatter highlighting the contact pairs.
  5. Save contact node table to a CSV for Phase 3 graph builder.

Outputs:
  experiments/chimera_v0/iterations/chimera_v4_upper/contact_nodes.csv
  figures/chimera_v4_contact_nodes_2026-05-10.png
"""

import csv
import os
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401

OXDNA_NM = 0.8518
N_HEMI = 4494
SPLICE_Z_NM = 0.5         # hemi-rotunda interface
INTERFACE_BAND_NM = 2.0   # consider nt within this band of the splice plane
PAIR_MAX_NM = 1.0         # max 3D distance for a hemi↔rotunda contact pair


def load_top(p):
    with open(p) as f:
        h = f.readline().strip().split()
        n_nt, n_strands = int(h[0]), int(h[1])
        rows = []
        for line in f:
            v = line.strip().split()
            if len(v) >= 4:
                rows.append([int(v[0]), v[1], int(v[2]), int(v[3])])
    return n_nt, n_strands, rows


def load_pos(p):
    pos = []
    with open(p) as f:
        for i, l in enumerate(f):
            if i < 3:
                continue
            v = l.strip().split()
            if len(v) >= 3:
                pos.append([float(v[0]), float(v[1]), float(v[2])])
    return np.array(pos) * OXDNA_NM


def main():
    base = Path("experiments/chimera_v0/iterations/chimera_v4_upper")
    n_nt, _, rows = load_top(base / "chimera.top")
    pos = load_pos(base / "chimera.conf")
    print(f"chimera_v4_upper: {n_nt} nt")
    scaf_sid = Counter(r[0] for r in rows).most_common(1)[0][0]

    # Hemi indices = [0..N_HEMI), dome indices = [N_HEMI..n_nt)
    hemi_idx = np.arange(N_HEMI)
    dome_idx = np.arange(N_HEMI, n_nt)
    hemi_pos = pos[hemi_idx]
    dome_pos = pos[dome_idx]

    # Hemi rim: highest-z hemi nt within INTERFACE_BAND of splice plane
    hemi_rim_mask = (hemi_pos[:, 2] >= SPLICE_Z_NM - INTERFACE_BAND_NM) & \
                    (hemi_pos[:, 2] <= SPLICE_Z_NM + INTERFACE_BAND_NM)
    hemi_rim_idx = hemi_idx[hemi_rim_mask]
    print(f"  hemi rim band z∈[{SPLICE_Z_NM-INTERFACE_BAND_NM:.1f},{SPLICE_Z_NM+INTERFACE_BAND_NM:.1f}] nm: "
          f"{len(hemi_rim_idx)} nt")

    # Dome floor: lowest-z dome nt within INTERFACE_BAND of splice plane
    dome_floor_mask = (dome_pos[:, 2] >= SPLICE_Z_NM - INTERFACE_BAND_NM) & \
                     (dome_pos[:, 2] <= SPLICE_Z_NM + INTERFACE_BAND_NM)
    dome_floor_idx = dome_idx[dome_floor_mask]
    print(f"  dome floor band: {len(dome_floor_idx)} nt")

    # Pair hemi rim to dome floor by 3D NN within PAIR_MAX_NM
    # For each dome floor nt, find nearest hemi rim nt
    contact_pairs = []  # list of (hemi_idx, dome_idx, dist_nm)
    for di in dome_floor_idx:
        d = np.linalg.norm(hemi_pos[hemi_rim_mask] - pos[di], axis=1)
        if len(d) == 0:
            continue
        k = int(np.argmin(d))
        if d[k] <= PAIR_MAX_NM:
            hi = int(hemi_rim_idx[k])
            contact_pairs.append((hi, int(di), float(d[k])))

    contact_pairs.sort(key=lambda x: x[2])
    print(f"  contact pairs (3D dist ≤ {PAIR_MAX_NM} nm): {len(contact_pairs)}")
    if contact_pairs:
        ds = np.array([p[2] for p in contact_pairs])
        print(f"  pair-distance: min={ds.min():.3f} median={np.median(ds):.3f} max={ds.max():.3f} nm")

    # Save CSV
    base.mkdir(exist_ok=True)
    csv_path = base / "contact_nodes.csv"
    with open(csv_path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["k", "hemi_idx", "hemi_x_nm", "hemi_y_nm", "hemi_z_nm",
                    "dome_idx", "dome_x_nm", "dome_y_nm", "dome_z_nm", "dist_nm"])
        for k, (hi, di, d) in enumerate(contact_pairs):
            hp = pos[hi]
            dp = pos[di]
            w.writerow([k, hi, f"{hp[0]:.3f}", f"{hp[1]:.3f}", f"{hp[2]:.3f}",
                        di, f"{dp[0]:.3f}", f"{dp[1]:.3f}", f"{dp[2]:.3f}", f"{d:.3f}"])
    print(f"Wrote {csv_path}")

    # Render: top-down + side-view + 3D
    fig = plt.figure(figsize=(18, 6))

    ax1 = fig.add_subplot(131)  # top-down
    ax1.scatter(hemi_pos[:, 0], hemi_pos[:, 1], s=0.4, c="tab:blue", alpha=0.3, label="hemi")
    ax1.scatter(dome_pos[:, 0], dome_pos[:, 1], s=0.4, c="tab:orange", alpha=0.3, label="J34 upper")
    for hi, di, _ in contact_pairs:
        ax1.plot([pos[hi, 0], pos[di, 0]], [pos[hi, 1], pos[di, 1]], "r-", lw=1.0, alpha=0.6)
    ax1.scatter([pos[i[0], 0] for i in contact_pairs], [pos[i[0], 1] for i in contact_pairs],
                s=40, c="red", marker="o", edgecolor="black", zorder=5, label=f"hemi rim ({len(contact_pairs)} nodes)")
    ax1.scatter([pos[i[1], 0] for i in contact_pairs], [pos[i[1], 1] for i in contact_pairs],
                s=40, c="orange", marker="^", edgecolor="black", zorder=5, label="dome floor")
    ax1.set_aspect("equal"); ax1.set_xlabel("x (nm)"); ax1.set_ylabel("y (nm)")
    ax1.set_title("Top-down — contact pairs at equator")
    ax1.legend(loc="upper right", fontsize=8); ax1.grid(alpha=0.3)

    ax2 = fig.add_subplot(132)  # side
    ax2.scatter(hemi_pos[:, 0], hemi_pos[:, 2], s=0.4, c="tab:blue", alpha=0.3)
    ax2.scatter(dome_pos[:, 0], dome_pos[:, 2], s=0.4, c="tab:orange", alpha=0.3)
    ax2.axhline(SPLICE_Z_NM, color="red", linestyle="--", alpha=0.4, label="splice plane")
    ax2.axhline(SPLICE_Z_NM-INTERFACE_BAND_NM, color="purple", linestyle=":", alpha=0.3)
    ax2.axhline(SPLICE_Z_NM+INTERFACE_BAND_NM, color="purple", linestyle=":", alpha=0.3, label=f"interface band ±{INTERFACE_BAND_NM} nm")
    for hi, di, _ in contact_pairs:
        ax2.plot([pos[hi, 0], pos[di, 0]], [pos[hi, 2], pos[di, 2]], "r-", lw=1.0, alpha=0.5)
    ax2.set_xlabel("x (nm)"); ax2.set_ylabel("z (nm)"); ax2.set_aspect("equal")
    ax2.set_title("Side view (xz) — pairs span the interface")
    ax2.legend(loc="upper right", fontsize=8); ax2.grid(alpha=0.3)

    ax3 = fig.add_subplot(133, projection="3d")
    ax3.scatter(hemi_pos[:, 0], hemi_pos[:, 1], hemi_pos[:, 2], s=0.3, c="tab:blue", alpha=0.25)
    ax3.scatter(dome_pos[:, 0], dome_pos[:, 1], dome_pos[:, 2], s=0.3, c="tab:orange", alpha=0.25)
    for hi, di, _ in contact_pairs:
        ax3.plot([pos[hi, 0], pos[di, 0]], [pos[hi, 1], pos[di, 1]], [pos[hi, 2], pos[di, 2]],
                 "r-", lw=1.2, alpha=0.7)
    ax3.set_xlabel("x"); ax3.set_ylabel("y"); ax3.set_zlabel("z")
    ax3.set_title(f"3D — {len(contact_pairs)} candidate routing nodes")
    ax3.view_init(elev=12, azim=30)

    plt.suptitle(f"Phase 1: hemi↔rotunda contact nodes for unified scaffold routing\n"
                 f"chimera_v4_upper, {len(contact_pairs)} pairs ≤ {PAIR_MAX_NM} nm",
                 fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = "figures/chimera_v4_contact_nodes_2026-05-10.png"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
