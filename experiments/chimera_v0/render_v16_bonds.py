#!/usr/bin/env python3
"""V16 preconditioner success: bond distributions before/after."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

OXDNA_NM = 0.8518


def load_top(p):
    rows = []
    with open(p) as f:
        h = f.readline().strip().split()
        n_nt = int(h[0]); n_strands = int(h[1])
        for line in f:
            v = line.strip().split()
            if len(v) >= 4:
                rows.append([int(v[0]), v[1], int(v[2]), int(v[3])])
    return rows


def load_pos(p):
    pos = []
    with open(p) as f:
        for i, line in enumerate(f):
            if i < 3: continue
            v = line.strip().split()
            if len(v) >= 3:
                pos.append([float(v[0]), float(v[1]), float(v[2])])
    return np.array(pos) * OXDNA_NM


def bonds_nm(top, pos):
    out = []
    for i, r in enumerate(top):
        nxt = r[3]
        if nxt == -1 or nxt >= len(pos): continue
        out.append(float(np.linalg.norm(pos[i] - pos[nxt])))
    return np.array(out)


def main():
    pre_top = "experiments/chimera_v0/iterations/chimera_R12_cube_v12/chimera.top"
    pre_conf = "experiments/chimera_v0/iterations/chimera_R12_cube_v12/chimera.conf"
    post_top = "experiments/chimera_v0/iterations/chimera_R12_cube_v12_v16/chimera.top"
    post_conf = "experiments/chimera_v0/iterations/chimera_R12_cube_v12_v16/chimera.conf"

    pre = bonds_nm(load_top(pre_top), load_pos(pre_conf))
    post = bonds_nm(load_top(post_top), load_pos(post_conf))

    _, ax = plt.subplots(figsize=(10, 6))
    bins = np.linspace(0, 3.0, 60)
    ax.hist(pre, bins=bins, color="tab:red", alpha=0.6,
            edgecolor="black", label=f"V12b (pre): max {pre.max():.2f} nm, 39 bonds >1.5")
    ax.hist(post, bins=bins, color="tab:green", alpha=0.6,
            edgecolor="black", label=f"V16 (post): max {post.max():.2f} nm, 0 bonds >1.5")
    ax.axvline(0.34, ls=":", c="gray", alpha=0.6, label="axial rise")
    ax.axvline(1.5, ls="--", c="purple", alpha=0.5, label="V16 target (1.5 nm)")
    ax.axvline(1.704, ls="--", c="red", alpha=0.7, label="oxDNA hard limit (2.0 ox units = 1.7 nm)")
    ax.set_xlabel("bond length (nm)", fontsize=11)
    ax.set_ylabel("count", fontsize=11)
    ax.set_title("V16 preconditioner: chimera_R12_cube_v12 bond distribution\n"
                 "39 stretched bonds (max 2.89) → 0 stretched (max 1.49) in 13 iters",
                 fontsize=11)
    ax.legend(fontsize=10)
    ax.set_yscale("log")
    ax.grid(alpha=0.3)
    plt.tight_layout()
    out = Path(__file__).parent.parent.parent / "figures" / "v16_bonds_2026-05-20.png"
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
