#!/usr/bin/env python3
"""caDNAgentic design BENCHMARK — the formalized shape+prompt corpus, the design-strategy catalog,
and the harness routines that tie them together (PI 2026-07-16).

A shape CLASS says WHAT to build; a design STRATEGY says HOW. The same shape can be built several
ways, and choosing a non-default strategy is a first-class, prompt-able move (an ellipsoid as a
faceted polyhedral mesh instead of a smooth surface of revolution; a cone with a sharp apex as a
mesh instead of a truncated DNAxiS frustum). This module makes that promptable in code, not memory:

  python scripts/benchmark.py build-corpus                 # (re)build benchmark/corpus.json from ab_corpus.json + STRATEGY_MAP
  python scripts/benchmark.py resolve <shape_id> [--strategy S]   # -> concrete tool command + agent hint
  python scripts/benchmark.py strategies <shape_id>        # list primary + alternative strategies for a shape
  python scripts/benchmark.py missing <run_root>           # shapes in the corpus with < 2 designs (both models) under run_root
  python scripts/benchmark.py gen-workflow <run_root> [--only cat1,cat2] [--out FILE]   # emit an A/B workflow JS for the missing shapes

benchmark/corpus.json is the canonical benchmark (supersedes scripts/ab_corpus.json, which stays for
the old generators). benchmark/strategies.json is the strategy catalog.
"""
import json, os, sys, argparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BENCH = os.path.join(ROOT, "benchmark")
CORPUS = os.path.join(BENCH, "corpus.json")
STRATEGIES = os.path.join(BENCH, "strategies.json")
AB_CORPUS = os.path.join(ROOT, "scripts", "ab_corpus.json")

# category -> (primary_strategy, [alt_strategies]).  The alt list is what makes non-default
# renderings prompt-able (e.g. an ellipsoid ALSO buildable as a faceted mesh).
STRATEGY_MAP = {
    "rectangle":        ("raster_oxdna",   ["mesh_daedalus"]),
    "multilayer_sheet": ("raster_oxdna",   []),
    "block":            ("raster_oxdna",   []),          # square-vs-honeycomb lattice is a within-strategy variation
    "helix_bundle":     ("raster_oxdna",   []),
    "cuboid":           ("raster_oxdna",   ["mesh_daedalus"]),
    "box":              ("mesh_daedalus",  ["raster_oxdna"]),
    "featured":         ("raster_oxdna",   ["mesh_daedalus"]),
    "tube":             ("sor_dnaxis",     ["mesh_daedalus", "raster_oxdna"]),
    "sphere":           ("sor_dnaxis",     ["mesh_daedalus"]),          # sphere as an icosphere
    "ellipsoid":        ("sor_dnaxis",     ["mesh_daedalus"]),          # <- the PI's polyhedral ellipsoid
    "polyhedron":       ("mesh_daedalus",  []),
    "curved_shell":     ("sor_dnaxis",     ["mesh_daedalus"]),          # cone/dome faceted mesh -> sharp apex allowed
    "torus":            ("sor_dnaxis",     ["mesh_daedalus"]),
    "letter":           ("mesh_daedalus",  ["raster_oxdna"]),
    "organic":          ("mesh_daedalus",  []),
    "chimera":          ("chimera_splice", []),
}

# shapes where the DEFAULT strategy produced NO DESIGN / a compromised design in the fidelity run,
# so the benchmark should PREFER the alternative strategy (or note the honest limit).
NO_DESIGN_FIX = {
    "sor_cone":       {"prefer": "mesh_daedalus", "why": "DNAxiS can't route a sharp apex; a faceted mesh cone CAN have a real tip."},
    "ellip_40_20_20": {"prefer": "mesh_daedalus", "why": "prolate DNAxiS routing hangs; a faceted ellipsoid mesh routes fine."},
    "ellip_25_25_60": {"prefer": "mesh_daedalus", "why": "tall ellipsoid > ~15 rings hangs in DNAxiS; build as a scaled icosphere mesh."},
    "sphere_20nm":    {"prefer": "sor_dnaxis",    "why": "was a transient partial; retry SoR --full at the routable scale (or icosphere mesh)."},
}


def load_corpus():
    return json.load(open(CORPUS)) if os.path.isfile(CORPUS) else build_corpus(write=False)


def load_strategies():
    return json.load(open(STRATEGIES))["strategies"]


