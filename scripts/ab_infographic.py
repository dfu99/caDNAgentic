#!/usr/bin/env python3
"""Per-shape A/B INFOGRAPHIC (PI 2026-07-06).

One block per shape:  label · prompt · TARGET render · then for BOTH models
(Fable-5, Opus-4.8) the tuple  [scaffold-only nt · produced design · oxDNA-relaxed design].

Scaffold length = ab_scores.json 'scaffold_len' (single scaffold strand, NOT the doubled
dsDNA nt count). Renders reuse the project primitives: render_blueprint.render (target mesh)
and collage_bunny.backbone (oxDNA structure trace). Renders are cached + parallel; assembly
is a multi-page landscape-tabloid PDF.

Reproducible:  python scripts/ab_infographic.py [--rows-per-page N] [--workers N]
"""
import os, sys, json, textwrap, math
from concurrent.futures import ProcessPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "scripts")
AB = os.path.join(ROOT, "experiments", "ab_test")
CACHE = os.path.join(ROOT, "figures", "ab_infographic_cache")
os.makedirs(CACHE, exist_ok=True)
sys.path.insert(0, SCRIPTS)

def arg(f, d):
    return sys.argv[sys.argv.index(f)+1] if f in sys.argv else d
ROWS = int(arg("--rows-per-page", "6"))
WORKERS = int(arg("--workers", "8"))

# ---------- data ----------
corpus = {c["id"]: c for c in json.load(open(os.path.join(SCRIPTS, "ab_corpus.json")))}
_scores_src = os.path.join(AB, "ab_scores.json")
if not os.path.exists(_scores_src):   # committed snapshot fallback (WD_BLACK symlink may be offline)
    _scores_src = os.path.join(ROOT, "data", "ab_test", "ab_scores.json")
scores = json.load(open(_scores_src))["scores"]
sc = {}
for s in scores:
    sc[(s["shape_id"], s["model"])] = s

shapes = sorted([d for d in os.listdir(os.path.join(AB, "opus"))
                 if os.path.isdir(os.path.join(AB, "opus", d))])

def pick(*cands):
    for c in cands:
        if c and os.path.exists(c) and os.path.getsize(c) > 40:
            return c
    return None

def paths(shape, model):
    d = os.path.join(AB, model, shape)
    design_top = pick(os.path.join(d, "design.top"), os.path.join(d, "init.top"))
    design_cnf = pick(os.path.join(d, "design.oxdna"), os.path.join(d, "init.conf"))
    relax_top = pick(os.path.join(d, "relaxed.top"), design_top)
    relax_cnf = pick(os.path.join(d, "relaxed.conf"), os.path.join(d, "relaxed_partial.conf"),
                     os.path.join(d, "min_last.conf"), os.path.join(d, "min.conf"))
    return design_top, design_cnf, relax_top, relax_cnf

def target_ply(shape):
    return pick(os.path.join(AB, "opus", shape, "schematic.ply"),
                os.path.join(AB, "fable", shape, "schematic.ply"))

