#!/usr/bin/env python3
"""Re-render the collage structures in the BUNNY STYLE (PI 2026-06-24 liked the bunny tile).

Bunny style = matplotlib 3D backbone trace, one turbo-colored line per strand, no axes,
white background. (The bunny tile in the first collage was this fallback renderer.)
Forces the backbone style for EVERY structure instead of ChimeraX tube cartoon.

Usage:
  python3 scripts/collage_bunny.py            # re-render the 100 collage picks, two sheets
  python3 scripts/collage_bunny.py --one DIR  # render a single dir, standalone PNG
"""
import os, sys, json, math
from concurrent.futures import ProcessPoolExecutor, as_completed

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
MOL = os.path.join(ROOT, "experiments", "chimera_v0", "figures", "mol")
CACHE = os.path.join(MOL, "bunny_cache")
os.makedirs(CACHE, exist_ok=True)
CELL = 320
WORKERS = 6


def _chain_order(idx, n3, n5):
    """Order a strand's particles along the true 3'->5' backbone, not file order.
    Spliced designs merge two shapes' scaffolds under one strand id, so file order
    jumps across the structure -> the trace draws spurious long lines (PI 2026-06-27).
    Following n5 from the 3' terminus draws the real backbone path (consecutive beads
    are bonded, so no long jumps)."""
    import numpy as np
    member = set(int(x) for x in idx)
    start = None
    for i in idx:
        if n3[i] == -1:        # 3' terminus
            start = int(i); break
    if start is None:          # circular strand: start anywhere
        start = int(idx[0])
    order, seen, cur = [], set(), start
    while cur != -1 and cur not in seen and cur in member:
        order.append(cur); seen.add(cur); cur = int(n5[cur])
    for i in idx:              # append any beads the chain didn't reach (broken topology)
        if int(i) not in seen:
            order.append(int(i))
    return np.array(order)


def backbone(top, conf, out, big=False):
    import numpy as np
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    strands, n3l, n5l = [], [], []
    try:
        for ln in open(top).read().split("\n")[1:]:
            p = ln.split()
            if len(p) >= 4:
                strands.append(int(p[0])); n3l.append(int(p[2])); n5l.append(int(p[3]))
            elif len(p) >= 2:
                strands.append(int(p[0])); n3l.append(-1); n5l.append(-1)
    except Exception:
        strands = []
    pos = []
    try:
        for ln in open(conf):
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
    n3 = np.array(n3l) if len(n3l) == len(pos) else None
    n5 = np.array(n5l) if len(n5l) == len(pos) else None
    sz = (CELL * 2 if big else CELL) / 100
    fig = plt.figure(figsize=(sz, sz), dpi=100)
    ax = fig.add_subplot(111, projection="3d")
    cmap = plt.get_cmap("turbo")
    uniq = np.unique(strands)
    lw = 1.1 if big else 0.7
    for i, s in enumerate(uniq):
        idx = np.where(strands == s)[0]
        if n3 is not None and n5 is not None:
            idx = _chain_order(idx, n3, n5)   # follow true 3'->5' chain, not file order
        c = cmap(i / max(1, len(uniq) - 1))
        ax.plot(pos[idx, 0], pos[idx, 1], pos[idx, 2], "-", lw=lw, color=c, alpha=0.92)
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


def conf_for(d):
    relax = os.path.join(d, "md_pi", "relax_last.conf")
    itop = os.path.join(d, "md_pi", "init.top")
    if os.path.exists(relax) and os.path.exists(itop):
        return itop, relax
    top, ox = os.path.join(d, "chimera.top"), os.path.join(d, "chimera.oxdna")
    if os.path.exists(top) and os.path.exists(ox):
        return top, ox
    # archive-style naming
    import glob
    oxs = glob.glob(os.path.join(d, "*.oxdna"))
    tops = glob.glob(os.path.join(d, "*.top"))
    if oxs and tops:
        return tops[0], oxs[0]
    return None, None


def render_one(item):
    name, top, conf = item["name"], item["top"], item["conf"]
    out = os.path.join(CACHE, name + ".png")
    if os.path.exists(out) and os.path.getsize(out) > 2000:
        return name, out, "cached"
    ok = backbone(top, conf, out)
    return name, (out if ok else None), ("ok" if ok else "FAILED")


def render_set(items):
    res = {}
    with ProcessPoolExecutor(max_workers=WORKERS) as ex:
        futs = {ex.submit(render_one, it): it["name"] for it in items}
        done = 0
        for fu in as_completed(futs):
            n, p, how = fu.result()
            res[n] = p
            done += 1
            print("  [%3d/%3d] %-8s %s" % (done, len(items), how, n), flush=True)
    return res


def montage(items, results, title, outpath):
    from PIL import Image, ImageDraw, ImageFont
    cols = 10
    rows = math.ceil(len(items) / cols)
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
    draw.text((pad + 4, 20), title, fill="black", font=ft)
    for i, it in enumerate(items):
        r, c = divmod(i, cols)
        x, y = pad + c * cw, head + r * ch
        p = results.get(it["name"])
        if p and os.path.exists(p):
            try:
                sheet.paste(Image.open(p).convert("RGB").resize((CELL, CELL)), (x, y))
            except Exception:
                draw.rectangle([x, y, x + CELL, y + CELL], outline="red")
        else:
            draw.rectangle([x, y, x + CELL, y + CELL], outline="lightgray")
            draw.text((x + 8, y + CELL // 2), "no render", fill="gray", font=fs)
        nm = it["name"]
        if len(nm) > 34:
            nm = nm[:31] + "..."
        v = it.get("verdict") or ""
        nt = it.get("n_nt")
        draw.text((x + 2, y + CELL + 2), nm, fill="black", font=fs)
        col = {"STABLE": (20, 130, 20), "UNSTABLE": (200, 30, 30),
               "MARGINAL": (200, 140, 0)}.get(v, (110, 110, 110))
        draw.text((x + 2, y + CELL + 13), "%s%s" % (v, ("  %dnt" % nt) if nt else ""),
                  fill=col, font=fs)
    sheet.save(outpath)
    print("saved", outpath, "(%dx%d)" % (W, H))


def main():
    if "--one" in sys.argv:
        d = sys.argv[sys.argv.index("--one") + 1]
        top, conf = conf_for(d)
        out = os.path.join(MOL, "bunny_" + os.path.basename(d.rstrip("/")) + ".png")
        print("standalone:", backbone(top, conf, out, big=True), out)
        return
    rand = json.load(open(os.path.join(MOL, "selection_random.json")))
    novel = json.load(open(os.path.join(MOL, "selection_novel.json")))
    print("=== bunny-style NOVEL (50) ===")
    rn = render_set(novel)
    print("=== bunny-style RANDOM (50) ===")
    rr = render_set(rand)
    montage(novel, rn, "caDNAgentic - 50 MOST NOVEL (bunny style: backbone trace, MD-validated)",
            os.path.join(MOL, "collage_novel50_bunny.png"))
    montage(rand, rr, "caDNAgentic - 50 RANDOM (bunny style: backbone trace)",
            os.path.join(MOL, "collage_random50_bunny.png"))
    print("failed novel=%d random=%d" % (sum(1 for it in novel if not rn.get(it["name"])),
                                         sum(1 for it in rand if not rr.get(it["name"]))))


if __name__ == "__main__":
    main()
