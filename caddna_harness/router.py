"""Router — generation as one bounded search over the method ledger.

route(intent) tries every APPLICABLE method (highest priority first), sweeping each method's small
param_grid, and returns the FIRST build that passes the shape-fidelity gate. A method failing (or a
build scoring WRONG) is not a dead end — the router advances to the next method, so the shape explores
the whole method space. It declares failure ONLY when the applicable ledger is exhausted, attaching the
best failed attempt. Every attempt is appended to <out_dir>/attempts.jsonl, so "failed only at
exhaustion" is auditable. Hard bounds keep it affordable: MAX_ATTEMPTS + a wall-clock budget; the inner
loop is pure subprocess + numpy (ZERO LLM — intent resolution is at most one LLM call, done upstream);
oxDNA MD is winner-only and OUTSIDE route().
"""
import os, re, json, time

from . import methods as _methods
from . import fidelity_target as _fid

MAX_ATTEMPTS = 8
WALL_BUDGET_S = 1200


# ---------------------------------------------------------------- intent
_SOR_WORDS = {"sphere": "sphere", "spherical": "sphere", "globe": "sphere", "ball": "sphere", "ellipsoid": "ellipsoid", "egg": "ellipsoid",
              "capsule": "capsule", "cone": "cone", "paraboloid": "paraboloid", "dome": "hemisphere",
              "tube": "cylinder", "cylinder": "cylinder", "vase": "vase"}
_POLY_WORDS = {"octahedron", "cube", "tetrahedron", "icosahedron", "dodecahedron", "cuboctahedron"}


def resolve_intent(prompt):
    """Deterministic keyword resolver (no LLM): prompt -> a method-agnostic intent. An LLM resolver
    (one call) can produce a richer intent; the router is identical downstream either way."""
    p = prompt.lower()
    m = re.search(r"(\d+(?:\.\d+)?)\s*nm", p)
    nm = float(m.group(1)) if m else 30.0

    # TALOS — a polyhedral wireframe whose EDGES are 6-helix bundles (arbitrary cross-section, stiff).
    # Distinct from a straight 'N-helix bundle' rod (kind='bundle'): TALOS needs a shape/wireframe.
    poly_in = next((w for w in _POLY_WORDS if w in p), None)
    is_talos = ("talos" in p) or (
        any(k in p for k in ("6-helix", "6 helix", "six-helix", "6hb", "6-hb"))
        and ("wireframe" in p or "polyhedr" in p or poly_in is not None))
    if is_talos:
        return {"kind": "talos", "shape": poly_in or "octahedron", "prompt": prompt}

    # MULTI-LAYER RING — a barrel of coaxial stacked rings (DNAxiS SoR cylinder with N layers). Guarded
    # against 'multi-layer SHEET' (a different class). N layers -> cylinder height so ~N rings stack.
    is_mlring = False
    if "sheet" not in p:
        is_mlring = (bool(re.search(r"\d+[-\s]*(?:layer|ring)s?[-\s]*(?:ring|tube|barrel|stack|cylinder)", p))
                     or "stacked ring" in p or "ring stack" in p or "multi-layer ring" in p
                     or "multilayer ring" in p or "concentric ring" in p or "ring barrel" in p)
    if is_mlring:
        nmatch = re.search(r"(\d+)\s*[- ]?(?:layer|ring)s?", p)   # 'N layers' / 'N-ring' anywhere
        nlayers = int(nmatch.group(1)) if nmatch else 5
        radius = max(8, min(22, int(round(nm / 2.5))))
        # rings ~= aspect*radius/INTERHELICAL(2nm). Clamp aspect to a SANE barrel [0.6,3.0]: a tiny
        # aspect makes a degenerate pancake the mesh fallback bloats to an impossible scaffold.
        aspect = round(min(3.0, max(0.6, 2.0 * max(2, nlayers) / radius)), 3)
        return {"kind": "sor", "shape": "cylinder", "radius": radius,
                "aspect": aspect, "layers": nlayers, "prompt": prompt}

    for w, shape in _SOR_WORDS.items():
        if w in p:
            radius = max(8, min(22, int(round(nm / 2.5))))
            return {"kind": "sor", "shape": shape, "radius": radius, "aspect": 1.0, "prompt": prompt}
    for w in _POLY_WORDS:
        if w in p:
            return {"kind": "polyhedron", "shape": w, "prompt": prompt}
    # 2D planar GLYPH (native PERDIX): only when an actual character is named (letter 'A', glyph X) —
    # a generic "flat panel"/"planar sheet" is NOT a glyph, so it must not default to a letter and pass.
    gm = re.search(r"letter\s*['\"]?([A-Za-z0-9])['\"]?", prompt) \
        or re.search(r"(?:glyph|character)\s*['\"]?([A-Za-z0-9])['\"]?", prompt)
    if gm:
        return {"kind": "wireframe2d", "glyph": gm.group(1).upper(), "prompt": prompt}
    if "helix" in p and ("bundle" in p or "hb" in p):     # 'a 6-helix bundle, 84 bp' -> native cadnano bundle
        hm = re.search(r"(\d+)\s*[- ]?helix", p) or re.search(r"(\d+)\s*hb", p)
        lm = re.search(r"(\d+)\s*(?:bp|bps|base)", p)
        return {"kind": "bundle", "helices": int(hm.group(1)) if hm else 6,
                "length_bp": int(lm.group(1)) if lm else 84, "prompt": prompt}
    if any(w in p for w in ("block", "slab", "solid", "brick", "lattice")):
        return {"kind": "lattice", "helix_len": 63, "prompt": prompt}
    return {"kind": "unknown", "prompt": prompt}


