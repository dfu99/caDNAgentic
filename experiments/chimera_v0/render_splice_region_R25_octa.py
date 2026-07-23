"""Equator splicer iteration -- focused validation of chimera_R25_octa_v4.

Zooms into the equator splice region to show:
1. Where the v4 pair-aware splicer placed the anomalous (>1 nm) bonds
2. The xy distribution of the splice-stitch points
3. Bond length vs z-coordinate (which z-band has the worst stretches?)
4. The actual geometry of the worst 5 bonds (3D arrows)

This is a splicer-iteration: rather than re-run the splicer with new
parameters, this characterizes what the existing v4 produced so the
next splicer iteration can target specific failure modes.
"""

from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401

OXDNA_NM = 0.8518
N_HEMI = 6636  # R=25 hemi nt count


def load_top(p):
    with open(p) as f:
        f.readline()
        return [[int(v[0]), v[1], int(v[2]), int(v[3])]
                for v in (l.strip().split() for l in f) if len(v) >= 4]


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
    base = Path("experiments/chimera_v0/iterations/chimera_R25_octa_v4")
    rows = load_top(base / "chimera.top")
    pos = load_pos(base / "chimera.conf")

    # Compute all bonds (i, j, length) in nt-index order
    bonds = []
    for i, r in enumerate(rows):
        if r[3] != -1:
            j = r[3]
            d = float(np.linalg.norm(pos[i] - pos[j]))
            bonds.append((i, j, d))
    bonds_arr = np.array([[b[0], b[1], b[2]] for b in bonds])

    # Bond categorization: anomalous = > 1 nm
    is_hemi = lambda idx: idx < N_HEMI
    anom = bonds_arr[bonds_arr[:, 2] > 1.0]
    canon = bonds_arr[bonds_arr[:, 2] <= 1.0]

    # Bond classification by endpoint location
    def classify(b):
        i, j = int(b[0]), int(b[1])
        if is_hemi(i) and is_hemi(j):
            return "hemi-hemi"
        if not is_hemi(i) and not is_hemi(j):
            return "octa-octa"
        return "splice"  # bridges hemi-octa boundary

    classes = [classify(b) for b in anom]
    n_splice = sum(1 for c in classes if c == "splice")
    n_hemi_anom = sum(1 for c in classes if c == "hemi-hemi")
    n_octa_anom = sum(1 for c in classes if c == "octa-octa")

    fig = plt.figure(figsize=(18, 11))

    # Panel 1: 3D scatter of all positions + anomalous bonds shown as arrows
    ax1 = fig.add_subplot(231, projection="3d")
    ax1.scatter(pos[:N_HEMI, 0], pos[:N_HEMI, 1], pos[:N_HEMI, 2],
                s=0.4, c="tab:blue", alpha=0.4, label="hemi R=25")
    ax1.scatter(pos[N_HEMI:, 0], pos[N_HEMI:, 1], pos[N_HEMI:, 2],
                s=1.4, c="tab:olive", alpha=0.85, label="octa upper")
    # Plot anomalous bonds as red lines
    for b in anom:
        i, j = int(b[0]), int(b[1])
        ax1.plot([pos[i, 0], pos[j, 0]],
                 [pos[i, 1], pos[j, 1]],
                 [pos[i, 2], pos[j, 2]], color="red", lw=0.8, alpha=0.7)
    ax1.set_xlabel("x (nm)"); ax1.set_ylabel("y (nm)"); ax1.set_zlabel("z (nm)")
    ax1.set_title(f"Anomalous bonds (>1 nm): {len(anom)} total\n"
                  f"splice={n_splice}, hemi-hemi={n_hemi_anom}, octa-octa={n_octa_anom}")
    ax1.legend(loc="upper left", fontsize=8)
    ax1.view_init(elev=12, azim=30)

    # Panel 2: xy projection of splice bonds (top-down view of equator stitch)
    ax2 = fig.add_subplot(232)
    splice_b = anom[np.array(classes) == "splice"] if len(anom) > 0 else np.empty((0, 3))
    for b in splice_b:
        i, j = int(b[0]), int(b[1])
        ax2.plot([pos[i, 0], pos[j, 0]],
                 [pos[i, 1], pos[j, 1]], color="red", lw=1.0, alpha=0.7)
    ax2.scatter(pos[:N_HEMI, 0], pos[:N_HEMI, 1], s=0.3, c="tab:blue", alpha=0.3, label="hemi (top-down)")
    ax2.scatter(pos[N_HEMI:, 0], pos[N_HEMI:, 1], s=1.0, c="tab:olive", alpha=0.7, label="octa (top-down)")
    ax2.set_xlabel("x (nm)"); ax2.set_ylabel("y (nm)"); ax2.set_aspect("equal")
    ax2.set_title(f"Top-down (xy): splice bonds in red\n"
                  f"shows equator-stitch reach -- spread across full circumference")
    ax2.legend(loc="lower right", fontsize=8); ax2.grid(alpha=0.3)

    # Panel 3: bond length vs z-coordinate of bond midpoint
    ax3 = fig.add_subplot(233)
    z_mid = []
    for i, j, d in bonds:
        z_mid.append((pos[i, 2] + pos[j, 2]) / 2)
    z_mid = np.array(z_mid)
    bond_d = bonds_arr[:, 2]
    # Color points by category
    for category, color, label in [
        ("hemi-hemi", "tab:blue", "hemi-hemi"),
        ("octa-octa", "tab:olive", "octa-octa"),
        ("splice", "red", "splice")]:
        mask = np.array([classify(b) == category for b in bonds_arr])
        ax3.scatter(z_mid[mask], bond_d[mask], s=2, c=color, alpha=0.6, label=label)
    ax3.axhline(1.0, color="black", linestyle="--", alpha=0.5, label="anomalous threshold")
    ax3.axhline(0.4, color="grey", linestyle=":", alpha=0.5, label="canonical 0.4 nm")
    ax3.set_xlabel("bond midpoint z (nm)")
    ax3.set_ylabel("bond length (nm)")
    ax3.set_yscale("log")
    ax3.set_title("Bond length vs z (height-coord)\nsplice region clusters near z=0 (equator)")
    ax3.legend(fontsize=7); ax3.grid(alpha=0.3)

    # Panel 4: histogram of splice-bond lengths (zoomed)
    ax4 = fig.add_subplot(234)
    splice_lengths = splice_b[:, 2] if len(splice_b) > 0 else np.array([])
    if len(splice_lengths) > 0:
        ax4.hist(splice_lengths, bins=20, color="red", alpha=0.7, edgecolor="black")
        ax4.axvline(np.median(splice_lengths), color="black", linestyle="--",
                    label=f"median={np.median(splice_lengths):.2f} nm")
        ax4.axvline(splice_lengths.max(), color="darkred", linestyle="--",
                    label=f"max={splice_lengths.max():.2f} nm")
    ax4.set_xlabel("splice bond length (nm)")
    ax4.set_ylabel("count")
    ax4.set_title(f"Splice bonds only ({len(splice_lengths)} total)\n"
                  f"distribution of splice-stitch reaches")
    ax4.legend(fontsize=8); ax4.grid(alpha=0.3)

    # Panel 5: per-strand anomalous count (which strand has worst splices?)
    ax5 = fig.add_subplot(235)
    sids = [r[0] for r in rows]
    sid_anom = Counter()
    for b in anom:
        i = int(b[0])
        sid_anom[sids[i]] += 1
    sid_anom_sorted = sorted(sid_anom.items(), key=lambda x: -x[1])[:15]
    if sid_anom_sorted:
        sids_list, counts = zip(*sid_anom_sorted)
        ax5.bar(range(len(counts)), counts, color="tab:purple", alpha=0.85)
        ax5.set_xticks(range(len(counts)))
        ax5.set_xticklabels([f"sid {s}" for s in sids_list], rotation=45, fontsize=8)
        ax5.set_ylabel("anomalous bond count")
        ax5.set_title(f"Top-15 strands by anomalous-bond count\n"
                      f"sid {sids_list[0]} has {counts[0]} (most affected)")
    ax5.grid(axis="y", alpha=0.3)

    # Panel 6: top-5 worst bond geometry table + summary text
    ax6 = fig.add_subplot(236)
    ax6.axis("off")
    worst5 = sorted(bonds, key=lambda b: -b[2])[:8]
    text = f"chimera_R25_octa_v4 splicer iteration -- worst-bond audit:\n\n"
    text += f"  total bonds:       {len(bonds)}\n"
    text += f"  anomalous (>1nm):  {len(anom)} ({100*len(anom)/len(bonds):.1f}%)\n"
    text += f"  splice (hemi-octa):{n_splice}\n"
    text += f"  hemi-hemi anom:    {n_hemi_anom}\n"
    text += f"  octa-octa anom:    {n_octa_anom}\n\n"
    text += f"  Top-8 worst bonds (i, j, length):\n"
    for i, j, d in worst5:
        cat = classify([i, j, d])
        text += f"    {i:5d} -> {j:5d}  {d:7.2f} nm  ({cat})\n"
    text += f"\n  splice-bond median: {np.median(splice_lengths) if len(splice_lengths)>0 else float('nan'):.2f} nm\n"
    text += f"  splice-bond max:    {splice_lengths.max() if len(splice_lengths)>0 else float('nan'):.2f} nm\n"
    text += f"\n  Iteration target: shorten splice bonds via\n"
    text += f"  z-min sweep or alternate pair-matching."
    ax6.text(0.0, 0.95, text, fontsize=9, family="monospace", va="top",
             bbox=dict(boxstyle="round", fc="lightyellow", alpha=0.9))

    plt.suptitle("Equator splicer iteration -- chimera_R25_octa_v4 anomalous-bond audit\n"
                 "(v4 pair-aware splicer on R=25 hemi + octahedron upper)",
                 fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = Path("figures/splice_region_R25_octa_v4_2026-05-12.png")
    out.parent.mkdir(exist_ok=True)
    plt.savefig(out, dpi=130, bbox_inches="tight")
    print(f"Wrote {out}")

    # Print summary
    print(f"\nchimera_R25_octa_v4 splicer audit:")
    print(f"  bonds={len(bonds)} anomalous={len(anom)} ({100*len(anom)/len(bonds):.1f}%)")
    print(f"  splice={n_splice} hemi-anom={n_hemi_anom} octa-anom={n_octa_anom}")
    if len(splice_lengths) > 0:
        print(f"  splice-bond median={np.median(splice_lengths):.2f} nm, max={splice_lengths.max():.2f} nm")


if __name__ == "__main__":
    main()
