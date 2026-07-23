#!/usr/bin/env python3
"""Select 50 random + 50 most-novel renderable structures from the campaign archive.

Molecular-model only: every pick must have an as-built oxDNA conf (chimera.oxdna+top)
or an MD-relaxed conf. Writes two JSON manifests consumed by collage_render.py.

Novelty = shape-signature rarity. The archive is 95% saturated `auto_#` platonic
solids; the genuinely novel exploration lives in the long tail of distinct
shape signatures (chimera splices, SoR vessels, goldberg meshes, batteries,
letters, topologies). We pick 50 maximally-distinct signatures, preferring
MD-validated (STABLE) and structurally extreme (large n_nt) representatives.
"""
import json, os, glob, re, collections, random

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ITER = os.path.join(ROOT, "experiments", "chimera_v0", "iterations")
OUT = os.path.join(ROOT, "experiments", "chimera_v0", "figures", "mol")
os.makedirs(OUT, exist_ok=True)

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

def conf_for(d):
    """Prefer MD-relaxed conf; fall back to as-built. Returns (top, conf) or (None,None)."""
    relax = os.path.join(d, "md_pi", "relax_last.conf")
    itop = os.path.join(d, "md_pi", "init.top")
    if os.path.exists(relax) and os.path.exists(itop):
        return itop, relax
    top = os.path.join(d, "chimera.top")
    ox = os.path.join(d, "chimera.oxdna")
    if os.path.exists(top) and os.path.exists(ox):
        return top, ox
    return None, None

def sig(n):
    s = re.sub(r"_v\d+", "", n)
    s = re.sub(r"\d+", "#", s)
    s = re.sub(r"_[a-z0-9]{5,7}$", "_H", s)
    return s

VERDICT_RANK = {"STABLE": 3, "MARGINAL": 2, "NOT_RUN": 1, "UNSTABLE": 0, None: 1}

def main():
    meta = load_meta()
    renderable = []
    for d in glob.glob(os.path.join(ITER, "*")):
        if not os.path.isdir(d):
            continue
        n = os.path.basename(d)
        top, conf = conf_for(d)
        if top:
            renderable.append((n, d, top, conf))
    print("renderable structures:", len(renderable))

    # --- 50 random (seeded uniform sample over the whole population) ---
    rng = random.Random(20260624)
    rand = rng.sample(renderable, 50)

    # --- 50 most novel (one representative per rarest distinct signature) ---
    by_sig = collections.defaultdict(list)
    for n, d, top, conf in renderable:
        by_sig[sig(n)].append((n, d, top, conf))
    sig_freq = {s: len(v) for s, v in by_sig.items()}

    def best_rep(items):
        # within a signature, prefer MD-validated then largest n_nt then has relaxed conf
        def key(it):
            n, d, top, conf = it
            r = meta.get(n, {})
            relaxed = 1 if conf.endswith("relax_last.conf") else 0
            return (VERDICT_RANK.get(r.get("verdict"), 1), relaxed, r.get("n_nt") or 0)
        return max(items, key=key)

    # exclude the saturated auto_# bucket from "novel"
    sigs = [s for s in by_sig if not s.startswith("auto_")]
    # rank: rarest signature first; tie-break by best representative's verdict/size
    def sig_key(s):
        rep = best_rep(by_sig[s])
        r = meta.get(rep[0], {})
        return (sig_freq[s], -VERDICT_RANK.get(r.get("verdict"), 1), -(r.get("n_nt") or 0))
    sigs.sort(key=sig_key)
    novel = [best_rep(by_sig[s]) for s in sigs[:50]]

    def pack(items, tag):
        out = []
        for n, d, top, conf in items:
            r = meta.get(n, {})
            out.append({
                "name": n, "dir": d, "top": top, "conf": conf,
                "family": r.get("family"), "n_nt": r.get("n_nt"),
                "verdict": r.get("verdict"), "sig": sig(n),
                "relaxed": conf.endswith("relax_last.conf"),
            })
        p = os.path.join(OUT, "selection_%s.json" % tag)
        json.dump(out, open(p, "w"), indent=1)
        print("wrote", p, "(%d)" % len(out))
        return out

    rsel = pack(rand, "random")
    nsel = pack(novel, "novel")

    print("\n=== NOVEL picks (sig | freq | verdict | n_nt) ===")
    for it in nsel:
        print("  %-40s f=%-5d %-8s %s" % (it["sig"][:40], sig_freq[it["sig"]],
                                          it["verdict"], it["n_nt"]))
    print("\n=== RANDOM family mix ===")
    fam = collections.Counter(it["sig"].split("_")[0] for it in rsel)
    for k, v in fam.most_common():
        print("  %4d %s" % (v, k))

if __name__ == "__main__":
    main()