def _fidelity_target(intent):
    """Map the intent to a fidelity target (build_target). SoR -> revolve; polyhedron/mesh -> the
    routed/synthesized .ply; unknown -> None (score() returns LOW_CONFIDENCE)."""
    k = intent.get("kind")
    if k == "sor":
        return _fid.build_target({"kind": "sor", "shape": intent.get("shape", "sphere"),
                                  "aspect": intent.get("aspect", 1.0)})
    if k in ("mesh", "polyhedron", "talos"):
        # target = the same .ply the mesh methods route (synthesized once, reused)
        return None  # filled per-attempt below (the winner's own routed target)
    if k == "wireframe2d":
        return _fid.build_target({"kind": "wireframe2d", "glyph": intent.get("glyph", "A")})
    return None


# named scaffolds -> length in nt (the max the design's single scaffold strand may reach)
SCAFFOLDS = {"m13": 7249, "m13mp18": 7249, "p7249": 7249, "p7308": 7308, "p7560": 7560,
             "p8064": 8064, "p8634": 8634, "p8100": 8100, "p2873": 2873}


def parse_scaffold(s):
    """'p8064' | 'p8064 (8064 nt)' | '8064' | 8064 -> 8064; unknown/blank -> None."""
    if s is None or s == "":
        return None
    if isinstance(s, (int, float)):
        return int(s)
    key = str(s).strip().lower()
    if key in SCAFFOLDS:
        return SCAFFOLDS[key]
    digits = "".join(ch for ch in key if ch.isdigit())
    return int(digits) if digits else None


def _passes(build, verdict, target, scaffold_max=None):
    """A build passes iff it exists, FITS the scaffold budget (if one is set), AND (no target to judge
    OR the gate says OK). A crisp SoR OK and a coarse mesh OK both count; WRONG/LOW_CONFIDENCE/ERR and
    over-budget scaffolds do not — an over-budget build is not accepted, so the router keeps trying
    coarser parameters to scale it down to fit."""
    if not (build and build.ok):
        return False
    if scaffold_max and build.scaffold_nt and build.scaffold_nt > scaffold_max:
        return False                      # too big for the chosen scaffold -> reject, try coarser
    if target is None:
        return True                       # nothing to verify against -> accept, flagged low-confidence
    return (verdict or {}).get("verdict") == "OK"


