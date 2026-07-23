"""Infer staple base-pair partners from 3D positions, assign WC complements.

The scaffold has a real M13 wrap (assign_m13_to_chimera.py). Staples still
carry placeholder bases. To make the chimera fully simulatable we need each
staple nt's base to be the Watson-Crick complement of its scaffold partner.

oxDNA topology stores only backbone neighbors, not base pairs. We infer pairs
geometrically: for each staple nt, find the nearest scaffold nt within
~0.4–0.7 nm (the canonical oxDNA paired-base COM distance is ~0.4 nm) that
is NOT a backbone neighbor. Assign WC complement.

Inputs:
  experiments/chimera_v0/iterations/chimera_spliced/chimera_M13.top
  experiments/chimera_v0/iterations/chimera_spliced/chimera.conf

Outputs:
  experiments/chimera_v0/iterations/chimera_spliced/chimera_full_seq.top
  figures/chimera_full_seq_2026-05-10.png  (base composition + pair-distance histogram)
"""

import os
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

OXDNA_NM = 0.8518
WC = {"A": "T", "T": "A", "G": "C", "C": "G", "N": "N"}
PAIR_MIN_NM = 0.20
PAIR_MAX_NM = 1.20

import os as _os
CHIMERA_DIR = Path(_os.environ.get("CHIM_DIR", "experiments/chimera_v0/iterations/chimera_spliced"))
IN_TOP = CHIMERA_DIR / "chimera_M13.top"
IN_CONF = CHIMERA_DIR / "chimera.conf"
OUT_TOP = CHIMERA_DIR / "chimera_full_seq.top"


def load_top(p):
    with open(p) as f:
        h = f.readline().strip().split()
        n_nt, n_strands = int(h[0]), int(h[1])
        rows = []
        for line in f:
            v = line.strip().split()
            if len(v) >= 4:
                rows.append([int(v[0]), v[1], int(v[2]), int(v[3])])
    return n_nt, n_strands, rows


def load_pos(p):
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
    n_nt, n_strands, rows = load_top(IN_TOP)
    pos = load_pos(IN_CONF)
    assert len(pos) == n_nt
    print(f"chimera: {n_nt} nt, {n_strands} strands")

    scaf_sid = Counter(r[0] for r in rows).most_common(1)[0][0]
    scaf_idx_set = {i for i, r in enumerate(rows) if r[0] == scaf_sid}
    scaf_idx = sorted(scaf_idx_set)
    staple_idx = [i for i in range(n_nt) if i not in scaf_idx_set]
    print(f"scaffold sid={scaf_sid}, {len(scaf_idx)} nt; staples {len(staple_idx)} nt")

    # Spatial bin for scaffold nt to speed up NN search
    scaf_pos = pos[scaf_idx]
    cell = PAIR_MAX_NM
    bins: dict[tuple[int, int, int], list[int]] = {}
    for k, p in enumerate(scaf_pos):
        key = (int(p[0] // cell), int(p[1] // cell), int(p[2] // cell))
        bins.setdefault(key, []).append(scaf_idx[k])

    pair_dists = []
    n_paired = 0
    n_unpaired = 0
    pair_partner = {}  # staple_idx -> scaffold_idx
    for i in staple_idx:
        p = pos[i]
        key = (int(p[0] // cell), int(p[1] // cell), int(p[2] // cell))
        candidates = []
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    nb = (key[0]+dx, key[1]+dy, key[2]+dz)
                    if nb in bins:
                        candidates.extend(bins[nb])
        # filter out backbone neighbors of i (shouldn't be scaffold anyway, but safe)
        b_neighbors = {rows[i][2], rows[i][3]}
        best, bd = -1, 1e9
        for j in candidates:
            if j in b_neighbors:
                continue
            d = float(np.linalg.norm(pos[i] - pos[j]))
            if PAIR_MIN_NM <= d < bd:
                bd = d
                best = j
        if best != -1 and bd <= PAIR_MAX_NM:
            pair_partner[i] = best
            pair_dists.append(bd)
            n_paired += 1
        else:
            n_unpaired += 1

    print(f"paired staples: {n_paired} / {len(staple_idx)} ({100*n_paired/len(staple_idx):.1f}%)")
    print(f"unpaired:       {n_unpaired}")
    if pair_dists:
        pd = np.array(pair_dists)
        print(f"pair distance: min={pd.min():.3f} median={np.median(pd):.3f} max={pd.max():.3f} nm")

    # Assign WC complement
    new_rows = [list(r) for r in rows]
    for i, j in pair_partner.items():
        scaf_base = rows[j][1]
        new_rows[i][1] = WC.get(scaf_base, "N")
    # Keep unpaired as is (placeholder)

    with open(OUT_TOP, "w") as f:
        f.write(f"{n_nt} {n_strands}\n")
        for sid, base, prev, nxt in new_rows:
            f.write(f"{sid} {base} {prev} {nxt}\n")
    print(f"Wrote {OUT_TOP}")

    # Compare base compositions
    old_staple_bases = Counter(rows[i][1] for i in staple_idx)
    new_staple_bases = Counter(new_rows[i][1] for i in staple_idx)
    print(f"OLD staple bases: {dict(old_staple_bases)}")
    print(f"NEW staple bases: {dict(new_staple_bases)}")
    scaf_bases = Counter(rows[j][1] for j in scaf_idx)
    print(f"scaffold bases:   {dict(scaf_bases)}")

    # Render
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    ax = axes[0]
    bases = ["A", "T", "G", "C"]
    x = np.arange(len(bases))
    ax.bar(x - 0.2, [old_staple_bases.get(b, 0) for b in bases], 0.2,
           label="OLD staples", color="lightgray")
    ax.bar(x, [new_staple_bases.get(b, 0) for b in bases], 0.2,
           label=f"NEW staples (WC of M13)", color="tab:green")
    ax.bar(x + 0.2, [scaf_bases.get(b, 0) for b in bases], 0.2,
           label="scaffold (M13)", color="tab:blue")
    ax.set_xticks(x); ax.set_xticklabels(bases)
    ax.set_ylabel("count")
    ax.set_title("Staple base composition before/after WC assignment")
    ax.legend(fontsize=9)
    ax.grid(axis="y", alpha=0.3)

    ax = axes[1]
    if pair_dists:
        ax.hist(pair_dists, bins=40, color="tab:purple", alpha=0.7)
        ax.axvline(0.4, color="red", linestyle="--", alpha=0.5, label="canonical oxDNA bp dist (~0.4 nm)")
        ax.set_xlabel("staple-to-scaffold COM distance (nm)")
        ax.set_ylabel("count")
        ax.set_title(f"Inferred pair distance distribution ({n_paired} pairs)")
        ax.legend(fontsize=9)
        ax.grid(alpha=0.3)

    plt.suptitle(f"Chimera v1 R20+J34 staple sequences from M13 complement\n"
                 f"{n_paired}/{len(staple_idx)} staples paired ({100*n_paired/len(staple_idx):.1f}%)",
                 fontsize=13, fontweight="bold")
    plt.tight_layout()
    out_fig = Path("figures/chimera_full_seq_2026-05-10.png")
    out_fig.parent.mkdir(exist_ok=True)
    plt.savefig(out_fig, dpi=130, bbox_inches="tight")
    print(f"Wrote {out_fig}")


if __name__ == "__main__":
    main()
