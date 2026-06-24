#!/usr/bin/env python3
"""Render the selected structures as MOLECULAR MODELS and montage two labeled sheets.

Primary render: oat oxDNA_PDB -> ChimeraX nucleic tube cartoon (color bychain).
Fallback:       matplotlib 3D backbone trace straight from the .oxdna conf, colored
                by strand — used when ChimeraX/oat fails or times out, so no cell is
                ever blank. Both are molecular models (no voxel / schlegel schematics).

Usage: python3 scripts/collage_render.py [--workers N]
"""
import os, sys, json, glob, subprocess, tempfile, math
from concurrent.futures import ProcessPoolExecutor, as_completed

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
MOL = os.path.join(ROOT, "experiments", "chimera_v0", "figures", "mol")
CACHE = os.path.join(MOL, "collage_cache")
os.makedirs(CACHE, exist_ok=True)
CELL = 300

WORKERS = 4
if "--workers" in sys.argv:
    WORKERS = int(sys.argv[sys.argv.index("--workers") + 1])


def render_chimerax(name, top, conf, out):
    w = tempfile.mkdtemp(prefix="col_")
    pdb = os.path.join(w, "m.pdb")
    try:
        subprocess.run(["oat", "oxDNA_PDB", top, conf, "35", "-o", pdb, "-q"],
                       capture_output=True, text=True, timeout=300)
    except Exception:
        subprocess.run(["rm", "-rf", w]); return False
    if not os.path.exists(pdb):
        subprocess.run(["rm", "-rf", w]); return False
    cxc = os.path.join(w, "s.cxc")
    open(cxc, "w").write(
        "set bgColor white\nopen %s\nhide atoms\ncartoon\n"
        "cartoon style nucleic xsection oval width 16 thickness 16\n"
        "color bychain\nlighting soft\ngraphics silhouettes true width 1.5\n"
        "view orient\nturn x -18\nsave %s width %d height %d supersample 2\nexit\n"
        % (pdb, out, CELL, CELL))
    try:
        subprocess.run(["timeout", "240", "chimerax", "--offscreen", "--nogui", cxc],
                       capture_output=True, timeout=260)
    except Exception:
        pass
    subprocess.run(["rm", "-rf", w])
    return os.path.exists(out)


def render_matplotlib(name, top, conf, out):
    """3D backbone trace from oxDNA conf, colored by strand."""
    import numpy as np
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    # strand id per nucleotide from topology (first token of each body line)
    strands = []
    try:
        with open(top) as f:
            lines = f.read().split("\n")
        for ln in lines[1:]:
            p = ln.split()
            if len(p) >= 2:
                strands.append(int(p[0]))
    except Exception:
        strands = []
    # positions: oxDNA conf body lines = x y z (cols 0-2) after 3 header lines
    pos = []
    try:
        with open(conf) as f:
            for ln in f:
                p = ln.split()
                if len(p) >= 9:
                    try:
                        pos.append((float(p[0]), float(p[1]), float(p[2])))
                    except ValueError:
                        continue
    except Exception:
        return False
    if len(pos) < 4:
        return False
    pos = np.array(pos)
    if not strands or len(strands) != len(pos):
        strands = [0] * len(pos)
    strands = np.array(strands)
    fig = plt.figure(figsize=(CELL / 100, CELL / 100), dpi=100)
    ax = fig.add_subplot(111, projection="3d")
    cmap = plt.get_cmap("turbo")
    uniq = np.unique(strands)
    for i, s in enumerate(uniq):
        m = strands == s
        c = cmap(i / max(1, len(uniq) - 1))
        ax.plot(pos[m, 0], pos[m, 1], pos[m, 2], "-", lw=0.7, color=c, alpha=0.9)
    # equal aspect
    ctr = pos.mean(0)
    r = (pos.max(0) - pos.min(0)).max() / 2 or 1
    ax.set_xlim(ctr[0] - r, ctr[0] + r)
    ax.set_ylim(ctr[1] - r, ctr[1] + r)
    ax.set_zlim(ctr[2] - r, ctr[2] + r)
    ax.set_axis_off()
    ax.view_init(elev=18, azim=35)
    try:
        ax.set_box_aspect((1, 1, 1))
    except Exception:
        pass
    fig.subplots_adjust(0, 0, 1, 1)
    fig.savefig(out, dpi=100, facecolor="white")
    plt.close(fig)
    return os.path.exists(out)


