#!/usr/bin/env python3
"""AFK62-T5: characterize the equator SEAM of a hemi+dome chimera.

The hemi+hemi splice shed ~30% of staples at the equator seam under MD. Before
trusting (or reinforcing) a hemi+dome splice we need to know WHERE the seam
stress is. This script:

  1. Identifies the scaffold (longest strand) and the equator plane (z = seam_z).
  2. Classifies every STAPLE strand:
       - "seam-spanning"  : has nt on both sides of the equator (min z < seam < max z)
       - "hemisphere-only": entirely below seam
       - "dome-only"      : entirely above seam
  3. Finds all non-bonded clashes (< thresh nm, like verify_chimera) and locates
     them in z — clashes concentrate at the seam if the splice is stressed there.
  4. Renders: (a) clash-z histogram vs the seam plane, (b) per-staple z-span bars
     (seam-spanning highlighted), (c) 3D view with seam-spanning staples in red.

Usage:
  python seam_analysis.py --top T.top --conf C.oxdna --out fig.png \
      [--seam-z 0.0] [--thresh 0.5] [--json out.json]
"""
import argparse
import json
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.spatial import KDTree
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

OXDNA_NM = 0.8518


def load(top_path, conf_path):
    rows = []
    with open(top_path) as f:
        h = f.readline().split()
        n_nt, n_strands = int(h[0]), int(h[1])
        for line in f:
            v = line.split()
            if len(v) >= 4:
                rows.append((int(v[0]), int(v[2]), int(v[3])))  # sid, prev, next
    pos = []
    with open(conf_path) as f:
        for i, line in enumerate(f):
            if i < 3:
                continue
            v = line.split()
            if len(v) >= 3:
                pos.append([float(v[0]), float(v[1]), float(v[2])])
    pos = np.array(pos) * OXDNA_NM
    return n_nt, n_strands, rows, pos


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--top", required=True)
    ap.add_argument("--conf", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--seam-z", type=float, default=0.0)
    ap.add_argument("--thresh", type=float, default=0.5)
    ap.add_argument("--json", default="")
    ap.add_argument("--disassoc", default="",
                    help="optional md_pi/disassoc.json — overlays which staples shed under MD")
    args = ap.parse_args()

    shed = set()
    if args.disassoc and Path(args.disassoc).exists():
        dd = json.loads(Path(args.disassoc).read_text())
        shed = {int(k) for k, v in dd.get("final", {}).get("per_staple", {}).items()
                if v.get("disassociated")}

    _n_nt, _n_strands, rows, pos = load(args.top, args.conf)
    n = min(len(rows), len(pos))
    rows, pos = rows[:n], pos[:n]
    sids = np.array([r[0] for r in rows])
    # center xy + shift z so the splice plane sits at user seam_z (positions are
    # already absolute from the conf; we only recenter xy for the 3D view)
    pos[:, 0] -= pos[:, 0].mean()
    pos[:, 1] -= pos[:, 1].mean()
    seam = args.seam_z

    scaf_id = Counter(sids).most_common(1)[0][0]

    # per-staple z-span classification
    staple_ids = [s for s in np.unique(sids) if s != scaf_id]
    span = {}     # sid -> (zmin, zmax, nt)
    cls = {}      # sid -> class
    for s in staple_ids:
        z = pos[sids == s, 2]
        span[s] = (float(z.min()), float(z.max()), int(z.size))
        if z.min() < seam < z.max():
            cls[s] = "seam"
        elif z.max() <= seam:
            cls[s] = "hemi"
        else:
            cls[s] = "dome"
    n_seam = sum(v == "seam" for v in cls.values())
    n_hemi = sum(v == "hemi" for v in cls.values())
    n_dome = sum(v == "dome" for v in cls.values())

    # non-bonded clashes < thresh (exclude backbone neighbors prev/next)
    bonded = set()
    for i, (_sid, prev, nxt) in enumerate(rows):
        if prev >= 0:
            bonded.add((min(i, prev), max(i, prev)))
        if nxt >= 0:
            bonded.add((min(i, nxt), max(i, nxt)))
    tree = KDTree(pos)
    pairs = tree.query_pairs(args.thresh)
    clashes = [(i, j) for (i, j) in pairs if (i, j) not in bonded]
    clash_z = np.array([0.5 * (pos[i, 2] + pos[j, 2]) for i, j in clashes]) \
        if clashes else np.array([])
    # fraction of clashes within 3 nm of the seam
    near_seam = int(np.sum(np.abs(clash_z - seam) < 3.0)) if clash_z.size else 0
    frac_near = near_seam / len(clashes) if clashes else 0.0

    print(f"scaffold strand {scaf_id}; {len(staple_ids)} staples")
    print(f"  seam-spanning : {n_seam}")
    print(f"  hemisphere-only: {n_hemi}")
    print(f"  dome-only     : {n_dome}")
    print(f"clashes <{args.thresh}nm: {len(clashes)}; "
          f"{near_seam} ({100*frac_near:.0f}%) within 3 nm of seam z={seam}")

    # ---- figure ----
    fig = plt.figure(figsize=(15, 5))
    seam_shed = len([s for s in staple_ids if cls[s] == "seam" and int(s) in shed])
    md_line = (f"  |  MD: {len(shed)}/{len(staple_ids)} staples shed, "
               f"{seam_shed}/{n_seam} seam staples shed") if shed else ""
    fig.suptitle(f"Equator seam analysis — {Path(args.conf).parent.name}\n"
                 f"{n_seam} seam-spanning staples; {len(clashes)} clashes "
                 f"({100*frac_near:.0f}% within 3 nm of seam){md_line}", fontsize=11)

    # (a) clash-z histogram
    ax1 = fig.add_subplot(131)
    if clash_z.size:
        ax1.hist(clash_z, bins=40, color="#cc3333", alpha=0.8)
    ax1.axvline(seam, color="blue", ls="--", lw=1.5, label=f"seam z={seam}")
    ax1.set_xlabel("clash z-position (nm)", fontsize=9)
    ax1.set_ylabel("# clashes", fontsize=9)
    ax1.set_title(f"clash z-distribution (n={len(clashes)})", fontsize=10)
    ax1.legend(fontsize=8)

    # (b) per-staple z-span bars
    ax2 = fig.add_subplot(132)
    order = sorted(staple_ids, key=lambda s: 0.5 * (span[s][0] + span[s][1]))
    colors = {"seam": "#cc3333", "hemi": "#1f77b4", "dome": "#ff7f0e"}
    for k, s in enumerate(order):
        z0, z1, _ = span[s]
        ax2.plot([k, k], [z0, z1], color=colors[cls[s]], lw=2)
        if int(s) in shed:   # MD overlay: mark staples that disassociated
            ax2.plot(k, z1 + 1.0, marker="x", color="black", ms=5, mew=1.5)
    ax2.axhline(seam, color="black", ls="--", lw=1, alpha=0.6)
    ax2.set_xlabel("staple (sorted by mid-z)", fontsize=9)
    ax2.set_ylabel("z-span (nm)", fontsize=9)
    ttl = "per-staple z-span (red = seam-spanning"
    ttl += f"; x = shed in MD)" if shed else ")"
    ax2.set_title(ttl, fontsize=10)
    handles = [Line2D([0], [0], color=c, lw=3, label=l)
               for l, c in colors.items()]
    ax2.legend(handles=handles, fontsize=8)

    # (c) 3D with seam staples highlighted
    ax3 = fig.add_subplot(133, projection="3d")
    is_scaf = sids == scaf_id
    ax3.scatter(pos[is_scaf, 0], pos[is_scaf, 1], pos[is_scaf, 2],
                s=1.5, c="#cccccc", alpha=0.35, label="scaffold")
    seam_mask = np.array([cls.get(s) == "seam" for s in sids])
    other_stap = (~is_scaf) & (~seam_mask)
    ax3.scatter(pos[other_stap, 0], pos[other_stap, 1], pos[other_stap, 2],
                s=1.5, c="#88bb88", alpha=0.3, label="non-seam staples")
    ax3.scatter(pos[seam_mask, 0], pos[seam_mask, 1], pos[seam_mask, 2],
                s=4, c="#cc3333", alpha=0.85, label="seam-spanning staples")
    ax3.set_title("seam-spanning staples (red)", fontsize=10)
    ax3.legend(fontsize=7, markerscale=2, loc="upper right")
    ax3.view_init(elev=8, azim=35)

    fig.tight_layout(rect=(0, 0, 1, 0.92))
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.out, dpi=150)
    print(f"figure -> {args.out}")

    if args.json:
        Path(args.json).write_text(json.dumps({
            "scaffold_id": int(scaf_id), "n_staples": len(staple_ids),
            "seam_spanning": n_seam, "hemi_only": n_hemi, "dome_only": n_dome,
            "n_clashes": len(clashes), "clashes_near_seam": near_seam,
            "frac_clashes_near_seam": round(frac_near, 3),
            "seam_z": seam, "thresh_nm": args.thresh,
            "seam_staple_ids": [int(s) for s in staple_ids if cls[s] == "seam"],
        }, indent=2))
        print(f"json -> {args.json}")


if __name__ == "__main__":
    main()