# ---------- render worker (top-level for multiprocessing) ----------
def _render_target(ply, out):
    """Target-mesh render that handles BOTH face-based PLYs (polyhedra/curved) and
    edge-based PLYs (blocks/rects/bundles/tubes are wireframe: 'element edge')."""
    import numpy as np, matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection, Line3DCollection
    L = open(ply).read().splitlines()
    nv = nf = ne = 0; i = 0
    while i < len(L):
        t = L[i].split()
        if t[:2] == ["element", "vertex"]: nv = int(t[2])
        elif t[:2] == ["element", "face"]: nf = int(t[2])
        elif t[:2] == ["element", "edge"]: ne = int(t[2])
        if L[i].strip() == "end_header": i += 1; break
        i += 1
    V = np.array([[float(x) for x in L[i+j].split()[:3]] for j in range(nv)]); k = i + nv
    faces = [[int(x) for x in L[k+j].split()[1:1+int(L[k+j].split()[0])]] for j in range(nf)]; k2 = k + nf
    edges = [(int(L[k2+j].split()[0]), int(L[k2+j].split()[1])) for j in range(ne)]
    sz = CELL_T / 100.0
    fig = plt.figure(figsize=(sz, sz), dpi=100); ax = fig.add_subplot(111, projection="3d")
    if faces:
        ax.add_collection3d(Poly3DCollection([[V[i] for i in f] for f in faces],
            alpha=0.5, facecolor="#7fb3ff", edgecolor="#13315c", linewidths=0.5))
    if edges:
        ax.add_collection3d(Line3DCollection([[V[a], V[b]] for a, b in edges],
            colors="#13315c", linewidths=1.0))
        if not faces:
            ax.scatter(V[:,0], V[:,1], V[:,2], s=4, c="#3a6fb0", depthshade=True)
    ctr = V.mean(0); r = (V.max(0) - V.min(0)).max()/2 or 1
    ax.set_xlim(ctr[0]-r,ctr[0]+r); ax.set_ylim(ctr[1]-r,ctr[1]+r); ax.set_zlim(ctr[2]-r,ctr[2]+r)
    ax.set_axis_off(); ax.view_init(elev=18, azim=35)
    try: ax.set_box_aspect((1,1,1))
    except Exception: pass
    fig.subplots_adjust(0,0,1,1); fig.savefig(out, dpi=100, facecolor="white"); plt.close(fig)
    return os.path.exists(out)

CELL_T = 320

def _job(spec):
    kind, a, out = spec
    if os.path.exists(out) and os.path.getsize(out) > 2500:
        return (out, "cached")
    try:
        sys.path.insert(0, SCRIPTS)
        if kind == "mesh":
            _render_target(a[0], out)
        else:
            from collage_bunny import backbone
            backbone(a[0], a[1], out)
        return (out, "ok" if (os.path.exists(out) and os.path.getsize(out) > 2500) else "empty")
    except Exception as e:
        return (out, "err:%s" % type(e).__name__)

def cpath(shape, tag):
    return os.path.join(CACHE, "%s__%s.png" % (shape, tag))

# build render job list
jobs = []
plan = {}   # shape -> dict of stage->png
for shape in shapes:
    tp = target_ply(shape)
    tgt = cpath(shape, "target")
    if tp: jobs.append(("mesh", (tp,), tgt))
    row = {"target": tgt if tp else None}
    for m in ("fable", "opus"):
        dt, dc, rt, rc = paths(shape, m)
        pp = cpath(shape, m + "_prod"); rp = cpath(shape, m + "_relax")
        if dt and dc: jobs.append(("mol", (dt, dc), pp)); row[m + "_prod"] = pp
        else: row[m + "_prod"] = None
        if rt and rc: jobs.append(("mol", (rt, rc), rp)); row[m + "_relax"] = rp
        else: row[m + "_relax"] = None
    plan[shape] = row

if "--assemble-only" not in sys.argv:
    print("rendering %d panels (%d workers)..." % (len(jobs), WORKERS), flush=True)
    ok = fail = cached = 0
    with ProcessPoolExecutor(max_workers=WORKERS) as ex:
        for i, (out, st) in enumerate(ex.map(_job, jobs)):
            if st == "cached": cached += 1
            elif st == "ok": ok += 1
            else: fail += 1
            if (i+1) % 60 == 0: print("  %d/%d" % (i+1, len(jobs)), flush=True)
    print("render done: ok=%d cached=%d fail=%d" % (ok, cached, fail))

# ---------- assemble PDF ----------
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.image as mpimg
from matplotlib.backends.backend_pdf import PdfPages

FAB = "#E69F00"; OPU = "#0072B2"
COLS = ["TARGET\n(goal shape)", "Fable-5\nproduced", "Fable-5\nrelaxed", "Opus-4.8\nproduced", "Opus-4.8\nrelaxed"]
CKEY = ["target", "fable_prod", "fable_relax", "opus_prod", "opus_relax"]
CCOL = ["#333333", FAB, FAB, OPU, OPU]

def scaf(shape, m):
    s = sc.get((shape, m))
    return s.get("scaffold_len") if s else None
def winner(shape):
    f, o = sc.get((shape, "fable")), sc.get((shape, "opus"))
    if not f or not o: return None
    a, b = f.get("combined", 0), o.get("combined", 0)
    return "Fable" if a > b else ("Opus" if b > a else "tie")

