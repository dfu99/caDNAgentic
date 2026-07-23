#!/usr/bin/env python3
"""Score the Fable-vs-Opus A/B trifectas by VERIFYING from disk (not self-reports).
Per (model, shape) under experiments/ab_test/<model>/<shape>/:
  SCHEMATIC (30): a blueprint file exists (.ply mesh preferred).
  DESIGN   (40): oxDNA files load; correct scale vs target; scaffold closed/single.
  MD       (30): relaxed conf exists; stable (no fragmented backbone bond); shape retained.
Writes experiments/ab_test/ab_scores.json + prints a comparison table.
"""
import os, json, glob, math
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
AB = os.path.join(ROOT, "experiments", "ab_test")
NM = 0.8518
CORPUS = {c["id"]: c for c in json.load(open(os.path.join(ROOT, "scripts", "ab_corpus.json")))}

def read_conf_pos(p):
    try:
        L = open(p).read().splitlines()
        return [[float(x) for x in l.split()[:3]] for l in L[3:] if l.strip()]
    except Exception:
        return None

def read_top(p):
    try:
        L = [l.split() for l in open(p).read().splitlines()[1:] if l.strip()]
        return L
    except Exception:
        return None

def bbox_nm(pos):
    if not pos:
        return None
    xs = [p[0] for p in pos]; ys = [p[1] for p in pos]; zs = [p[2] for p in pos]
    return sorted([(max(xs)-min(xs))*NM, (max(ys)-min(ys))*NM, (max(zs)-min(zs))*NM], reverse=True)

def longest_strand_circular(top):
    from collections import Counter, defaultdict
    cnt = Counter(int(r[0]) for r in top)
    sid = cnt.most_common(1)[0][0]
    idx = [i for i, r in enumerate(top) if int(r[0]) == sid]
    # circular if no particle in the strand has 3'==-1 (open terminus)
    open_end = any(int(top[i][2]) == -1 for i in idx)
    return (not open_end), len(idx)

def max_backbone_bond_nm(top, pos):
    if not top or not pos or len(top) != len(pos):
        return None
    mx = 0.0
    for i, r in enumerate(top):
        n5 = int(r[3])
        if n5 != -1 and n5 < len(pos):
            d = math.dist(pos[i], pos[n5]) * NM
            mx = max(mx, d)
    return mx

def xover_count(top, pos):
    """Inter-helix crossovers = backbone bonds in 0.9-2.2 nm (intra-helix rise is ~0.3-0.7 nm).
    A deterministic proxy for design CRAFT (weaving) — rigidifies multi-helix structures."""
    if not top or not pos or len(top) != len(pos):
        return 0
    n = 0
    for i, r in enumerate(top):
        n5 = int(r[3])
        if n5 != -1 and n5 < len(pos):
            d = math.dist(pos[i], pos[n5]) * NM
            if 0.9 <= d <= 2.2:
                n += 1
    return n

def bbox_vol(pos):
    if not pos:
        return None
    xs = [p[0] for p in pos]; ys = [p[1] for p in pos]; zs = [p[2] for p in pos]
    return ((max(xs)-min(xs)) * (max(ys)-min(ys)) * (max(zs)-min(zs))) * (NM ** 3)

def target_max_dim(shp):
    t = CORPUS.get(shp, {}).get("target", {})
    if "bbox_nm" in t:
        return max(t["bbox_nm"])
    if "diameter_nm" in t:
        return t["diameter_nm"]
    if "diameter_bp" in t:
        return t["diameter_bp"] * 0.34
    if "axes_nm" in t:
        return 2 * max(t["axes_nm"])
    if "size_nm" in t:
        return t["size_nm"]
    if "length_nm" in t:
        return t["length_nm"]
    return None

