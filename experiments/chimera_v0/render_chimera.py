"""Render the spliced chimera, color-coded by hemisphere vs dome."""

import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401


OXDNA_NM = 0.8518


def read_pos(p):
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
    chim = read_pos("experiments/chimera_v0/iterations/chimera_spliced/chimera.conf")
    # Hemisphere is the first 4494 nt; J34 upper is the rest.
    n_hemi = 4494
    hemi = chim[:n_hemi]
    dome = chim[n_hemi:]

    fig = plt.figure(figsize=(15, 6))
    # 3D oblique view
    ax1 = fig.add_subplot(121, projection="3d")
    ax1.scatter(hemi[:, 0], hemi[:, 1], hemi[:, 2], s=0.4, c="tab:blue", alpha=0.5,
                label=f"hemisphere ({len(hemi)} nt)")
    ax1.scatter(dome[:, 0], dome[:, 1], dome[:, 2], s=0.4, c="tab:orange", alpha=0.5,
                label=f"J34 upper rotunda ({len(dome)} nt)")
    ax1.set_xlabel("x (nm)")
    ax1.set_ylabel("y (nm)")
    ax1.set_zlabel("z (nm)")
    ax1.set_title(f"chimera.oxdna — {len(chim)} nt total\n(hemisphere bottom + J34 dome top, spliced at z=0)")
    ax1.legend(loc="upper left", fontsize=9)
    ax1.view_init(elev=15, azim=30)
    rng = max(np.ptp(chim[:, 0]), np.ptp(chim[:, 1]), np.ptp(chim[:, 2])) / 2
    cx, cy, cz = chim[:, 0].mean(), chim[:, 1].mean(), chim[:, 2].mean()
    ax1.set_xlim(cx - rng, cx + rng)
    ax1.set_ylim(cy - rng, cy + rng)
    ax1.set_zlim(cz - rng, cz + rng)

    # Side view
    ax2 = fig.add_subplot(122)
    ax2.scatter(hemi[:, 0], hemi[:, 2], s=0.4, c="tab:blue", alpha=0.5,
                label="hemisphere")
    ax2.scatter(dome[:, 0], dome[:, 2], s=0.4, c="tab:orange", alpha=0.5,
                label="J34 upper rotunda")
    ax2.axhline(0, color="red", linestyle="--", alpha=0.5, label="splice plane (z=0)")
    ax2.set_xlabel("x (nm)")
    ax2.set_ylabel("z (nm)")
    ax2.set_aspect("equal")
    ax2.set_title("Side view (xz projection)")
    ax2.legend(loc="upper right", fontsize=9)
    ax2.grid(True, alpha=0.3)

    plt.suptitle("CHIMERA: hemisphere + J34 dome fused into single .oxdna", fontsize=14)
    plt.tight_layout()
    out = "figures/chimera_spliced_2026-05-05.png"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    plt.savefig(out, dpi=120, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
