#!/usr/bin/env python3
"""Side-by-side infographic for the repeatability/robustness study (like the A/B infographic).

Per shape: a row of the 5 REPEAT-trial renders and a row of the 5 PERMUTATION renders, side by
side, each captioned with the model's chosen radius + scaffold length. You can SEE repeatability
(identical renders = repeatable; varying = not) and robustness (do rephrasings match?).

Renders reuse collage_bunny.backbone on the actual generated designs in /tmp/study_gen/.
Reproducible: python scripts/study_infographic.py
"""
import os, sys, csv, glob
from concurrent.futures import ProcessPoolExecutor
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "scripts"); sys.path.insert(0, SCRIPTS)
GEN = "/tmp/study_gen"
CACHE = os.path.join(ROOT, "figures", "study_render_cache"); os.makedirs(CACHE, exist_ok=True)

PROMPTS = {
 "sphere_30":"Make a sphere with a diameter of 30 nm.", "sphere_45":"Make a sphere with a diameter of 45 nm.",
 "sphere_24":"Make a small sphere, 24 nm in diameter.", "ellipsoid_40":"Make an ellipsoid, roughly 40 by 20 by 20 nm.",
 "ellipsoid_50":"Make a prolate ellipsoid, about 50 nm long and 25 nm wide.", "capsule_40":"Make a capsule, about 40 nm long.",
 "capsule_60":"Make a capsule (rounded cylinder), roughly 60 nm long.", "cone_40":"Make a cone, about 40 nm tall.",
 "cone_25":"Make a small cone, ~25 nm tall.", "paraboloid_40":"Make a paraboloid dish, about 40 nm across."}
ORDER = ["sphere_30","sphere_45","paraboloid_40","cone_40","capsule_40","capsule_60","ellipsoid_50","ellipsoid_40","sphere_24","cone_25"]

# ---- load study rows for captions ----
rows = {}
with open(os.path.join(ROOT, "data", "ab_test", "study_results.csv")) as f:
    for r in csv.DictReader(f):
        rows[(r["shape_id"], r["mode"], int(r["trial"]))] = r

def _render_job(spec):
    d, out = spec
    if os.path.exists(out) and os.path.getsize(out) > 2500:
        return (out, "cached")
    try:
        sys.path.insert(0, SCRIPTS)
        from collage_bunny import backbone
        backbone(os.path.join(d, "chimera.top"), os.path.join(d, "chimera.oxdna"), out)
        return (out, "ok" if os.path.exists(out) and os.path.getsize(out) > 2500 else "empty")
    except Exception as e:
        return (out, "err:%s" % type(e).__name__)

# build render jobs for valid designs
jobs = []; cellpng = {}
for sid in ORDER:
    for mode in ("repeat", "permute"):
        for t in range(5):
            d = os.path.join(GEN, "%s_%s_%d" % (sid, mode, t))
            png = os.path.join(CACHE, "%s_%s_%d.png" % (sid, mode, t))
            cellpng[(sid, mode, t)] = None
            if os.path.exists(os.path.join(d, "chimera.top")) and os.path.getsize(os.path.join(d, "chimera.top")) > 100:
                jobs.append((d, png)); cellpng[(sid, mode, t)] = png

if "--assemble-only" not in sys.argv:
    print("rendering %d panels..." % len(jobs), flush=True)
    ok = 0
    with ProcessPoolExecutor(max_workers=8) as ex:
        for out, st in ex.map(_render_job, jobs):
            ok += st in ("ok", "cached")
    print("rendered/cached:", ok, "/", len(jobs))

# ---- assemble PDF ----
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.image as mpimg
from matplotlib.backends.backend_pdf import PdfPages
import textwrap

def cap(sid, mode, t):
    r = rows.get((sid, mode, t))
    if not r or r["ok"] not in ("True", "true", "1"):
        return "—", False
    rad = r.get("chosen_radius") or "?"; sc = r.get("scaffold_nt") or "?"
    return "R%s · %s nt" % (rad, sc), True

def imcell(ax, png, caption, valid, tint):
    ax.axis("off")
    if png and os.path.exists(png) and valid:
        try: ax.imshow(mpimg.imread(png))
        except Exception: ax.text(.5,.5,"—",ha="center",va="center",transform=ax.transAxes,color="#bbb")
    else:
        ax.text(.5,.55,"fail",ha="center",va="center",transform=ax.transAxes,color="#c0392b",fontsize=9,weight="bold")
    ax.set_title(caption, fontsize=6.8, pad=1.5, color=("#333" if valid else "#c0392b"))
    for sp in ax.spines.values(): sp.set_visible(True); sp.set_color(tint); sp.set_linewidth(1.3)
    ax.set_frame_on(True)

SHAPES_PER_PAGE = 3
pages = [ORDER[i:i+SHAPES_PER_PAGE] for i in range(0, len(ORDER), SHAPES_PER_PAGE)]
pdf_path = os.path.join(ROOT, "figures", "study_infographic_2026-07-07.pdf")
with PdfPages(pdf_path) as pdf:
    for pi, chunk in enumerate(pages):
        fig = plt.figure(figsize=(15, 10.5))
        # per shape: 1 title row spanning + 2 image rows (repeat, permute) x 6 cols (label + 5 renders)
        gs = fig.add_gridspec(len(chunk)*3, 6, height_ratios=sum([[0.32,1,1] for _ in chunk], []),
                              width_ratios=[1.5,1,1,1,1,1], hspace=0.42, wspace=0.08,
                              left=0.008, right=0.992, top=0.945, bottom=0.02)
        fig.suptitle("Repeatability + robustness — side-by-side renders   ·   5 repeat trials + 5 diction-permutations per shape\n"
                     "identical renders = repeatable · varying = model chose different params · red = failed   (page %d/%d)"
                     % (pi+1, len(pages)), fontsize=11, weight="bold", y=0.99)
        for si, sid in enumerate(chunk):
            base = si*3
            # title spanning the row
            tax = fig.add_subplot(gs[base, :]); tax.axis("off")
            win = ""  # verdict from CV
            rr = [rows.get((sid,'repeat',t)) for t in range(5)]
            ok_rep = sum(1 for r in rr if r and r["ok"] in ("True","true","1"))
            tax.text(0.005, 0.5, "%s   —   \"%s\"   (%d/5 trials valid)" % (sid, PROMPTS.get(sid,""), ok_rep),
                     fontsize=10, weight="bold", va="center", transform=tax.transAxes)
            for mi, mode in enumerate(("repeat","permute")):
                rax = fig.add_subplot(gs[base+1+mi, 0]); rax.axis("off")
                rax.text(0.95, 0.5, "REPEAT\n(5 trials)" if mode=="repeat" else "PERMUTE\n(5 phrasings)",
                         ha="right", va="center", fontsize=8.5, weight="bold",
                         color=("#0072B2" if mode=="repeat" else "#E69F00"), transform=rax.transAxes)
                for t in range(5):
                    ax = fig.add_subplot(gs[base+1+mi, 1+t])
                    c, valid = cap(sid, mode, t)
                    imcell(ax, cellpng.get((sid,mode,t)), c, valid,
                           tint=("#0072B2" if mode=="repeat" else "#E69F00"))
        pdf.savefig(fig, dpi=115); plt.close(fig)
        print("page %d/%d" % (pi+1, len(pages)), flush=True)
print("wrote", pdf_path)
