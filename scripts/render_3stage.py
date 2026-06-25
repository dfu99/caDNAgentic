#!/usr/bin/env python3
"""3-stage collage (PI 2026-06-25): for each heterogeneous design, three columns —
  1. BLUEPRINT  : the target mesh (.ply) — the shape it's supposed to be
  2. INITIAL    : the as-built DNA molecular model (bunny backbone trace, strands visible)
  3. MD-RELAXED : the conformation after GPU MD
One row per structure. Prefers novel cross-technique (heterogeneous) designs.

Usage: render_3stage.py --selection sel_3stage.json --out collage_3stage.png
"""
import os, sys, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from collage_bunny import backbone, CELL
import render_blueprint

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ITER = os.path.join(ROOT, "experiments", "chimera_v0", "iterations")
PLY = os.path.join(ROOT, "experiments", "chimera_v0", "custom_ply")
CACHE = os.path.join(ROOT, "experiments", "chimera_v0", "figures", "mol", "stage3_cache")
os.makedirs(CACHE, exist_ok=True)


def arg(f, d=None):
    return sys.argv[sys.argv.index(f) + 1] if f in sys.argv else d


def stage_paths(it):
    d = os.path.join(ITER, it["name"])
    blueprint = os.path.join(PLY, it["ply"] + ".ply")
    top = os.path.join(d, "chimera.top")
    initial = os.path.join(d, "chimera.oxdna")
    rtop = os.path.join(d, "md_pi", "init.top")
    if not os.path.exists(rtop):
        rtop = top
    relax = os.path.join(d, "md_pi", "relax_last.conf")
    return blueprint, (top, initial), (rtop, relax), d


def verdict(d):
    dj = os.path.join(d, "md_pi", "disassoc.json")
    if os.path.exists(dj):
        try:
            return json.load(open(dj)).get("verdict")
        except Exception:
            return None
    return None


def main():
    sel = json.load(open(arg("--selection")))
    rows = []
    for it in sel:
        bp, (t2, c2), (t3, c3), d = stage_paths(it)
        key = it["name"]
        # stage 1 blueprint
        p1 = os.path.join(CACHE, key + "_bp.png")
        if not (os.path.exists(p1) and os.path.getsize(p1) > 2000):
            try:
                render_blueprint.render(bp, p1)
            except Exception:
                p1 = None
        # stage 2 initial
        p2 = os.path.join(CACHE, key + "_init.png")
        if not (os.path.exists(p2) and os.path.getsize(p2) > 2000):
            try:
                backbone(t2, c2, p2)
            except Exception:
                p2 = None
        # stage 3 relaxed (may be missing if MD not done yet)
        p3 = os.path.join(CACHE, key + "_relax.png")
        if os.path.exists(c3):
            if not (os.path.exists(p3) and os.path.getsize(p3) > 2000):
                try:
                    backbone(t3, c3, p3)
                except Exception:
                    p3 = None
        else:
            p3 = None
        rows.append((it, [p1 if p1 and os.path.exists(p1) else None,
                          p2 if p2 and os.path.exists(p2) else None,
                          p3 if p3 and os.path.exists(p3) else None], verdict(d)))

    from PIL import Image, ImageDraw, ImageFont
    cols = 3
    pad, lab, head, rowlab = 8, 22, 96, 230
    cw, ch = CELL + pad, CELL + lab + pad
    W = rowlab + cols * cw + pad
    H = head + len(rows) * ch + pad
    sheet = Image.new("RGB", (W, H), "white")
    draw = ImageDraw.Draw(sheet)
    try:
        ft = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 30)
        fh = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
        fs = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 16)
        fsb = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 16)
    except Exception:
        ft = fh = fs = fsb = ImageFont.load_default()
    draw.text((pad + 4, 18), "caDNAgentic — heterogeneous designs: blueprint -> DNA model -> MD-relaxed",
              fill="black", font=ft)
    headers = ["1. BLUEPRINT (target mesh)", "2. INITIAL (as-built DNA)", "3. MD-RELAXED"]
    for c, htxt in enumerate(headers):
        draw.text((rowlab + c * cw + 6, 62), htxt, fill=(20, 60, 130), font=fh)
    for r, (it, imgs, v) in enumerate(rows):
        y = head + r * ch
        # row label
        lbl = it.get("label", it["name"])
        draw.text((6, y + CELL // 2 - 30), lbl.replace(" (", "\n("), fill="black", font=fsb)
        vcol = {"STABLE": (20, 130, 20), "UNSTABLE": (200, 30, 30),
                "MARGINAL": (200, 140, 0)}.get(v, (110, 110, 110))
        draw.text((6, y + CELL // 2 + 20), (v + " (MD)") if v else "MD running...", fill=vcol, font=fs)
        for c, p in enumerate(imgs):
            x = rowlab + c * cw
            if p and os.path.exists(p):
                try:
                    sheet.paste(Image.open(p).convert("RGB").resize((CELL, CELL)), (x, y))
                except Exception:
                    draw.rectangle([x, y, x + CELL, y + CELL], outline="red")
            else:
                draw.rectangle([x, y, x + CELL, y + CELL], outline="lightgray")
                msg = "relaxing..." if c == 2 else "n/a"
                draw.text((x + CELL // 2 - 30, y + CELL // 2), msg, fill="gray", font=fs)
    out = arg("--out", os.path.join(ROOT, "experiments", "chimera_v0", "figures", "mol", "collage_3stage.png"))
    sheet.save(out)
    nrelax = sum(1 for _, imgs, _ in rows if imgs[2])
    print("saved %s (%dx%d, %d rows, %d/%d relaxed)" % (out, W, H, len(rows), nrelax, len(rows)))


if __name__ == "__main__":
    main()
