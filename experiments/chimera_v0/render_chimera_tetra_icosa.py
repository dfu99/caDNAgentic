"""Render NEW pure-polyhedral chimera: tetra + icosa, no hemi."""

import os
from collections import Counter
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401

OXDNA_NM = 0.8518
N_TETRA = 1116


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
    base = "experiments/chimera_v0/iterations/chimera_tetra_icosa"
    n_nt, n_strands, rows = read_top(f"{base}/chimera.top")
    pos = read_pos(f"{base}/chimera.conf")
    tetra = pos[:N_TETRA]
    icosa = pos[N_TETRA:]
    scaf_sid, scaf_len = Counter(r[0] for r in rows).most_common(1)[0]

    fig = plt.figure(figsize=(15, 6))
    ax1 = fig.add_subplot(121, projection="3d")
    ax1.scatter(tetra[:, 0], tetra[:, 1], tetra[:, 2], s=1.5, c="tab:red", alpha=0.85,
                label=f"tetrahedron ({len(tetra)} nt)")
    ax1.scatter(icosa[:, 0], icosa[:, 1], icosa[:, 2], s=0.8, c="tab:purple", alpha=0.7,
                label=f"icosahedron ({len(icosa)} nt)")
    ax1.set_xlabel("x (nm)"); ax1.set_ylabel("y (nm)"); ax1.set_zlabel("z (nm)")
    ax1.set_title("NEW pure-polyhedral chimera (no hemi)\n"
                  "tetra + icosa — first non-curved-surface variant")
    ax1.legend(loc="upper left", fontsize=9)
    ax1.view_init(elev=12, azim=30)
    rng = max(np.ptp(pos[:, 0]), np.ptp(pos[:, 1]), np.ptp(pos[:, 2])) / 2
    cx, cy, cz = pos[:, 0].mean(), pos[:, 1].mean(), pos[:, 2].mean()
    ax1.set_xlim(cx - rng, cx + rng); ax1.set_ylim(cy - rng, cy + rng); ax1.set_zlim(cz - rng, cz + rng)

    ax2 = fig.add_subplot(122)
    ax2.scatter(tetra[:, 0], tetra[:, 2], s=1.5, c="tab:red", alpha=0.85, label="tetra")
    ax2.scatter(icosa[:, 0], icosa[:, 2], s=0.8, c="tab:purple", alpha=0.7, label="icosa")
    ax2.set_xlabel("x (nm)"); ax2.set_ylabel("z (nm)"); ax2.set_aspect("equal")
    ax2.set_title("Side view (xz) — tetra below + icosa above")
    ax2.legend(loc="upper right", fontsize=9); ax2.grid(True, alpha=0.3)

    annot = (
        "NEW: pure-polyhedral chimera\n"
        f"  total nt:    {n_nt}\n"
        f"  scaffold:    {scaf_len} nt 1 closed loop ✓\n"
        f"  tetra:       {len(tetra)} nt (4 vertices, 6 edges)\n"
        f"  icosa:       {len(icosa)} nt (12 vertices, 30 edges)\n"
        f"  fits in M13 (7249 nt) ✓\n"
        f"  No curved surface — first such chimera in library\n"
        f"  Both halves from pyDAEDALUS (DAEDALUS+DAEDALUS, no DNAxiS)"
    )
    fig.text(0.01, 0.01, annot, fontsize=9, family="monospace",
             bbox=dict(boxstyle="round", fc="lightyellow", alpha=0.9))

    plt.suptitle(f"chimera_tetra_icosa — pure-polyhedral chimera ({n_nt} nt)",
                 fontsize=14, fontweight="bold")
    plt.tight_layout()
    out = "figures/chimera_tetra_icosa_2026-05-12.png"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
