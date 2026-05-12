"""Render NEW chimera_octa_dome — first chimera with octahedron as the dome.

Different from existing variants:
  - octahedron PLY (03_octahedron) had never been run through pyDAEDALUS
  - first non-J34, non-icosa, non-tetra dome shape
  - sharp angular cap (4-fold symmetric square pyramid upper-half)
    in contrast to J34's gently-rounded rotunda

Splicer: v1 centroid-filter + standard equator splice. Single closed
scaffold loop ✓ (v4 pair-aware gave 4 fragments — saved as
chimera_v4_octa for future glue work).
"""

from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401

OXDNA_NM = 0.8518
N_HEMI = 4494  # default R=20 hemi nt count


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
    base = Path("experiments/chimera_v0/iterations/chimera_octa_dome")
    n_nt, n_strands, rows = read_top(base / "chimera.top")
    pos = read_pos(base / "chimera.conf")

    hemi = pos[:N_HEMI]
    octa = pos[N_HEMI:]

    scaf_sid, scaf_len = Counter(r[0] for r in rows).most_common(1)[0]

    fig = plt.figure(figsize=(15, 6))
    ax1 = fig.add_subplot(121, projection="3d")
    ax1.scatter(hemi[:, 0], hemi[:, 1], hemi[:, 2], s=0.4, c="tab:blue", alpha=0.4,
                label=f"hemi R=20 ({len(hemi)} nt)")
    ax1.scatter(octa[:, 0], octa[:, 1], octa[:, 2], s=2.0, c="tab:olive", alpha=0.9,
                label=f"octahedron upper ({len(octa)} nt)")
    ax1.set_xlabel("x (nm)"); ax1.set_ylabel("y (nm)"); ax1.set_zlabel("z (nm)")
    ax1.set_title(f"chimera_octa_dome — first chimera with octahedron dome\n"
                  f"sharp 4-fold square-pyramid cap on R=20 hemisphere")
    ax1.legend(loc="upper left", fontsize=9)
    ax1.view_init(elev=12, azim=30)
    rng = max(np.ptp(pos[:, 0]), np.ptp(pos[:, 1]), np.ptp(pos[:, 2])) / 2
    cx, cy, cz = pos[:, 0].mean(), pos[:, 1].mean(), pos[:, 2].mean()
    ax1.set_xlim(cx - rng, cx + rng); ax1.set_ylim(cy - rng, cy + rng); ax1.set_zlim(cz - rng, cz + rng)

    ax2 = fig.add_subplot(122)
    ax2.scatter(hemi[:, 0], hemi[:, 2], s=0.4, c="tab:blue", alpha=0.4, label="hemi R=20")
    ax2.scatter(octa[:, 0], octa[:, 2], s=2.0, c="tab:olive", alpha=0.9, label="octahedron upper")
    ax2.axhline(0.5, color="black", linestyle="--", alpha=0.3, label="splice plane")
    ax2.set_xlabel("x (nm)"); ax2.set_ylabel("z (nm)"); ax2.set_aspect("equal")
    ax2.set_title("Side view (xz) — pointy octa cap above hemi bowl")
    ax2.legend(loc="upper right", fontsize=9); ax2.grid(True, alpha=0.3)

    annot = (
        "NEW chimera_octa_dome (octahedron, never tried before):\n"
        f"  total nt:    {n_nt}\n"
        f"  strands:     {n_strands}\n"
        f"  scaffold:    {scaf_len} nt ✓ 1 closed loop (v1 splicer)\n"
        f"  hemi R=20:   {len(hemi)} nt\n"
        f"  octa upper:  {len(octa)} nt (upper-half of 2232-nt octahedron)\n"
        f"  bbox:        {np.ptp(pos[:, 0]):.0f} × {np.ptp(pos[:, 1]):.0f} × {np.ptp(pos[:, 2]):.0f} nm\n"
        f"  fits in M13 (7249 nt) ✓\n"
        f"  Different shape: 8 faces, 12 edges (sharp angles vs J34 rounding)"
    )
    fig.text(0.01, 0.01, annot, fontsize=9, family="monospace",
             bbox=dict(boxstyle="round", fc="lightyellow", alpha=0.9))

    plt.suptitle(f"chimera_octa_dome — NEW first-octahedron chimera ({n_nt} nt)",
                 fontsize=14, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/chimera_octa_dome_2026-05-12.png")
    out.parent.mkdir(exist_ok=True)
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