def render_one(item):
    name, top, conf = item["name"], item["top"], item["conf"]
    out = os.path.join(CACHE, name + ".png")
    if os.path.exists(out) and os.path.getsize(out) > 2000:
        return name, out, "cached"
    if render_chimerax(name, top, conf, out):
        return name, out, "chimerax"
    if render_matplotlib(name, top, conf, out):
        return name, out, "matplotlib"
    return name, None, "FAILED"


def render_set(items):
    results = {}
    with ProcessPoolExecutor(max_workers=WORKERS) as ex:
        futs = {ex.submit(render_one, it): it["name"] for it in items}
        done = 0
        for fu in as_completed(futs):
            n, p, how = fu.result()
            results[n] = p
            done += 1
            print("  [%3d/%3d] %-12s %s" % (done, len(items), how, n), flush=True)
    return results


def montage(items, results, title, outpath):
    from PIL import Image, ImageDraw, ImageFont
    cols = 10
    rows = math.ceil(len(items) / cols)
    pad, lab = 6, 26
    cw, ch = CELL + pad, CELL + lab + pad
    head = 70
    W = cols * cw + pad
    H = head + rows * ch + pad
    sheet = Image.new("RGB", (W, H), "white")
    draw = ImageDraw.Draw(sheet)
    try:
        ft = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 30)
        fs = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 13)
    except Exception:
        ft = fs = ImageFont.load_default()
    draw.text((pad + 4, 20), title, fill="black", font=ft)
    for i, it in enumerate(items):
        r, c = divmod(i, cols)
        x = pad + c * cw
        y = head + r * ch
        p = results.get(it["name"])
        if p and os.path.exists(p):
            try:
                im = Image.open(p).convert("RGB").resize((CELL, CELL))
                sheet.paste(im, (x, y))
            except Exception:
                draw.rectangle([x, y, x + CELL, y + CELL], outline="red")
        else:
            draw.rectangle([x, y, x + CELL, y + CELL], outline="lightgray")
            draw.text((x + 8, y + CELL // 2), "no render", fill="gray", font=fs)
        # label: short name + verdict/nt
        nm = it["name"]
        if len(nm) > 34:
            nm = nm[:31] + "..."
        v = it.get("verdict") or ""
        nt = it.get("n_nt")
        sub = "%s%s" % (v, ("  %dnt" % nt) if nt else "")
        draw.text((x + 2, y + CELL + 2), nm, fill="black", font=fs)
        col = {"STABLE": (20, 130, 20), "UNSTABLE": (200, 30, 30),
               "MARGINAL": (200, 140, 0)}.get(v, (110, 110, 110))
        draw.text((x + 2, y + CELL + 13), sub, fill=col, font=fs)
    sheet.save(outpath)
    print("saved", outpath, "(%dx%d)" % (W, H))


def main():
    rand = json.load(open(os.path.join(MOL, "selection_random.json")))
    novel = json.load(open(os.path.join(MOL, "selection_novel.json")))
    print("=== rendering NOVEL (50) ===")
    rn = render_set(novel)
    print("=== rendering RANDOM (50) ===")
    rr = render_set(rand)
    montage(novel, rn, "caDNAgentic — 50 MOST NOVEL structures (molecular model, MD-validated)",
            os.path.join(MOL, "collage_novel50.png"))
    montage(rand, rr, "caDNAgentic — 50 RANDOM structures (molecular model)",
            os.path.join(MOL, "collage_random50.png"))
    nf = sum(1 for it in novel if not rn.get(it["name"]))
    rf = sum(1 for it in rand if not rr.get(it["name"]))
    print("failed: novel=%d random=%d" % (nf, rf))


if __name__ == "__main__":
    main()
