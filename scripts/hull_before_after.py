#!/usr/bin/env python3
"""Before/after the --full build fix, measured the PI's way: project each design to a 2D side
view, convex-hull it, and compute shape-IoU against the target silhouette. Bar chart of IoU
before (half-dome build) vs after (full build), plus the silhouettes per shape.
Run AFTER generating /tmp/fidelity_full/*.  Writes figures/hull_before_after_<date>.png.
"""
import os, sys, datetime, numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hull_fidelity import shape_metrics, SHAPES
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODAY = datetime.date.today().isoformat()
BEFORE, AFTER = "/tmp/fidelity_ref", "/tmp/fidelity_full"

def safe(root, s):
    tag = os.path.basename(root.rstrip("/")).replace("fidelity_", "")
    try:
        n, iou, sym, poly, tgt = shape_metrics(root, s, tag=tag)
        return iou, poly, tgt
    except Exception as e:
        print("  (%s %s: %s)" % (root, s, type(e).__name__)); return None, None, None

rows = []
print("shape       IoU_before  IoU_after")
for s in SHAPES:
    ib, pb, tp = safe(BEFORE, s)
    ia, pa, tpa = safe(AFTER, s)
    tp = tp if tp is not None else tpa
    rows.append((s, ib, ia, pb, pa, tp))
    print("%-10s  %8s   %8s" % (s, "%.2f" % ib if ib else "-", "%.2f" % ia if ia else "-"))

fig = plt.figure(figsize=(15, 8))
gs = fig.add_gridspec(4, len(SHAPES), height_ratios=[1.5, 1, 1, 1], hspace=0.3, wspace=0.12)
axb = fig.add_subplot(gs[0, :])
x = np.arange(len(SHAPES)); w = 0.38
before = [r[1] or 0 for r in rows]; after = [r[2] or 0 for r in rows]
axb.bar(x - w/2, before, w, label="BEFORE — half-dome build", color="#c0392b")
axb.bar(x + w/2, after, w, label="AFTER — full build (this fix)", color="#1e8449")
axb.axhline(0.72, ls="--", color="#555", lw=1)
axb.text(len(SHAPES)-0.5, 0.74, "OK threshold", fontsize=8, color="#555", ha="right")
for i, (b, a) in enumerate(zip(before, after)):
    if b: axb.text(i - w/2, b + 0.02, "%.2f" % b, ha="center", fontsize=8, color="#c0392b", weight="bold")
    if a: axb.text(i + w/2, a + 0.02, "%.2f" % a, ha="center", fontsize=8, color="#1e8449", weight="bold")
axb.set_xticks(x); axb.set_xticklabels(SHAPES, fontsize=10); axb.set_ylim(0, 1.32)
axb.set_ylabel("shape-IoU vs target\n(1 = perfect silhouette match)")
axb.legend(loc="upper center", fontsize=10, ncol=2, framealpha=1.0)
axb.set_title("Convex-hull shape fidelity (PI's method) — before vs after the full-build fix",
              fontsize=13, weight="bold")

def draw(ax, poly, col, ylab=None, title=None):
    if title: ax.set_title(title, fontsize=10, weight="bold")
    if ylab: ax.set_ylabel(ylab, fontsize=9, weight="bold")
    ax.set_xticks([]); ax.set_yticks([])
    if poly is None:
        ax.text(.5, .5, "n/a", ha="center", va="center", transform=ax.transAxes, color="#bbb"); return
    pc = np.vstack([poly, poly[:1]])
    ax.fill(pc[:, 0], pc[:, 1], color=col, alpha=0.25); ax.plot(pc[:, 0], pc[:, 1], color=col, lw=1.6)
    ax.set_aspect("equal")

labels = ["BEFORE (design)", "AFTER (design)", "TARGET"]
cols = ["#c0392b", "#1e8449", "#12335c"]
for ci, (s, ib, ia, pb, pa, tp) in enumerate(rows):
    polys = [pb, pa, tp]
    for ri in range(3):
        ax = fig.add_subplot(gs[ri + 1, ci])
        draw(ax, polys[ri], cols[ri], ylab=labels[ri] if ci == 0 else None, title=s if ri == 0 else None)
fig.suptitle("", y=0)
out = os.path.join(ROOT, "figures", "hull_before_after_%s.png" % TODAY)
fig.savefig(out, dpi=140, bbox_inches="tight"); print("wrote", out)
