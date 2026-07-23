"""Render NEW chimera_dodeca_dome -- first chimera with dodecahedron as the dome.

Different from existing variants:
  - dodecahedron PLY (04_dodecahedron) had never been run through pyDAEDALUS
  - 12 pentagonal faces, 20 vertices, 30 edges
  - largest polyhedral dome to date (5580 nt = same as icosahedron)
  - chimera bbox 66 nm cubed -- biggest variant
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
    base = Path("experiments/chimera_v0/iterations/chimera_dodeca_dome")
    n_nt, n_strands, rows = read_top(base / "chimera.top")
    pos = read_pos(base / "chimera.conf")
    hemi = pos[:N_HEMI]
    dodeca = pos[N_HEMI:]
    _, scaf_len = Counter(r[0] for r in rows).most_common(1)[0]

    fig = plt.figure(figsize=(15, 6))
    ax1 = fig.add_subplot(121, projection="3d")
    ax1.scatter(hemi[:, 0], hemi[:, 1], hemi[:, 2], s=0.4, c="tab:blue", alpha=0.4,
                label=f"hemi R=20 ({len(hemi)} nt)")
    ax1.scatter(dodeca[:, 0], dodeca[:, 1], dodeca[:, 2], s=0.8, c="darkgoldenrod", alpha=0.8,
                label=f"dodeca upper ({len(dodeca)} nt)")
    ax1.set_xlabel("x (nm)"); ax1.set_ylabel("y (nm)"); ax1.set_zlabel("z (nm)")
    ax1.set_title("chimera_dodeca_dome -- first chimera with dodecahedron dome\n"
                  "12 pentagonal faces, soccer-ball-style cap on R=20 hemi")
    ax1.legend(loc="upper left", fontsize=9)
    ax1.view_init(elev=12, azim=30)
    rng = max(np.ptp(pos[:, 0]), np.ptp(pos[:, 1]), np.ptp(pos[:, 2])) / 2
    cx, cy, cz = pos[:, 0].mean(), pos[:, 1].mean(), pos[:, 2].mean()
    ax1.set_xlim(cx - rng, cx + rng); ax1.set_ylim(cy - rng, cy + rng); ax1.set_zlim(cz - rng, cz + rng)

    ax2 = fig.add_subplot(122)
    ax2.scatter(hemi[:, 0], hemi[:, 2], s=0.4, c="tab:blue", alpha=0.4, label="hemi R=20")
    ax2.scatter(dodeca[:, 0], dodeca[:, 2], s=0.8, c="darkgoldenrod", alpha=0.8, label="dodeca upper")
    ax2.axhline(0.5, color="black", linestyle="--", alpha=0.3, label="splice plane")
    ax2.set_xlabel("x (nm)"); ax2.set_ylabel("z (nm)"); ax2.set_aspect("equal")
    ax2.set_title("Side view (xz) -- pentagonal dodeca dome above hemi")
    ax2.legend(loc="upper right", fontsize=9); ax2.grid(True, alpha=0.3)

    annot = (
        "AFK-T2: chimera_dodeca_dome (dodecahedron, never tried before):\n"
        f"  total nt:    {n_nt}\n"
        f"  strands:     {n_strands}\n"
        f"  scaffold:    {scaf_len} nt 1 closed loop (v1 splicer)\n"
        f"  hemi R=20:   {len(hemi)} nt\n"
        f"  dodeca upper:{len(dodeca)} nt (upper-half of 5580-nt dodecahedron)\n"
        f"  bbox:        {np.ptp(pos[:, 0]):.0f} x {np.ptp(pos[:, 1]):.0f} x {np.ptp(pos[:, 2]):.0f} nm\n"
        f"  fits in M13 (7249): {'YES' if n_nt<=7249 else 'NO'}\n"
        f"  fits in M13+p8064 (15313): {'YES' if n_nt<=15313 else 'NO'}"
    )
    fig.text(0.01, 0.01, annot, fontsize=9, family="monospace",
             bbox=dict(boxstyle="round", fc="lightyellow", alpha=0.9))

    plt.suptitle(f"chimera_dodeca_dome -- NEW first-dodecahedron chimera ({n_nt} nt)",
                 fontsize=14, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/chimera_dodeca_dome_2026-05-12.png")
    out.parent.mkdir(exist_ok=True)
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
