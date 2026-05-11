"""Backbone-bond-length distribution per chimera variant.

For each chimera in iterations/chimera_*/, walk every strand via prev/next
pointers and compute the Euclidean distance between consecutive nucleotides.
The canonical oxDNA backbone bond length is ~0.4 nm. Splice-bonds (where the
splicer welded two scaffolds) tend to be much longer (3–35 nm) and show as
right-tail outliers.

Outputs:
  figures/chimera_bond_lengths_2026-05-10.png  (overlaid histograms +
                                                 max-bond per variant bar chart)
  figures/chimera_bond_lengths.csv             (per-variant stats table)
"""

import csv
import os
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

OXDNA_NM = 0.8518
ITER = Path("experiments/chimera_v0/iterations")
FIG_DIR = Path("figures")


def load_top(p):
    with open(p) as f:
        h = f.readline().strip().split()
        rows = []
        for line in f:
            v = line.strip().split()
            if len(v) >= 4:
                rows.append([int(v[0]), v[1], int(v[2]), int(v[3])])
    return rows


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


def bond_lengths(rows, pos):
    seen = set()
    lengths = []
    for i, r in enumerate(rows):
        nxt = r[3]
        if nxt == -1:
            continue
        key = (min(i, nxt), max(i, nxt))
        if key in seen:
            continue
        seen.add(key)
        lengths.append(float(np.linalg.norm(pos[i] - pos[nxt])))
    return np.array(lengths)


def main():
    variants = sorted(d for d in ITER.iterdir()
                      if d.is_dir() and d.name.startswith("chimera_")
                      and (d / "chimera.top").exists())
    print(f"Computing bond-length distributions for {len(variants)} variants")

    stats = []
    distributions = {}
    for vd in variants:
        rows = load_top(vd / "chimera.top")
        pos = load_pos(vd / "chimera.conf")
        bl = bond_lengths(rows, pos)
        distributions[vd.name] = bl
        stats.append({
            "name": vd.name,
            "n_bonds": len(bl),
            "min_nm": round(float(bl.min()), 3),
            "median_nm": round(float(np.median(bl)), 3),
            "p99_nm": round(float(np.percentile(bl, 99)), 3),
            "max_nm": round(float(bl.max()), 3),
            "n_above_1nm": int(np.sum(bl > 1.0)),
        })
        print(f"  {vd.name:24s} n={len(bl):5d} med={np.median(bl):.3f} "
              f"p99={np.percentile(bl, 99):.3f} max={bl.max():.3f} nm")

    FIG_DIR.mkdir(exist_ok=True)
    csv_path = FIG_DIR / "chimera_bond_lengths.csv"
    with open(csv_path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(stats[0].keys()))
        w.writeheader()
        for s in stats:
            w.writerow(s)
    print(f"Wrote {csv_path}")

    # Plot: 2 panels
    # Panel 1: log-y histogram overlay (only "good" variants — not v5 broken)
    fig, axes = plt.subplots(2, 1, figsize=(15, 10))

    ax = axes[0]
    palette = {
        "chimera_spliced": ("tab:blue", "v1 R20+J34 full"),
        "chimera_v2_upper": ("tab:orange", "v2 R20 J34-upper-arc"),
        "chimera_v3_upper": ("tab:olive", "v3 R20 per-nt slice"),
        "chimera_v4_upper": ("tab:green", "v4 R20 pair-aware"),
        "chimera_3tier": ("tab:red", "3-tier hemi+J34_upper+tetra"),
        "chimera_tetra": ("tab:purple", "hemi+tetra"),
    }
    bins = np.geomspace(0.05, 50, 60)
    for vname, (color, label) in palette.items():
        if vname not in distributions:
            continue
        bl = distributions[vname]
        ax.hist(bl, bins=bins, color=color, alpha=0.4, label=f"{label} (n={len(bl)})", histtype="step", lw=1.5)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.axvline(0.4, color="black", linestyle=":", alpha=0.6, label="canonical oxDNA bond ≈0.4 nm")
    ax.axvline(1.0, color="red", linestyle="--", alpha=0.5, label="splice-bond cutoff (1 nm)")
    ax.set_xlabel("backbone bond length (nm)")
    ax.set_ylabel("count")
    ax.set_title("Backbone bond-length distributions (log-log)\n"
                 "right-tail outliers = splice bonds; tighter = better routing")
    ax.legend(fontsize=8, loc="upper right")
    ax.grid(alpha=0.3)

    # Panel 2: max-bond bar chart for ALL variants
    ax = axes[1]
    names = [s["name"] for s in stats]
    x = np.arange(len(stats))
    cols = []
    for n in names:
        if n.startswith("chimera_v5"):
            cols.append("tab:red")
        elif n.startswith("chimera_v4"):
            cols.append("tab:green")
        elif n.startswith("chimera_v3"):
            cols.append("tab:olive")
        elif n.startswith("chimera_v2"):
            cols.append("tab:orange")
        elif n.startswith("chimera_3tier"):
            cols.append("tab:purple")
        elif n.startswith("chimera_tetra"):
            cols.append("tab:cyan")
        else:
            cols.append("tab:blue")
    ax.bar(x, [s["max_nm"] for s in stats], color=cols)
    ax.axhline(1.0, color="black", linestyle=":", alpha=0.5, label="splice-bond cutoff 1 nm")
    ax.set_yscale("log")
    ax.set_xticks(x); ax.set_xticklabels(names, rotation=45, ha="right", fontsize=8)
    ax.set_ylabel("max bond length (nm) [log]")
    ax.set_title("Maximum backbone-bond length per chimera variant\n"
                 "(splice-bond outlier — lower is better routing)")
    ax.legend(fontsize=9)
    ax.grid(axis="y", alpha=0.3)

    plt.suptitle("Splicer quality: backbone-bond-length distributions across chimera variants",
                 fontsize=14, fontweight="bold")
    plt.tight_layout()
    out = FIG_DIR / "chimera_bond_lengths_2026-05-10.png"
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
