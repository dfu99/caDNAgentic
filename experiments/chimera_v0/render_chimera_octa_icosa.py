"""Render NEW chimera_octa_icosa -- second pure-polyhedral chimera (no hemi).

After chimera_tetra_icosa (the first pure-polyhedral), this is the
second: octahedron base + icosahedron upper-half. Both halves from
pyDAEDALUS (DAEDALUS+DAEDALUS composition), no curved-surface hemi.
"""

from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401

OXDNA_NM = 0.8518
N_OCTA = 2232  # full octahedron from pyDAEDALUS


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
    base = Path("experiments/chimera_v0/iterations/chimera_octa_icosa")
    n_nt, n_strands, rows = read_top(base / "chimera.top")
    pos = read_pos(base / "chimera.conf")
    octa = pos[:N_OCTA]
    icosa = pos[N_OCTA:]
    _, scaf_len = Counter(r[0] for r in rows).most_common(1)[0]

    fig = plt.figure(figsize=(15, 6))
    ax1 = fig.add_subplot(121, projection="3d")
    ax1.scatter(octa[:, 0], octa[:, 1], octa[:, 2], s=1.2, c="tab:olive", alpha=0.85,
                label=f"octahedron base ({len(octa)} nt)")
    ax1.scatter(icosa[:, 0], icosa[:, 1], icosa[:, 2], s=0.8, c="tab:cyan", alpha=0.7,
                label=f"icosahedron upper ({len(icosa)} nt)")
    ax1.set_xlabel("x (nm)"); ax1.set_ylabel("y (nm)"); ax1.set_zlabel("z (nm)")
    ax1.set_title("NEW chimera_octa_icosa -- 2nd pure-polyhedral chimera (no hemi)\n"
                  "DAEDALUS octahedron + DAEDALUS icosahedron-upper")
    ax1.legend(loc="upper left", fontsize=9)
    ax1.view_init(elev=12, azim=30)
    rng = max(np.ptp(pos[:, 0]), np.ptp(pos[:, 1]), np.ptp(pos[:, 2])) / 2
    cx, cy, cz = pos[:, 0].mean(), pos[:, 1].mean(), pos[:, 2].mean()
    ax1.set_xlim(cx - rng, cx + rng); ax1.set_ylim(cy - rng, cy + rng); ax1.set_zlim(cz - rng, cz + rng)

    ax2 = fig.add_subplot(122)
    ax2.scatter(octa[:, 0], octa[:, 2], s=1.2, c="tab:olive", alpha=0.85, label="octa base")
    ax2.scatter(icosa[:, 0], icosa[:, 2], s=0.8, c="tab:cyan", alpha=0.7, label="icosa upper")
    ax2.set_xlabel("x (nm)"); ax2.set_ylabel("z (nm)"); ax2.set_aspect("equal")
    ax2.set_title("Side view (xz) -- icosa-upper above octa")
    ax2.legend(loc="upper right", fontsize=9); ax2.grid(True, alpha=0.3)

    annot = (
        "AFK-T3: NEW pure-polyhedral chimera_octa_icosa:\n"
        f"  total nt:    {n_nt}\n"
        f"  strands:     {n_strands}\n"
        f"  scaffold:    {scaf_len} nt 1 closed loop (v1 splicer)\n"
        f"  octa base:   {len(octa)} nt (full octahedron)\n"
        f"  icosa upper: {len(icosa)} nt (upper-half of 5580-nt icosa)\n"
        f"  bbox:        {np.ptp(pos[:, 0]):.0f} x {np.ptp(pos[:, 1]):.0f} x {np.ptp(pos[:, 2]):.0f} nm\n"
        f"  fits in M13 (7249): {'YES' if n_nt<=7249 else 'NO'}\n"
        f"  2nd pure-polyhedral after chimera_tetra_icosa"
    )
    fig.text(0.01, 0.01, annot, fontsize=9, family="monospace",
             bbox=dict(boxstyle="round", fc="lightyellow", alpha=0.9))

    plt.suptitle(f"chimera_octa_icosa -- pure-polyhedral combo ({n_nt} nt)",
                 fontsize=14, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/chimera_octa_icosa_2026-05-12.png")
    out.parent.mkdir(exist_ok=True)
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
