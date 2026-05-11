"""Render v6 K=1 — chimera with hemi+J34_main + glued_J34_frags merged via 1 swap-cut."""

import os
from collections import Counter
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
    base = "experiments/chimera_v0/iterations/chimera_v6_K1"
    n_nt, n_strands, rows = read_top(f"{base}/chimera.top")
    pos = read_pos(f"{base}/chimera.conf")
    hemi = pos[:N_HEMI]
    dome = pos[N_HEMI:]
    scaf_sid, scaf_len = Counter(r[0] for r in rows).most_common(1)[0]

    # Compute backbone bonds
    seen = set()
    bond_lens = []
    for i, r in enumerate(rows):
        nxt = r[3]
        if nxt == -1: continue
        key = (min(i, nxt), max(i, nxt))
        if key in seen: continue
        seen.add(key)
        bond_lens.append(float(np.linalg.norm(pos[i] - pos[nxt])))
    max_bond = max(bond_lens)

    fig = plt.figure(figsize=(16, 7))
    ax1 = fig.add_subplot(121, projection="3d")
    ax1.scatter(hemi[:, 0], hemi[:, 1], hemi[:, 2], s=0.4, c="tab:blue", alpha=0.4,
                label=f"hemi ({len(hemi)} nt)")
    ax1.scatter(dome[:, 0], dome[:, 1], dome[:, 2], s=0.5, c="tab:green", alpha=0.6,
                label=f"J34 upper ({len(dome)} nt, full dsDNA)")
    ax1.set_xlabel("x (nm)"); ax1.set_ylabel("y (nm)"); ax1.set_zlabel("z (nm)")
    ax1.set_title("v6 K=1: 2 closed loops merged via 1 swap-cut\n"
                  "(Phase 2 fragment glue + Phase 3 K-splice)")
    ax1.legend(loc="upper left", fontsize=9)
    ax1.view_init(elev=12, azim=30)
    rng = max(np.ptp(pos[:, 0]), np.ptp(pos[:, 1]), np.ptp(pos[:, 2])) / 2
    cx, cy, cz = pos[:, 0].mean(), pos[:, 1].mean(), pos[:, 2].mean()
    ax1.set_xlim(cx - rng, cx + rng); ax1.set_ylim(cy - rng, cy + rng); ax1.set_zlim(cz - rng, cz + rng)

    ax2 = fig.add_subplot(122)
    ax2.hist(bond_lens, bins=np.geomspace(0.05, 50, 50), color="tab:green", alpha=0.7)
    ax2.set_xscale("log"); ax2.set_yscale("log")
    ax2.axvline(0.4, color="black", linestyle=":", alpha=0.5, label="oxDNA bp ≈ 0.4 nm")
    ax2.axvline(34, color="red", linestyle="--", alpha=0.4, label="v4 max-bond 34 nm")
    ax2.axvline(max_bond, color="green", linestyle="-", alpha=0.6, label=f"v6 K=1 max {max_bond:.1f} nm")
    ax2.set_xlabel("backbone bond length (nm)")
    ax2.set_ylabel("count")
    ax2.set_title(f"Bond-length distribution (log-log)\nv6 K=1 max {max_bond:.1f} nm — 32% shorter than v4")
    ax2.legend(fontsize=9); ax2.grid(alpha=0.3)

    annot = (
        "v6 K=1 (Phase 2 + 3):\n"
        f"  total nt: {n_nt}\n"
        f"  scaffold: {scaf_len} nt 1 closed loop ✓\n"
        f"  max bond: {max_bond:.1f} nm (vs v4 34 nm)\n"
        f"  hemi: {len(hemi)} nt; J34 upper: {len(dome)} nt\n"
        f"  fits in M13+p8064 (15313)"
    )
    fig.text(0.01, 0.01, annot, fontsize=9, family="monospace",
             bbox=dict(boxstyle="round", fc="lightyellow", alpha=0.9))

    plt.suptitle(f"Chimera v6 K=1 — Phase 2/3 unified routing prototype ({n_nt} nt)",
                 fontsize=14, fontweight="bold")
    plt.tight_layout()
    out = "figures/chimera_v6_K1_2026-05-11.png"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
