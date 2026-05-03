"""Render the dnaxis hemisphere alongside the J34 dome for chimera comparison."""

import os
import sys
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
    return np.array(pos) * 0.8518  # convert oxDNA units to nm


def main():
    hemi_path = "experiments/chimera_v0/iterations/dnaxis_hemi/hemisphere.conf"
    j34_path = "experiments/chimera_v0/iterations/j34_singleXO/22_pentagonal_orthobirotunda_(J34)_33_scaf_full_M13_singleXOVs_2026-05-03.cndo.oxdna"

    fig = plt.figure(figsize=(15, 6))

    if os.path.exists(hemi_path):
        hemi = read_oxdna_positions(hemi_path)
        ax1 = fig.add_subplot(131, projection="3d")
        ax1.scatter(hemi[:, 0], hemi[:, 1], hemi[:, 2], s=0.5, c="tab:blue", alpha=0.5)
        ax1.set_title(f"dnaxis hemisphere\n{len(hemi)} nt, R~20nm")
        ax1.set_xlabel("x (nm)")
        ax1.set_ylabel("y (nm)")
        ax1.set_zlabel("z (nm)")

    if os.path.exists(j34_path):
        j34 = read_oxdna_positions(j34_path)
        ax2 = fig.add_subplot(132, projection="3d")
        ax2.scatter(j34[:, 0], j34[:, 1], j34[:, 2], s=0.5, c="tab:orange", alpha=0.5)
        ax2.set_title(f"pyDAEDALUS J34 dome\n{len(j34)} nt")
        ax2.set_xlabel("x (nm)")
        ax2.set_ylabel("y (nm)")
        ax2.set_zlabel("z (nm)")

    if os.path.exists(hemi_path) and os.path.exists(j34_path):
        ax3 = fig.add_subplot(133, projection="3d")
        # Translate j34 dome to sit ABOVE hemisphere equator
        # First put hemisphere with equator at z=0 (already is)
        # Then put J34 with its lowest z at hemi's max z
        j34_shifted = j34.copy()
        j34_shifted[:, 2] = j34_shifted[:, 2] - j34[:, 2].min() + hemi[:, 2].max()
        ax3.scatter(hemi[:, 0], hemi[:, 1], hemi[:, 2], s=0.5, c="tab:blue",
                    alpha=0.5, label=f"hemisphere ({len(hemi)} nt)")
        ax3.scatter(j34_shifted[:, 0], j34_shifted[:, 1], j34_shifted[:, 2],
                    s=0.5, c="tab:orange", alpha=0.5, label=f"J34 dome ({len(j34)} nt)")
        ax3.set_title(f"chimera concept\n{len(hemi) + len(j34)} nt total")
        ax3.set_xlabel("x (nm)")
        ax3.set_ylabel("y (nm)")
        ax3.set_zlabel("z (nm)")
        ax3.legend(fontsize=8)

    plt.suptitle("Hemisphere verification + chimera target", fontsize=14)
    plt.tight_layout()
    out = "figures/hemisphere_verify_2026-05-03.png"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    plt.savefig(out, dpi=120, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