def build_corpus(write=True):
    """Promote scripts/ab_corpus.json -> benchmark/corpus.json, annotating each shape with its
    primary_strategy, alt_strategies, and any no-design-fix preference."""
    base = json.load(open(AB_CORPUS))
    out = []
    for c in base:
        prim, alts = STRATEGY_MAP.get(c["category"], ("mesh_daedalus", []))
        e = dict(c)
        e["primary_strategy"] = prim
        e["alt_strategies"] = list(alts)
        if c["id"] in NO_DESIGN_FIX:
            fx = NO_DESIGN_FIX[c["id"]]
            e["fix"] = fx
            # surface the preferred fix strategy as primary if it isn't already an option
            if fx["prefer"] not in [prim] + alts:
                e["alt_strategies"] = [fx["prefer"]] + e["alt_strategies"]
        out.append(e)
    doc = {
        "_doc": "caDNAgentic canonical design benchmark. Supersedes scripts/ab_corpus.json. Each shape "
                "names a primary_strategy and alt_strategies (see benchmark/strategies.json). Build with "
                "scripts/benchmark.py. Formalized 2026-07-16.",
        "version": "1.0",
        "n_shapes": len(out),
        "shapes": out,
    }
    if write:
        json.dump(doc, open(CORPUS, "w"), indent=1)
        print("wrote", CORPUS, "with", len(out), "shapes")
    return doc


def _corpus_shapes():
    d = load_corpus()
    return d["shapes"] if isinstance(d, dict) else d


def get_shape(shape_id):
    for s in _corpus_shapes():
        if s["id"] == shape_id:
            return s
    raise KeyError(shape_id)


def resolve(shape_id, strategy=None):
    """(shape, strategy) -> {strategy, command_template, agent_hint, limits}. Defaults to the shape's
    primary (or its no-design-fix preference)."""
    s = get_shape(shape_id)
    cat = s["catalog"] = load_strategies()
    prim = s.get("fix", {}).get("prefer") or s["primary_strategy"]
    strategy = strategy or prim
    st = cat[strategy]
    tgt = json.dumps(s.get("target", {}))
    hint = "%s  [%s]  primary=%s alts=%s. STRATEGY %s: %s Routine: %s Limits: %s" % (
        s["prompt"], s["category"], s["primary_strategy"], s.get("alt_strategies", []),
        strategy, st["summary"], st["routine"], st.get("limits", ""))
    if "fix" in s:
        hint += "  NO-DESIGN FIX: %s" % s["fix"]["why"]
    return {"shape_id": shape_id, "prompt": s["prompt"], "category": s["category"], "target": tgt,
            "strategy": strategy, "command_template": st["routine"], "agent_hint": hint,
            "fidelity_gate": st.get("fidelity_gate", "")}


def has_design(run_root, model, sid):
    d = os.path.join(run_root, model, sid)
    return os.path.isfile(os.path.join(d, "design.top")) and os.path.isfile(os.path.join(d, "design.oxdna"))


def missing(run_root, models=("fable", "opus")):
    """Shapes in the corpus that do NOT have a design for BOTH models under run_root."""
    out = []
    for s in _corpus_shapes():
        got = sum(has_design(run_root, m, s["id"]) for m in models)
        if got < len(models):
            out.append({"id": s["id"], "category": s["category"], "have": got, "need": len(models),
                        "primary_strategy": s.get("primary_strategy"), "is_fix": "fix" in s})
    return out


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("build-corpus")
    r = sub.add_parser("resolve"); r.add_argument("shape_id"); r.add_argument("--strategy")
    st = sub.add_parser("strategies"); st.add_argument("shape_id")
    m = sub.add_parser("missing"); m.add_argument("run_root")
    a = ap.parse_args()
    if a.cmd == "build-corpus":
        build_corpus()
    elif a.cmd == "resolve":
        print(json.dumps(resolve(a.shape_id, a.strategy), indent=1))
    elif a.cmd == "strategies":
        s = get_shape(a.shape_id)
        print(a.shape_id, "primary=", s.get("fix", {}).get("prefer") or s["primary_strategy"],
              " alts=", s.get("alt_strategies", []), (" FIX: " + s["fix"]["why"]) if "fix" in s else "")
    elif a.cmd == "missing":
        mm = missing(os.path.abspath(a.run_root))
        import collections
        byc = collections.Counter(x["category"] for x in mm)
        print("missing %d shapes:" % len(mm), dict(byc))
        for x in mm:
            print("  %-24s %-15s have=%d %s" % (x["id"], x["category"], x["have"], "FIX" if x["is_fix"] else ""))


if __name__ == "__main__":
    main()