def imcell(ax, png, border=None):
    ax.axis("off")
    if png and os.path.exists(png):
        try: ax.imshow(mpimg.imread(png))
        except Exception: ax.text(.5,.5,"—",ha="center",va="center",color="#bbb",transform=ax.transAxes)
    else:
        ax.text(.5,.5,"n/a",ha="center",va="center",color="#bbb",fontsize=8,transform=ax.transAxes)
    if border:
        for sp in ax.spines.values(): sp.set_visible(True); sp.set_color(border); sp.set_linewidth(1.4)
        ax.set_frame_on(True)

npages = math.ceil(len(shapes)/ROWS)
pdf_path = os.path.join(ROOT, "figures", "ab_per_shape_infographic_2026-07-06.pdf")
ncol = 1 + len(COLS)   # text + 5 image columns
wr = [2.5, 1, 1, 1, 1, 1]
with PdfPages(pdf_path) as pdf:
    for pg in range(npages):
        chunk = shapes[pg*ROWS:(pg+1)*ROWS]
        fig = plt.figure(figsize=(17, 11))
        gs = fig.add_gridspec(len(chunk)+1, ncol, width_ratios=wr,
                              height_ratios=[0.34]+[1]*len(chunk), hspace=0.14, wspace=0.06,
                              left=0.006, right=0.994, top=0.955, bottom=0.02)
        fig.suptitle("Fable-5 vs Opus-4.8 — per-shape DNA-origami infographic   ·   target → produced → oxDNA-relaxed"
                     "   ·   scaffold length = single scaffold strand (nt)   ·   page %d/%d"
                     % (pg+1, npages), fontsize=12, weight="bold", y=0.986)
        # header row
        hx = fig.add_subplot(gs[0,0]); hx.axis("off")
        hx.text(0.02,0.5,"shape · prompt",fontsize=10,weight="bold",va="center",transform=hx.transAxes)
        for c in range(len(COLS)):
            hax = fig.add_subplot(gs[0,c+1]); hax.axis("off")
            hax.text(0.5,0.5,COLS[c],ha="center",va="center",fontsize=9,weight="bold",
                     color=CCOL[c],transform=hax.transAxes)
        for r, shape in enumerate(chunk):
            row = plan[shape]; meta = corpus.get(shape, {})
            tx = fig.add_subplot(gs[r+1,0]); tx.axis("off")
            prompt = meta.get("prompt","")
            wrapped = "\n".join(textwrap.wrap(prompt, 34)) or "(no prompt)"
            win = winner(shape)
            wtxt = {"Fable":"Fable wins","Opus":"Opus wins","tie":"tie"}.get(win,"")
            wcol = {"Fable":FAB,"Opus":OPU,"tie":"#888"}.get(win,"#888")
            tx.text(0.03,0.93,shape,fontsize=9.5,weight="bold",va="top",transform=tx.transAxes)
            tx.text(0.03,0.72,wrapped,fontsize=7.6,va="top",transform=tx.transAxes,color="#333")
            cat = meta.get("category",""); diff = meta.get("difficulty","")
            tx.text(0.03,0.16,"%s · %s"%(cat,diff),fontsize=7,va="top",transform=tx.transAxes,color="#777")
            tx.text(0.03,0.06,wtxt,fontsize=7.5,weight="bold",va="top",transform=tx.transAxes,color=wcol)
            for c,key in enumerate(CKEY):
                ax = fig.add_subplot(gs[r+1,c+1])
                imcell(ax, row.get(key), border=CCOL[c] if key!="target" else None)
                if key.endswith("_prod"):
                    m = "fable" if key.startswith("fable") else "opus"
                    nt = scaf(shape, m)
                    ax.set_title("scaffold %s nt" % (("%d"%nt) if nt else "—"),
                                 fontsize=7.5, color=CCOL[c], pad=1.5)
        pdf.savefig(fig, dpi=110); plt.close(fig)
        print("page %d/%d (%d shapes)" % (pg+1, npages, len(chunk)), flush=True)
print("wrote", pdf_path)
