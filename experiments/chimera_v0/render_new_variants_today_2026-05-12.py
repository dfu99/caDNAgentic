"""Side-by-side comparison of the 4 NEW variants built today (2026-05-12).

Library grew 45 -> 49. The 4 NEW chimeras span the splicer-iteration
parameter space:

  R25_octa_v4    -- biggest hemi  + smallest poly  + v4 (max 11.14 nm)
  R18_dodeca_v4  -- small hemi    + biggest poly   + v4 (max 16.26 nm)
  R22_cube_v4    -- medium hemi   + small poly     + v4 (max 17.27 nm)
  dodeca_dodeca  -- pure-poly homo-symmetric        + v1 (max  6.90 nm)

This figure makes the diversity visible at a glance and shows the
per-variant 3D scatter beside its bond-length distribution.
"""

from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401

OXDNA_NM = 0.8518

VARIANTS = [
    # (dir, label, color, n_split, splitter_type)
    ("chimera_R25_octa_v4",   "R=25 + octa + v4",         "tab:olive",      6636, "hemi+poly"),
    ("chimera_R18_dodeca_v4", "R=18 + dodeca + v4",       "darkgoldenrod",  3570, "hemi+poly"),
    ("chimera_R22_cube_v4",   "R=22 + cube + v4",         "tab:brown",      5124, "hemi+poly"),
    ("chimera_dodeca_dodeca", "pure-poly dodeca+dodeca",  "goldenrod",      5580, "pure-poly"),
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


def bond_lengths(rows, pos):
    out = []
    for i, r in enumerate(rows):
        if r[3] != -1:
            out.append(float(np.linalg.norm(pos[i] - pos[r[3]])))
    return np.array(out)


def main():
    fig = plt.figure(figsize=(20, 10))
    base = Path("experiments/chimera_v0/iterations")

    for idx, (vname, label, color, n_split, splitter_type) in enumerate(VARIANTS):
        # Top row: 3D scatter of each variant
        ax3d = fig.add_subplot(2, 4, idx + 1, projection="3d")
        n_nt, n_strands, rows = read_top(base / vname / "chimera.top")
        pos = read_pos(base / vname / "chimera.conf")
        bl = bond_lengths(rows, pos)

        lower = pos[:n_split]
        upper = pos[n_split:]
        ax3d.scatter(lower[:, 0], lower[:, 1], lower[:, 2], s=0.3, c="tab:blue", alpha=0.4,
                     label="lower")
        ax3d.scatter(upper[:, 0], upper[:, 1], upper[:, 2], s=0.6, c=color, alpha=0.85,
                     label="upper")
        ax3d.set_title(f"{label}\n{n_nt} nt, max bond {bl.max():.2f} nm",
                       fontsize=9)
        ax3d.view_init(elev=12, azim=30)
        rng = max(np.ptp(pos[:, 0]), np.ptp(pos[:, 1]), np.ptp(pos[:, 2])) / 2
        cx, cy, cz = pos[:, 0].mean(), pos[:, 1].mean(), pos[:, 2].mean()
        ax3d.set_xlim(cx - rng, cx + rng); ax3d.set_ylim(cy - rng, cy + rng); ax3d.set_zlim(cz - rng, cz + rng)
        ax3d.legend(fontsize=7, loc="upper left")

        # Bottom row: bond-length histogram
        axh = fig.add_subplot(2, 4, idx + 5)
        axh.hist(bl, bins=60, range=(0, 18), color=color, alpha=0.85,
                 edgecolor="black", linewidth=0.3)
        axh.axvline(0.4, color="black", linestyle="--", alpha=0.5, label="canonical")
        axh.axvline(1.0, color="red", linestyle="--", alpha=0.5, label="anomalous")
        axh.set_yscale("log")
        axh.set_xlabel("bond length (nm)"); axh.set_ylabel("count")
        n_anom = int((bl > 1).sum())
        scaf_sid, scaf_len = Counter(r[0] for r in rows).most_common(1)[0]
        axh.set_title(f"{splitter_type} | scaf {scaf_len} nt | anom {n_anom}", fontsize=9)
        axh.legend(fontsize=7); axh.grid(alpha=0.3)

    plt.suptitle("4 NEW chimera variants built today (2026-05-12) — library 45 → 49\n"
                 "(top: 3D structure | bottom: backbone-bond-length distribution)",
                 fontsize=14, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/new_variants_today_2026-05-12.png")
    out.parent.mkdir(exist_ok=True)
    plt.savefig(out, dpi=120, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
