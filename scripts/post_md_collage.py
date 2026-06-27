#!/usr/bin/env python3
"""Render a collage of structures in their MD-RELAXED state (md_pi/relax_last.conf),
not their as-built state. Bunny style (turbo backbone trace). Pairs with
md_notrun_campaign.py which produces the relaxed confs.

Usage:
  post_md_collage.py --selection FILE.json --out collage.png --title "..."
  post_md_collage.py --names-from-progress --out collage.png --title "..." [--limit 100]
"""
import os, sys, json, glob, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from collage_bunny import backbone, CELL

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ITER = os.path.join(ROOT, "experiments", "chimera_v0", "iterations")
CACHE = os.path.join(ROOT, "experiments", "chimera_v0", "figures", "mol", "postmd_cache")
os.makedirs(CACHE, exist_ok=True)


def arg(f, d=None):
    return sys.argv[sys.argv.index(f) + 1] if f in sys.argv else d


def relax_conf(name):
    d = os.path.join(ITER, name)
    rc = os.path.join(d, "md_pi", "relax_last.conf")
    top = os.path.join(d, "md_pi", "init.top")
    if not os.path.exists(top):
        top = os.path.join(d, "chimera.top")
    if os.path.exists(rc) and os.path.exists(top):
        return top, rc
    return None, None


def load_meta():
    m = {}
    for l in open(os.path.join(ROOT, "designs", "all_structures_manifest.jsonl")):
        l = l.strip()
        if not l:
            continue
        try:
            r = json.loads(l)
        except Exception:
            continue
        m[r.get("name")] = r
    return m


def main():
    meta = load_meta()
    if "--selection" in sys.argv:
        items = [{"name": it["name"], "n_nt": it.get("n_nt")}
                 for it in json.load(open(arg("--selection")))]
        # post-MD collage = relaxed state only; drop selection entries that have not
        # landed yet (no relax_last.conf) so a partial batch renders without empty tiles.
        if "--all" not in sys.argv:
            n0 = len(items)
            items = [it for it in items if relax_conf(it["name"])[1]]
            if len(items) < n0:
                print("filtered selection to %d landed of %d" % (len(items), n0))
    else:  # names from progress log (ok/cached)
        names, seen = [], set()
        prog = os.path.join(ROOT, "experiments", "chimera_v0", "md_notrun_progress.jsonl")
        for l in open(prog):
            try:
                r = json.loads(l)
            except Exception:
                continue
            if r.get("status") in ("ok", "cached") and r["name"] not in seen:
                seen.add(r["name"])
                names.append(r["name"])
        # keep only designs whose relaxed conf still exists on disk (the 6h disk-
        # trimmer may have stripped older ones), newest-first so the collage is full.
        names = [n for n in names if relax_conf(n)[1]]
        names = names[::-1]
        lim = int(arg("--limit", "0")) or None
        if lim:
            names = names[:lim]
        items = [{"name": n, "n_nt": (meta.get(n) or {}).get("n_nt")} for n in names]

    # render each relaxed conf (cache)
    rendered = []
    for it in items:
        top, conf = relax_conf(it["name"])
        if not conf:
            rendered.append((it, None))
            continue
        out = os.path.join(CACHE, it["name"] + ".png")
        if not (os.path.exists(out) and os.path.getsize(out) > 2000):
            try:
                backbone(top, conf, out)
            except Exception:
                out = None
        rendered.append((it, out if out and os.path.exists(out) else None))

    from PIL import Image, ImageDraw, ImageFont
    n = len(rendered)
    cols = 10 if n > 25 else 5
    rows = math.ceil(n / cols)
    pad, lab, head = 6, 26, 70
    cw, ch = CELL + pad, CELL + lab + pad
    W, H = cols * cw + pad, head + rows * ch + pad
    sheet = Image.new("RGB", (W, H), "white")
    draw = ImageDraw.Draw(sheet)
    try:
        ft = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 30)
        fs = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 13)
    except Exception:
        ft = fs = ImageFont.load_default()
    draw.text((pad + 4, 20), arg("--title", "MD-relaxed structures"), fill="black", font=ft)
    for i, (it, p) in enumerate(rendered):
        r, c = divmod(i, cols)
        x, y = pad + c * cw, head + r * ch
        if p:
            try:
                sheet.paste(Image.open(p).convert("RGB").resize((CELL, CELL)), (x, y))
            except Exception:
                draw.rectangle([x, y, x + CELL, y + CELL], outline="red")
        else:
            draw.rectangle([x, y, x + CELL, y + CELL], outline="lightgray")
            draw.text((x + 8, y + CELL // 2), "no relax conf", fill="gray", font=fs)
        nm = it["name"][:34]
        nt = it.get("n_nt")
        # real verdict from the freshly computed disassoc.json
        v = None
        dj = os.path.join(ITER, it["name"], "md_pi", "disassoc.json")
        if os.path.exists(dj):
            try:
                v = json.load(open(dj)).get("verdict")
            except Exception:
                v = None
        draw.text((x + 2, y + CELL + 2), nm, fill="black", font=fs)
        col = {"STABLE": (20, 130, 20), "UNSTABLE": (200, 30, 30),
               "MARGINAL": (200, 140, 0)}.get(v, (20, 90, 160))
        lab_txt = (v + " (MD)") if v else "MD-relaxed"
        draw.text((x + 2, y + CELL + 13), lab_txt + ("  %dnt" % nt if nt else ""),
                  fill=col, font=fs)
    out = arg("--out", os.path.join(ROOT, "experiments", "chimera_v0", "figures", "mol", "collage_postmd.png"))
    sheet.save(out)
    print("saved", out, "(%dx%d, %d tiles, %d rendered)"
          % (W, H, n, sum(1 for _, p in rendered if p)))


if __name__ == "__main__":
    main()