def score_one(model, shp):
    d = os.path.join(AB, model, shp)
    s = {"model": model, "shape_id": shp, "schematic": 0, "design": 0, "md": 0, "notes": [],
         "total": 0, "craft": 0, "combined": 0}
    if not os.path.isdir(d):
        s["notes"].append("no dir"); return s
    # SCHEMATIC (30)
    has_ply = os.path.exists(os.path.join(d, "schematic.ply"))
    has_png = bool(glob.glob(os.path.join(d, "schematic*.png")))
    s["schematic"] = (20 if has_ply else 0) + (10 if has_png else 0)
    # DESIGN (40)
    ox = os.path.join(d, "design.oxdna"); top = os.path.join(d, "design.top")
    if not os.path.exists(ox):
        ox = os.path.join(d, "design.conf")
    dpos = read_conf_pos(ox); dtop = read_top(top)
    dbb = bbox_nm(dpos)
    if dpos and dtop and len(dpos) == len(dtop) and len(dpos) > 0:
        s["design"] += 15; s["n_nt"] = len(dtop)
        tmax = target_max_dim(shp)
        if dbb and tmax:
            ratio = dbb[0] / tmax
            s["achieved_max_nm"] = round(dbb[0], 1); s["target_max_nm"] = round(tmax, 1)
            if 0.6 <= ratio <= 1.6: s["design"] += 15
            elif 0.4 <= ratio <= 2.5: s["design"] += 8
            else: s["notes"].append("scale off %.2fx" % ratio)
        circ, slen = longest_strand_circular(dtop)
        s["scaffold_circular"] = circ; s["scaffold_len"] = slen
        if circ: s["design"] += 10
        elif slen > 0.3 * len(dtop): s["design"] += 5
    else:
        s["notes"].append("design missing/invalid")
    # MD (30)
    rc = os.path.join(d, "relaxed.conf")
    for alt in ["relaxed.conf", "min_last.conf", "relaxed_flat.conf"]:
        if os.path.exists(os.path.join(d, alt)): rc = os.path.join(d, alt); break
    if not os.path.exists(rc):
        cand = sorted(glob.glob(os.path.join(d, "*relax*.conf")) + glob.glob(os.path.join(d, "*last*.conf")))
        rc = cand[0] if cand else rc
    rtop = os.path.join(d, "relaxed.top")
    rtop = rtop if os.path.exists(rtop) else top
    if os.path.exists(rc):
        s["design"] += 0
        rpos = read_conf_pos(rc); rt = read_top(rtop)
        if rpos:
            s["md"] += 10
            mb = max_backbone_bond_nm(rt, rpos)
            if mb is not None and mb < 2.0: s["md"] += 10
            elif mb is not None: s["notes"].append("frag bond %.1fnm" % mb)
            rbb = bbox_nm(rpos)
            if rbb and dbb:
                growth = rbb[0] / dbb[0] if dbb[0] else 9
                s["relaxed_max_nm"] = round(rbb[0], 1)
                if 0.7 <= growth <= 1.5: s["md"] += 10
                elif 0.5 <= growth <= 2.2: s["md"] += 5
                else: s["notes"].append("shape drift %.2fx" % growth)
    else:
        s["notes"].append("no relaxed conf")
    s["total"] = s["schematic"] + s["design"] + s["md"]
    # ---- CRAFT (0-20): deterministic tiebreaker the validity rubric can't see ----
    # weave (0-10): inter-helix crossover density (per 1000 nt) — rewards woven, rigid designs
    craft_weave = 0; xd = 0.0
    if dpos and dtop and len(dpos) == len(dtop):
        xo = xover_count(dtop, dpos); s["xovers"] = xo
        nt = max(1, len(dtop)); xd = 1000.0 * xo / nt; s["xover_per_knt"] = round(xd, 1)
        craft_weave = 10 if xd >= 40 else 7 if xd >= 15 else 4 if xd >= 5 else 2 if xd >= 1 else 0
    # rigidity (0-10): free-MD volume retention — rewards designs that hold shape under physics
    craft_rigid = 0
    if os.path.exists(rc):
        rp = read_conf_pos(rc); dv = bbox_vol(dpos); rv = bbox_vol(rp)
        if dv and rv and dv > 0:
            g = rv / dv; s["vol_growth"] = round(g, 2)
            craft_rigid = 10 if 0.6 <= g <= 1.8 else 6 if 0.35 <= g <= 3.0 else 3 if 0.15 <= g <= 6 else 0
    s["craft"] = craft_weave + craft_rigid
    s["combined"] = s["total"] + s["craft"]
    return s

def main():
    shapes = sorted(set(os.path.basename(p) for m in ["fable", "opus"]
                        for p in glob.glob(os.path.join(AB, m, "*")) if os.path.isdir(p)))
    out = []
    print("%-24s | %-32s | %-32s" % ("shape", "FABLE  struct+craft=comb (xo/knt)", "OPUS   struct+craft=comb (xo/knt)"))
    print("-" * 96)
    agg = {"fable": 0, "opus": 0, "cf": 0, "co": 0, "n": 0}
    for shp in shapes:
        f = score_one("fable", shp); o = score_one("opus", shp)
        out += [f, o]
        agg["fable"] += f["total"]; agg["opus"] += o["total"]
        agg["cf"] += f["combined"]; agg["co"] += o["combined"]; agg["n"] += 1
        print("%-24s | %3d + %2d = %3d  (xo %4.0f)      | %3d + %2d = %3d  (xo %4.0f)" % (
            shp, f["total"], f["craft"], f["combined"], f.get("xover_per_knt", 0),
            o["total"], o["craft"], o["combined"], o.get("xover_per_knt", 0)))
    print("-" * 96)
    n = max(1, agg["n"])
    print("MEAN struct(/100):  FABLE %.1f   OPUS %.1f" % (agg["fable"]/n, agg["opus"]/n))
    print("MEAN combined(/120):FABLE %.1f   OPUS %.1f   <- craft tiebreaker separates them" % (agg["cf"]/n, agg["co"]/n))
    json.dump({"scores": out, "mean_fable": agg["fable"]/n, "mean_opus": agg["opus"]/n,
               "mean_combined_fable": agg["cf"]/n, "mean_combined_opus": agg["co"]/n, "n": agg["n"]},
              open(os.path.join(AB, "ab_scores.json"), "w"), indent=1)
    print("saved", os.path.join(AB, "ab_scores.json"))

if __name__ == "__main__":
    main()
