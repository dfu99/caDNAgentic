"""Render two chimera variants side by side: J34-dome chimera vs icosahedron chimera."""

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


def panel(ax, conf_path, n_hemi, title):
    p = read_pos(conf_path)
    hemi = p[:n_hemi]
    dome = p[n_hemi:]
    ax.scatter(hemi[:, 0], hemi[:, 1], hemi[:, 2], s=0.4, c="tab:blue", alpha=0.5,
               label=f"hemisphere ({len(hemi)} nt)")
    ax.scatter(dome[:, 0], dome[:, 1], dome[:, 2], s=0.4, c="tab:orange", alpha=0.5,
               label=f"dome ({len(dome)} nt)")
    ax.set_title(f"{title}\n{len(p)} nt total")
    ax.legend(loc="upper left", fontsize=8)
    ax.set_xlabel("x (nm)")
    ax.set_ylabel("y (nm)")
    ax.set_zlabel("z (nm)")
    ax.view_init(elev=15, azim=30)
    rng = max(np.ptp(p[:, 0]), np.ptp(p[:, 1]), np.ptp(p[:, 2])) / 2
    cx, cy, cz = p[:, 0].mean(), p[:, 1].mean(), p[:, 2].mean()
    ax.set_xlim(cx - rng, cx + rng)
    ax.set_ylim(cy - rng, cy + rng)
    ax.set_zlim(cz - rng, cz + rng)


def main():
    fig = plt.figure(figsize=(14, 6))
    ax1 = fig.add_subplot(121, projection="3d")
    panel(ax1, "experiments/chimera_v0/iterations/chimera_spliced/chimera.conf",
          n_hemi=4494, title="Symmetric chimera: hemi + J34 dome")
    ax2 = fig.add_subplot(122, projection="3d")
    panel(ax2, "experiments/chimera_v0/iterations/chimera_icosa/chimera.conf",
          n_hemi=4494, title="Asymmetric chimera: hemi + icosahedron")
    plt.suptitle("Chimera variants: same hemisphere, different domes", fontsize=14)
    plt.tight_layout()
    out = "figures/chimera_pair_2026-05-05.png"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    plt.savefig(out, dpi=120, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