def route(intent, out_dir=None, max_attempts=MAX_ATTEMPTS, wall_budget=WALL_BUDGET_S, log=print):
    """Route an intent (dict) through the method ledger. Returns a RouteResult dict."""
    if isinstance(intent, str):
        intent = resolve_intent(intent)
    out_dir = out_dir or os.path.join("/tmp", "route_%d" % int(time.time()))
    os.makedirs(out_dir, exist_ok=True)
    ledger = os.path.join(out_dir, "attempts.jsonl")
    t0 = time.time()
    target = _fidelity_target(intent)
    scaffold_max = parse_scaffold(intent.get("scaffold_max"))
    over_budget = []                      # scaffold sizes rejected for exceeding scaffold_max
    ms = _methods.applicable_methods(intent)
    if not ms:
        return {"ok": False, "exhausted": True, "reason": "no applicable method for kind=%r" % intent.get("kind"),
                "intent": intent, "attempts": 0}

    n = 0
    best = None
    tried = []
    for method in ms:
        if method.name not in tried:
            tried.append(method.name)
        for params in method.param_grid(intent):
            if n >= max_attempts or (time.time() - t0) > wall_budget:
                log("[route] budget reached (%d attempts, %.0fs)" % (n, time.time() - t0))
                return _result(False, None, best, tried, n, intent, exhausted=False,
                               scaffold_max=scaffold_max, over_budget=over_budget)
            n += 1
            adir = os.path.join(out_dir, "attempt_%02d_%s" % (n, method.name))
            os.makedirs(adir, exist_ok=True)
            build = method.emit(intent, params, adir)
            # for mesh/polyhedron intents the target is the .ply that was routed for this attempt
            atarget = target
            if atarget is None and intent.get("kind") in ("mesh", "polyhedron", "talos"):
                ply = os.path.join(adir, "target.ply")
                if os.path.exists(ply):
                    atarget = _fid.build_target({"kind": "mesh", "ply": ply})
            verdict = _fid.score(build.oxdna, atarget) if build.ok else {"verdict": "NO_DESIGN"}
            row = {"n": n, "method": method.name, "params": params, "wall_s": round(time.time() - t0, 1),
                   "build": {"ok": build.ok, "n_nt": build.n_nt, "scaffold_nt": build.scaffold_nt,
                             "note": build.note[:160]},
                   "verdict": verdict}
            with open(ledger, "a") as f:
                f.write(json.dumps(row, default=str) + "\n")
            if scaffold_max and build.ok and build.scaffold_nt and build.scaffold_nt > scaffold_max:
                over_budget.append(build.scaffold_nt)
                log("[route] #%d %-16s scaffold %d > budget %d — scaling down"
                    % (n, method.name, build.scaffold_nt, scaffold_max))
            log("[route] #%d %-16s %s -> %s" % (n, method.name, params,
                (verdict.get("verdict") if build.ok else "NO_DESIGN")))
            if _passes(build, verdict, atarget, scaffold_max):
                return _result(True, {"method": method.name, "tool": method.tool, "params": params,
                                      "design_dir": build.design_dir, "oxdna": build.oxdna, "top": build.top,
                                      "n_nt": build.n_nt, "scaffold_nt": build.scaffold_nt,
                                      "fidelity": verdict, "low_confidence": atarget is None,
                                      "scaffold_max": scaffold_max},
                               best, tried, n, intent, exhausted=False, scaffold_max=scaffold_max,
                               over_budget=over_budget)
            # track best failed by iou/chamfer for the honest "exhausted" report
            score = verdict.get("iou")
            if score is not None and (best is None or score > best.get("iou", -1)):
                best = {"method": method.name, "params": params, "design_dir": build.design_dir,
                        "n_nt": build.n_nt, "iou": score, "verdict": verdict.get("verdict")}
    return _result(False, None, best, tried, n, intent, exhausted=True,
                   scaffold_max=scaffold_max, over_budget=over_budget)


def _result(ok, winner, best, tried, n, intent, exhausted, scaffold_max=None, over_budget=None):
    out = {"ok": ok, "n_attempts": n, "methods_tried": tried, "exhausted": exhausted, "intent": intent}
    if scaffold_max:
        out["scaffold_max"] = scaffold_max
    if ok:
        out["winner"] = winner
    else:
        out["best_failed"] = best
        if scaffold_max and over_budget:
            out["reason"] = ("no build fit the %d-nt scaffold budget — smallest was %d nt; even the "
                             "coarsest resolution exceeds it (pick a longer scaffold or a smaller shape)"
                             % (scaffold_max, min(over_budget)))
        else:
            out["reason"] = "ledger exhausted (%d attempts across %s), no fidelity-passing build" % (n, tried) \
                if exhausted else "budget reached before exhaustion"
    return out
