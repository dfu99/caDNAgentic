"""Render side-by-side comparison of all dome shapes built so far.

After AFK-T1+T2 the library has 5 distinct dome polyhedra spliced onto
R=20 hemi: tetra (3177 nt), octa (6138), cube (6050), J34 (10734),
icosa (8516), dodeca (8604). This figure makes the dome-shape diversity
of the splicer visible at a glance.
"""

from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401

OXDNA_NM = 0.8518
N_HEMI = 4494

# (variant_dir, dome label, dome color, hemi nt count override)
VARIANTS = [
    ("chimera_R15_tetra", "tetra (R=15)", "tab:red", 2436),  # R=15 hemi nt count
    ("chimera_octa_dome", "octahedron",  "tab:olive", N_HEMI),
    ("chimera_cube_dome", "cube",         "tab:brown", N_HEMI),
    ("chimera_spliced",   "J34 rotunda", "tab:purple", N_HEMI),
    ("chimera_icosa",     "icosahedron", "tab:cyan",   N_HEMI),
    ("chimera_dodeca_dome","dodecahedron","darkgoldenrod", N_HEMI),
]


def read_top(p):
    with open(p) as f:
        h = f.readline().strip().split()
        n_nt, n_strands = int(h[0]), int(h[1])
        rows = [l.strip().split() for l in f if l.strip()]
    return n_nt, n_strands, [[int(r[0]), r[1], int(r[2]), int(r[3])] for r in rows]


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
    fig = plt.figure(figsize=(18, 11))
    base = Path("experiments/chimera_v0/iterations")

    for idx, (vname, label, color, n_hemi) in enumerate(VARIANTS):
        ax = fig.add_subplot(2, 3, idx + 1, projection="3d")
        n_nt, n_strands, rows = read_top(base / vname / "chimera.top")
        pos = read_pos(base / vname / "chimera.conf")

        # Use file-index split (splicer concatenates hemi first, then dome)
        hemi = pos[:n_hemi]
        dome = pos[n_hemi:]

        ax.scatter(hemi[:, 0], hemi[:, 1], hemi[:, 2], s=0.3, c="tab:blue", alpha=0.3,
                   label="hemi")
        ax.scatter(dome[:, 0], dome[:, 1], dome[:, 2], s=1.0, c=color, alpha=0.85,
                   label=label)
        scaf_sid, scaf_len = Counter(r[0] for r in rows).most_common(1)[0]
        ax.set_title(f"{vname}\n{label}: {n_nt} nt, scaf {scaf_len}",
                     fontsize=10)
        ax.set_xlabel("x"); ax.set_ylabel("y"); ax.set_zlabel("z")
        ax.view_init(elev=12, azim=30)
        # Center & equal range
        rng = max(np.ptp(pos[:, 0]), np.ptp(pos[:, 1]), np.ptp(pos[:, 2])) / 2
        cx, cy, cz = pos[:, 0].mean(), pos[:, 1].mean(), pos[:, 2].mean()
        ax.set_xlim(cx - rng, cx + rng)
        ax.set_ylim(cy - rng, cy + rng)
        ax.set_zlim(cz - rng, cz + rng)
        ax.legend(loc="upper left", fontsize=8)

    plt.suptitle("Dome-shape diversity — caDNAgentic splicer accepts ANY polyhedron\n"
                 "6 distinct dome topologies (3 NEW after AFK-T1/T2: octa, cube, dodeca)",
                 fontsize=14, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/dome_shapes_comparison_2026-05-12.png")
    out.parent.mkdir(exist_ok=True)
    plt.savefig(out, dpi=120, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
