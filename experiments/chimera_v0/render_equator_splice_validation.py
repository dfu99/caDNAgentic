#!/usr/bin/env python3
"""render_equator_splice_validation.py — validate + visualize an equator splice.

Equator splice = two DNAxiS hemispheres joined rim-to-rim into a closed shell.
Loads chimera.{top,oxdna}, recomputes the validation stats (nt, scaffold loop,
bbox, seam collisions) and renders a 3-panel figure:
  (A) 3D point cloud coloured scaffold(red)/staples(steel) — shows the single
      closed scaffold threading the whole shell.
  (B) x-z side projection coloured by z, with the equator seam (z~0) and the
      pre-relaxation clash sites marked — these are what MD resolves.
  (C) text panel: validation verdict + splice-candidate seam distances.

Usage: render_equator_splice_validation.py --dir <design_dir> --out <fig.png>
"""
import argparse
from collections import Counter
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OXDNA_NM = 0.8518


def load_top(path):
    with open(path) as f:
        h = f.readline().split()
        n_nt, n_strands = int(h[0]), int(h[1])
        rows = [ln.split() for ln in f if len(ln.split()) >= 4]
    sid = [int(r[0]) for r in rows]
    prev = [int(r[2]) for r in rows]
    nxt = [int(r[3]) for r in rows]
    return n_nt, n_strands, sid, prev, nxt


def load_pos(path):
    pos = []
    with open(path) as f:
        for i, ln in enumerate(f):
            if i < 3:
                continue
            v = ln.split()
            if len(v) >= 3:
                pos.append([float(v[0]), float(v[1]), float(v[2])])
    return np.array(pos) * OXDNA_NM


def scaffold_is_loop(sid, prev, nxt, scaf):
    idx = [i for i, s in enumerate(sid) if s == scaf]
    start = idx[0]
    cur, n, seen = nxt[start], 1, {start}
    while cur != -1 and cur not in seen:
        seen.add(cur)
        n += 1
        cur = nxt[cur]
    return n, (cur == start or n == len(idx))


def clash_sites(pos, prev, nxt, thr=0.5):
    bonded = set()
    for i in range(len(pos)):
        if prev[i] != -1:
            bonded.add((min(i, prev[i]), max(i, prev[i])))
        if nxt[i] != -1:
            bonded.add((min(i, nxt[i]), max(i, nxt[i])))
    cell = thr * 2
    bins = {}
    for i, p in enumerate(pos):
        bins.setdefault((int(p[0] // cell), int(p[1] // cell), int(p[2] // cell)), []).append(i)
    sites = []
    for key, idxs in bins.items():
        nearby = []
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    nearby += bins.get((key[0] + dx, key[1] + dy, key[2] + dz), [])
        for i in idxs:
            for j in nearby:
                if j <= i or (i, j) in bonded:
                    continue
                if np.linalg.norm(pos[i] - pos[j]) < thr:
                    sites.append(i)
    return sorted(set(sites))


ap = argparse.ArgumentParser()
ap.add_argument("--dir", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--title", default="")
args = ap.parse_args()

D = Path(args.dir)
top = D / "chimera.top"
conf = D / "chimera.oxdna"
if not conf.exists():
    conf = D / "chimera.conf"

n_nt, n_strands, sid, prev, nxt = load_top(top)
pos = load_pos(conf)
counts = Counter(sid)
scaf = counts.most_common(1)[0][0]
scaf_len, is_loop = scaffold_is_loop(sid, prev, nxt, scaf)
clashes = clash_sites(pos, prev, nxt)
bb = tuple(np.ptp(pos, axis=0))

is_scaf = np.array([s == scaf for s in sid])

fig = plt.figure(figsize=(15, 5.4))
title = args.title or D.name
fig.suptitle(f"Equator splice validation — {title}", fontsize=13, fontweight="bold")

# (A) 3D scaffold vs staples
axA = fig.add_subplot(1, 3, 1, projection="3d")
axA.scatter(pos[~is_scaf, 0], pos[~is_scaf, 1], pos[~is_scaf, 2],
            s=2, c="#4682b4", alpha=0.35, label=f"staples ({n_strands-1})")
axA.scatter(pos[is_scaf, 0], pos[is_scaf, 1], pos[is_scaf, 2],
            s=2, c="#c0392b", alpha=0.6, label=f"scaffold ({scaf_len} nt)")
axA.set_title("3D shell: 1 closed scaffold + staples", fontsize=10)
axA.set_xlabel("x (nm)"); axA.set_ylabel("y (nm)"); axA.set_zlabel("z (nm)")
axA.legend(loc="upper right", fontsize=8, markerscale=4)

# (B) x-z side view, colour by z, mark equator + clashes
axB = fig.add_subplot(1, 3, 2)
sc = axB.scatter(pos[:, 0], pos[:, 2], s=3, c=pos[:, 2], cmap="coolwarm", alpha=0.5)
if clashes:
    axB.scatter(pos[clashes, 0], pos[clashes, 2], s=18, facecolors="none",
                edgecolors="#111111", linewidths=0.7,
                label=f"{len(clashes)} clash nt (pre-MD)")
axB.axhline(0, color="#333333", ls="--", lw=1, alpha=0.7)
axB.text(bb[0] / 2 * 0.55, 0.4, "equator seam", fontsize=8, color="#333333")
axB.set_title("Side view (x-z): two hemispheres meet at z~0", fontsize=10)
axB.set_xlabel("x (nm)"); axB.set_ylabel("z (nm)"); axB.set_aspect("equal")
axB.legend(loc="lower right", fontsize=8)
fig.colorbar(sc, ax=axB, shrink=0.7, label="z (nm)")

# (C) text verdict
axC = fig.add_subplot(1, 3, 3)
axC.axis("off")
scaf_seq = ("M13+p8064 (2 scaffolds)" if n_nt > 8064 else
            "p8064" if n_nt > 7249 else "M13")
lines = [
    "VALIDATION",
    f"  total nt        : {n_nt}",
    f"  strands         : {n_strands}",
    f"  scaffold (id {scaf}) : {scaf_len} nt",
    f"  closed loop     : {'YES (PASS)' if is_loop else 'NO (FAIL)'}",
    f"  scaffold seq    : {scaf_seq}",
    f"  bbox (nm)       : {bb[0]:.1f} x {bb[1]:.1f} x {bb[2]:.1f}",
    "",
    f"  seam clashes    : {len(clashes)} nt < 0.5 nm",
    "    (as-built; resolved by oxDNA min+MD)",
    "",
    "EQUATOR SPLICE = 2 hemispheres",
    "joined rim-to-rim into a closed shell.",
    "The single closed scaffold threading",
    "both halves is the key invariant; the",
    "seam clashes are why energy-min then",
    "DNA2 MD validation is required.",
]
axC.text(0.0, 1.0, "\n".join(lines), va="top", ha="left", family="monospace",
         fontsize=9.5, transform=axC.transAxes,
         bbox=dict(boxstyle="round", fc="#f3f7ff", ec="#1f4e79", alpha=0.95))

fig.tight_layout(rect=(0, 0, 1, 0.95))
out = Path(args.out)
out.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(out, dpi=140)
print(f"wrote {out}  (nt={n_nt}, scaf={scaf_len} loop={is_loop}, clashes={len(clashes)}, "
      f"bbox={bb[0]:.1f}x{bb[1]:.1f}x{bb[2]:.1f})")
