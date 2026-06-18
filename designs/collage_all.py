#!/usr/bin/env python3
"""Walk the ENTIRE structure archive and build a collage of EVERY design ever tried
(PI 2026-06-17: "walk that directory and give me a collage of every single design").

Every structure lives under experiments/chimera_v0/iterations/<name>/ and is NEVER
deleted. This script renders one cached thumbnail per design (ChimeraX tube style,
reusing the relaxed conf if MD ran, else the as-built conf) and montages them all
into paginated collage sheets.

Usage:
    python3 designs/collage_all.py            # render missing thumbs + build collage
    python3 designs/collage_all.py --montage-only   # just re-montage cached thumbs
Thumbnails are cached in figures/mol/collage_cache/<name>.png so re-runs are fast.
"""
import os, sys, glob, subprocess, tempfile, math
ROOT = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(ROOT, ".."))
ITER = os.path.join(ROOT, "experiments", "chimera_v0", "iterations")
CACHE = os.path.join(ROOT, "experiments", "chimera_v0", "figures", "mol", "collage_cache")
OUTDIR = os.path.join(ROOT, "experiments", "chimera_v0", "figures", "mol")
os.makedirs(CACHE, exist_ok=True)
MONTAGE_ONLY = "--montage-only" in sys.argv

def conf_for(d):
    """Prefer the MD-relaxed conf; fall back to the as-built one."""
    top = os.path.join(d, "chimera.top")
    relax = os.path.join(d, "md_pi", "relax_last.conf")
    itop = os.path.join(d, "md_pi", "init.top")
    if os.path.exists(relax) and os.path.exists(itop): return itop, relax
    for c in ("chimera.oxdna", "chimera.conf"):
        if os.path.exists(top) and os.path.exists(os.path.join(d, c)): return top, os.path.join(d, c)
    return None, None

def render_thumb(name, top, conf):
    out = os.path.join(CACHE, name + ".png")
    if os.path.exists(out): return out
    w = tempfile.mkdtemp(prefix="col_")
    pdb = os.path.join(w, "m.pdb")
    rc = subprocess.run(["oat", "oxDNA_PDB", top, conf, "35", "-o", pdb, "-q"],
                        capture_output=True, text=True)
    if not os.path.exists(pdb):
        subprocess.run(["rm", "-rf", w]); return None
    cxc = os.path.join(w, "s.cxc")
    open(cxc, "w").write(
        "set bgColor white\nopen %s\nhide atoms\ncartoon\n"
        "cartoon style nucleic xsection oval width 16 thickness 16\n"
        "color bychain\nlighting soft\ngraphics silhouettes true width 1.5\n"
        "view orient\nturn x -18\nsave %s width 240 height 240 supersample 1\nexit\n" % (pdb, out))
    subprocess.run(["timeout", "180", "chimerax", "--offscreen", "--nogui", cxc],
                   capture_output=True)
    subprocess.run(["rm", "-rf", w])
    return out if os.path.exists(out) else None

def main():
    dirs = sorted(glob.glob(os.path.join(ITER, "*")))
    print("archive holds %d structure folders" % len(dirs))
    thumbs = []
    for i, d in enumerate(dirs):
        name = os.path.basename(d)
        cached = os.path.join(CACHE, name + ".png")
        if os.path.exists(cached):
            thumbs.append(cached); continue
        if MONTAGE_ONLY:
            continue
        top, conf = conf_for(d)
        if not top:
            continue
        t = render_thumb(name, top, conf)
        if t: thumbs.append(t)
        if (i+1) % 25 == 0:
            print("  ...%d/%d processed, %d thumbs" % (i+1, len(dirs), len(thumbs)))
    print("total thumbnails: %d" % len(thumbs))
    if not thumbs: return
    from PIL import Image
    cell = 240; cols = 32; gap = 4; per_page = cols * 40  # 40 rows/page
    pages = math.ceil(len(thumbs) / per_page)
    for p in range(pages):
        chunk = thumbs[p*per_page:(p+1)*per_page]
        rows = math.ceil(len(chunk) / cols)
        W = cols*(cell+gap)+gap; H = rows*(cell+gap)+gap
        sheet = Image.new("RGB", (W, H), (255,255,255))
        for i, tp in enumerate(chunk):
            try: im = Image.open(tp).convert("RGB").resize((cell, cell))
            except: continue
            r, c = divmod(i, cols)
            sheet.paste(im, (gap+c*(cell+gap), gap+r*(cell+gap)))
        op = os.path.join(OUTDIR, "collage_all_p%02d.png" % (p+1))
        sheet.save(op); print("wrote %s (%d designs)" % (op, len(chunk)))
    print("DONE: %d designs across %d collage sheet(s)" % (len(thumbs), pages))

if __name__ == "__main__":
    main()
