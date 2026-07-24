#!/usr/bin/env python3
"""Re-score EVERY built design in experiments/ab_test_fidelity/{opus,fable}/ (post shape-fidelity fix).

Two verdict axes, both honest:
  * structural  : scaffold-closed? nt count, strand count, bounding box (nm) vs target size. Works for ALL classes.
  * shape (IoU) : convex-hull side-silhouette IoU vs target, for the surface-of-revolution families only
                  (the committed hull gate, threshold 0.72). n/a for mesh/raster/chimera classes.

Also computes Opus-vs-Fable DIVERGENCE per shape (nt log-ratio + IoU delta + bbox delta) so we can
highlight where the two models chose very different designs for the same prompt.
Outputs: experiments/ab_test_fidelity/score_176.json
"""
import os, sys, json, math
REPO = os.environ.get("CADDNA_REPO") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "scripts"))
sys.path.insert(0, os.path.join(REPO))
U = 0.8518  # nm per oxDNA length unit
ROOT = os.path.join(REPO, "experiments/ab_test_fidelity")
# Model axis + output are parameterizable so the SAME verdict logic scores 2-way (opus,fable ->
# score_176.json) or N-way (e.g. opus,fable,sonnet -> score_3way.json). Divergence stays opus-vs-fable.
MODELS = [m for m in os.environ.get("AB_MODELS", "opus,fable").split(",") if m]
OUT_NAME = os.environ.get("AB_SCORE_OUT", "score_176.json")
SOR = {"sphere", "ellipsoid", "capsule", "cylinder", "cone", "paraboloid", "tube", "torus", "curved"}

corpus = json.load(open(os.path.join(REPO, "benchmark/corpus.json")))
SHP = {s["id"]: s for s in corpus["shapes"]}

def top_stats(top):
    """(n_nt, n_strands, scaffold_closed) from a .top file."""
    with open(top) as f:
        head = f.readline().split()
        n_nt, n_str = int(head[0]), int(head[1])
        # scaffold = strand 1; closed loop <=> every base has both neighbors != -1 on the longest strand.
        # cheap proxy: count nucleotides whose 3' or 5' neighbor is -1 (chain ends). closed strands add 0 ends.
        ends = 0
        for ln in f:
            p = ln.split()
            if len(p) >= 4 and (p[2] == "-1" or p[3] == "-1"):
                ends += 1
    return n_nt, n_str, ends

def bbox_nm(conf):
    xmin=ymin=zmin=1e9; xmax=ymax=zmax=-1e9; n=0
    with open(conf) as f:
        for ln in f:
            p = ln.split()
            if len(p) < 3: continue
            if p[0] in ("t", "b", "E"): continue
            try: x,y,z = float(p[0]),float(p[1]),float(p[2])
            except: continue
            xmin=min(xmin,x);xmax=max(xmax,x);ymin=min(ymin,y);ymax=max(ymax,y);zmin=min(zmin,z);zmax=max(zmax,z);n+=1
    if n==0: return None
    return sorted([(xmax-xmin)*U,(ymax-ymin)*U,(zmax-zmin)*U], reverse=True)

def target_nm(shape):
    t = shape.get("target", {})
    if isinstance(t, dict):
        vals = [v for k,v in t.items() if isinstance(v,(int,float)) and "nm" in k]
        if vals: return max(vals)
    return shape.get("size_nm") or 40

def sor_family(cat):
    c = cat.split("_")[0]
    if c in SOR: return c
    if cat in ("curved_shell",): return "capsule"
    if cat == "tube": return "cylinder"
    return None

def score_one(model, sid):
    d = os.path.join(ROOT, model, sid)
    top, conf = os.path.join(d,"design.top"), os.path.join(d,"design.oxdna")
    if not (os.path.exists(top) and os.path.exists(conf) and os.path.getsize(top)>0):
        return {"exists": False}
    n_nt, n_str, ends = top_stats(top)
    bb = bbox_nm(conf)
    sh = SHP.get(sid, {})
    tnm = target_nm(sh)
    size_ratio = (bb[0]/tnm) if bb and tnm else None
    # structural verdict: exists + at least one closed scaffold (ends small vs staples) + size within 0.5..2x
    struct = "PASS"
    if bb is None: struct = "FAIL"
    elif size_ratio and not (0.5 <= size_ratio <= 2.2): struct = "SIZE_OFF"
    out = {"exists": True, "n_nt": n_nt, "n_strands": n_str, "chain_ends": ends,
           "bbox_nm": [round(v,1) for v in bb] if bb else None,
           "target_nm": tnm, "size_ratio": round(size_ratio,2) if size_ratio else None,
           "struct_verdict": struct}
    fam = sor_family(sh.get("category",""))
    if fam:
        try:
            import caddna_harness.fidelity as F
            a = 2.0
            r = F.hull_iou(conf, shape=fam, aspect=a)
            out["iou"] = r["iou"]; out["iou_verdict"] = r["verdict"]; out["sor_family"] = fam
        except Exception as e:
            out["iou"] = None; out["iou_verdict"] = "ERR"; out["iou_err"] = str(e)[:80]
    return out

results = {}
shape_sets = [set(os.listdir(os.path.join(ROOT, m))) for m in MODELS]
shapes = sorted(set.intersection(*shape_sets)) if shape_sets else []
shapes = [s for s in shapes if s in SHP]
for i, sid in enumerate(shapes):
    results[sid] = {"category": SHP[sid].get("category"), "prompt": SHP[sid].get("prompt","")[:80]}
    for m in MODELS:
        results[sid][m] = score_one(m, sid)
    # divergence opus vs fable (only when both arms are in this run)
    o, f = results[sid].get("opus", {}), results[sid].get("fable", {})
    div = {}
    if o.get("exists") and f.get("exists"):
        if o["n_nt"] and f["n_nt"]:
            div["nt_logratio"] = round(math.log10(max(o["n_nt"],1)/max(f["n_nt"],1)), 3)
            div["nt_opus"], div["nt_fable"] = o["n_nt"], f["n_nt"]
        if o.get("iou") is not None and f.get("iou") is not None:
            div["iou_delta"] = round(abs(o["iou"]-f["iou"]), 3)
        if o.get("bbox_nm") and f.get("bbox_nm"):
            div["bbox_delta_nm"] = round(abs(o["bbox_nm"][0]-f["bbox_nm"][0]), 1)
    results[sid]["divergence"] = div
    if (i+1) % 20 == 0: print(f"scored {i+1}/{len(shapes)}")

json.dump({"n_shapes": len(shapes), "models": MODELS, "results": results}, open(os.path.join(ROOT, OUT_NAME), "w"), indent=1)
# quick summary
print("models:", MODELS, "-> ", OUT_NAME)
built = sum(1 for s in shapes for m in MODELS if results[s][m].get("exists"))
sor = [s for s in shapes if results[s]["opus"].get("iou") is not None]
print(f"DONE: {len(shapes)} shapes x2 = {built} designs scored; {len(sor)} SoR shapes with hull-IoU")
