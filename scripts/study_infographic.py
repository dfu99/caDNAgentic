#!/usr/bin/env python3
"""Side-by-side infographic for the repeatability/robustness study (like the A/B infographic).

Per shape, two rows of renders of the ACTUAL generated structures:
  REPEAT  — the 5 identical-prompt trials
  PERMUTE — the 5 diction-permutations (the reworded prompt is printed above each cell)
Every cell is captioned with the radius the model chose, the scaffold length, AND the
per-trial token cost (output tokens + Opus-equivalent $). You can SEE repeatability
(identical renders = repeatable), robustness, and what each trial cost.

Renders reuse collage_bunny.backbone on /tmp/study_gen/. Reproducible:
  python scripts/study_infographic.py [--assemble-only]
"""
import os, sys, csv, glob, textwrap
from concurrent.futures import ProcessPoolExecutor
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "scripts"); sys.path.insert(0, SCRIPTS)
sys.path.insert(0, ROOT)
from caddna_harness import permute
GEN = "/tmp/study_gen"
CACHE = os.path.join(ROOT, "figures", "study_render_cache"); os.makedirs(CACHE, exist_ok=True)

PROMPTS = {
 "sphere_30":"Make a sphere with a diameter of 30 nm.", "sphere_45":"Make a sphere with a diameter of 45 nm.",
 "sphere_24":"Make a small sphere, 24 nm in diameter.", "ellipsoid_40":"Make an ellipsoid, roughly 40 by 20 by 20 nm.",
 "ellipsoid_50":"Make a prolate ellipsoid, about 50 nm long and 25 nm wide.", "capsule_40":"Make a capsule, about 40 nm long.",
 "capsule_60":"Make a capsule (rounded cylinder), roughly 60 nm long.", "cone_40":"Make a cone, about 40 nm tall.",
 "cone_25":"Make a small cone, ~25 nm tall.", "paraboloid_40":"Make a paraboloid dish, about 40 nm across."}
ORDER = ["sphere_30","sphere_45","paraboloid_40","cone_40","capsule_40","capsule_60","ellipsoid_50","ellipsoid_40","sphere_24","cone_25"]
# deterministic diction-permutations (same order the study used: permute trial k = PERMS[sid][k])
PERMS = {sid: permute(p, 5, include_original=False) for sid, p in PROMPTS.items()}

rows = {}
with open(os.path.join(ROOT, "data", "ab_test", "study_results.csv")) as f:
    for r in csv.DictReader(f):
        rows[(r["shape_id"], r["mode"], int(r["trial"]))] = r

def _render_job(spec):
    d, out = spec
    if os.path.exists(out) and os.path.getsize(out) > 2500: return (out, "cached")
    try:
        sys.path.insert(0, SCRIPTS)
        from collage_bunny import backbone
        backbone(os.path.join(d, "chimera.top"), os.path.join(d, "chimera.oxdna"), out)
        return (out, "ok" if os.path.exists(out) and os.path.getsize(out) > 2500 else "empty")
    except Exception as e:
        return (out, "err:%s" % type(e).__name__)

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
        for out, st in ex.map(_render_job, jobs): ok += st in ("ok", "cached")
    print("rendered/cached:", ok, "/", len(jobs))

import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.image as mpimg
from matplotlib.backends.backend_pdf import PdfPages

def labels(sid, mode, t):
    """top label (phrasing / trial), bottom label (params + token cost), valid?"""
    r = rows.get((sid, mode, t))
    top = "\n".join(textwrap.wrap('"%s"' % PERMS[sid][t], 26)) if mode == "permute" else "trial %d" % t
    out = (r or {}).get("output_tokens") or "?"
    cost = (r or {}).get("cost_usd")
    try: costs = "$%.2f" % float(cost)
    except Exception: costs = ""
    valid = bool(r) and str(r.get("ok")) in ("True", "true", "1")
    if valid:
        bottom = "R%s · %s nt\n%s tok · %s" % (r.get("chosen_radius") or "?", r.get("scaffold_nt") or "?", out, costs)
    else:
        bottom = "failed\n%s tok · %s" % (out, costs)
    return top, bottom, valid

def imcell(ax, png, top, bottom, valid, tint):
    ax.axis("off")
    if png and os.path.exists(png) and valid:
        try: ax.imshow(mpimg.imread(png))
        except Exception: ax.text(.5,.5,"—",ha="center",va="center",transform=ax.transAxes,color="#bbb")
    else:
        ax.text(.5,.5,"FAIL",ha="center",va="center",transform=ax.transAxes,color="#c0392b",fontsize=10,weight="bold")
    ax.set_title(top, fontsize=5.9, pad=2, color="#555")
    ax.text(0.5,-0.03, bottom, ha="center", va="top", transform=ax.transAxes,
            fontsize=6.3, color=("#222" if valid else "#c0392b"), weight="bold")
    for sp in ax.spines.values(): sp.set_visible(True); sp.set_color(tint); sp.set_linewidth(1.3)
    ax.set_frame_on(True)

SHAPES_PER_PAGE = 2
pages = [ORDER[i:i+SHAPES_PER_PAGE] for i in range(0, len(ORDER), SHAPES_PER_PAGE)]
pdf_path = os.path.join(ROOT, "figures", "study_infographic_2026-07-07.pdf")
with PdfPages(pdf_path) as pdf:
    for pi, chunk in enumerate(pages):
        fig = plt.figure(figsize=(15, 10.5))
        gs = fig.add_gridspec(len(chunk)*3, 6, height_ratios=sum([[0.28,1,1] for _ in chunk], []),
                              width_ratios=[1.4,1,1,1,1,1], hspace=0.62, wspace=0.10,
                              left=0.008, right=0.992, top=0.93, bottom=0.03)
        fig.suptitle("Repeatability + robustness — side-by-side renders   ·   5 repeat trials + 5 diction-permutations per shape, with per-trial token cost\n"
                     "identical renders = repeatable · varying size = model chose different params · red = failed   (page %d/%d)"
                     % (pi+1, len(pages)), fontsize=11, weight="bold", y=0.985)
        for si, sid in enumerate(chunk):
            base = si*3
            tax = fig.add_subplot(gs[base, :]); tax.axis("off")
            rr = [rows.get((sid,'repeat',t)) for t in range(5)]
            ok_rep = sum(1 for r in rr if r and str(r.get("ok")) in ("True","true","1"))
            tax.text(0.005, 0.4, "%s   —   \"%s\"   (%d/5 trials valid)" % (sid, PROMPTS.get(sid,""), ok_rep),
                     fontsize=10.5, weight="bold", va="center", transform=tax.transAxes)
            for mi, mode in enumerate(("repeat","permute")):
                lax = fig.add_subplot(gs[base+1+mi, 0]); lax.axis("off")
                lax.text(0.95, 0.5, "REPEAT\n(5 trials,\nsame prompt)" if mode=="repeat" else "PERMUTE\n(5 rewordings,\nsame meaning)",
                         ha="right", va="center", fontsize=8.5, weight="bold",
                         color=("#0072B2" if mode=="repeat" else "#E69F00"), transform=lax.transAxes)
                for t in range(5):
                    ax = fig.add_subplot(gs[base+1+mi, 1+t])
                    top, bottom, valid = labels(sid, mode, t)
                    imcell(ax, cellpng.get((sid,mode,t)), top, bottom, valid, tint=("#0072B2" if mode=="repeat" else "#E69F00"))
        pdf.savefig(fig, dpi=115); plt.close(fig)
        print("page %d/%d" % (pi+1, len(pages)), flush=True)
print("wrote", pdf_path)
