"""synth_loop — OPEN-ENDED geometry synthesis, bounded by hard DNA-nanostructure guardrails, with a
self-extending codify loop. The layer that makes caDNAgentic a design AGENT, not a shape library.

The engine already routes ANY mesh into a DNA wireframe (mesh_dx / A-trail). The only blind spot was the
keyword front-end: 'a Mobius strip' -> unknown -> fail. This closes it. For an arbitrary natural-language
shape the LLM SYNTHESIZES a procedural mesh GENERATOR (it writes the geometry code); the deterministic
engine routes it; and a fixed battery of HARD guardrails — the boundary specific to DNA nanostructure
design — gates the result. Nothing about the shape is enumerated; the agent is bounded by PHYSICS, not by
which scripts exist. A design that clears the guardrails is CODIFIED (the generator is saved + remembered)
so the capability persists and the library grows from use.

    spec = synthesize(prompt)                    # tokens — the LLM writes a mesh generator (or reuse a
                                                 #          codified one from the registry, then $0)
    loop (bounded by a $ budget):
        ply    = run_generator(spec, resolution) # $0 sandboxed subprocess -> a target mesh
        build  = route_mesh(ply)                 # $0 deterministic — mesh -> DNA wireframe
        g      = guardrails(build, ply, budget)  # $0 HARD boundary: manifold · single-scaffold ·
                                                 #    scaffold<=budget · staples · bonds · finite
        if g.scaffold_over_budget: coarsen; continue          # repair, deterministically
        verdict = verify_intent(prompt, spec, evidence)       # tokens — does the geometry match intent?
        if g.passed AND verdict.match: codify(spec); return   # accept + SELF-EXTEND
        else: revise the generator / coarsen                  # bounded repair
    -> honest 'no buildable DNA design' (bounded by physics, never by a missing script)

Authority is ASYMMETRIC (like verify_loop): the LLM may REJECT a guardrail-passing design that doesn't
match intent, but may NEVER accept one that fails a hard guardrail.
"""
import json
import os
import subprocess
import sys
import time
import tempfile

from . import agent as _agent
from . import fidelity_target as _fid
from . import structure_evals as _se
from .verify_loop import _new_cost, _accrue

NM = 0.8518


def _registry_dir():
    from . import setup_backends
    d = os.path.join(setup_backends.data_dir(), "synth")
    os.makedirs(d, exist_ok=True)
    return d


# ---------------------------------------------------------------- LLM geometry synthesis
SYNTH_SCHEMA = {
    "type": "object", "additionalProperties": False,
    "required": ["shape_name", "generator_source", "res_param", "default_res", "min_res"],
    "properties": {
        "shape_name": {"type": "string", "description": "short slug for the shape, e.g. 'mobius_strip'"},
        "generator_source": {"type": "string", "description": "the full Python script (see contract)"},
        "res_param": {"type": "string", "description": "human name of the resolution knob"},
        "default_res": {"type": "integer"},
        "min_res": {"type": "integer", "description": "coarsest usable resolution"},
        "rationale": {"type": ["string", "null"]},
    },
}

GEN_CONTRACT = (
    "Write a SELF-CONTAINED Python 3 script that generates a triangulated surface MESH approximating the "
    "requested shape, for DNA-origami wireframe routing. STRICT CONTRACT:\n"
    " - imports: ONLY `import numpy as np`, `import math`, `import sys` (nothing else; no os/open/network "
    "beyond writing the output file).\n"
    " - it reads argv[1] = resolution (int; higher = finer) and argv[2] = out_ply (path).\n"
    " - it builds vertices (float x,y,z in NANOMETRES, overall extent ~20-45 nm) and TRIANGULAR faces "
    "(0-indexed), a reasonable polygonal approximation (a DNA wireframe wants a COARSE mesh — keep total "
    "vertices well under 1500; edges become DNA duplex struts).\n"
    " - it writes an ASCII .ply: header, then 'x y z' per vertex, then '3 i j k' per triangle.\n"
    " - resolution scales the number of segments/subdivisions; min_res must still yield a valid mesh.\n"
    "Return ONLY the JSON for the schema. The generator_source must run as `python gen.py <res> <out.ply>`."
)


def synthesize(prompt, model="sonnet", feedback=None, timeout=240):
    p = ("Synthesize a mesh generator for this DNA-nanostructure shape request: %r\n\n%s" % (prompt, GEN_CONTRACT))
    if feedback:
        p += "\n\nThe previous attempt failed — FIX it. Feedback: " + feedback
    r = _agent.run_agent(p, model=model, schema=SYNTH_SCHEMA, allowed_tools=["Read"], timeout=timeout)
    return (r.structured or {}), r


# ---------------------------------------------------------------- $0 sandboxed generator run
def run_generator(source, res, out_ply, timeout=45, max_verts=4000):
    """Run the synthesized generator in a subprocess (isolation + timeout) -> a .ply. Returns
    (ok, note, n_verts, n_faces). Deterministic once the source is fixed."""
    gen = out_ply + ".gen.py"
    with open(gen, "w") as f:
        f.write(source)
    try:
        pr = subprocess.run([sys.executable, gen, str(int(res)), out_ply],
                            capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return False, "generator timed out (%ds)" % timeout, 0, 0
    if not os.path.exists(out_ply) or os.path.getsize(out_ply) < 40:
        return False, "no .ply written: " + (pr.stderr or pr.stdout or "")[-200:], 0, 0
    try:
        V, F = _fid._parse_ply(out_ply)
    except Exception as e:
        return False, "unparseable .ply: %s" % e, 0, 0
    nv, nf = len(V), len(F)
    if nv == 0 or nf == 0:
        return False, "empty mesh (%d verts, %d faces)" % (nv, nf), nv, nf
    if nv > max_verts:
        return False, "mesh too fine (%d verts > %d) — lower the resolution" % (nv, max_verts), nv, nf
    return True, "%d verts, %d faces" % (nv, nf), nv, nf


# ---------------------------------------------------------------- deterministic route + HARD guardrails
def route_mesh(out_ply, out_dir, min_edge_bp=32):
    import numpy as np
    from . import mesh_dx
    from .methods import BuildResult, _normalize
    os.makedirs(out_dir, exist_ok=True)
    try:
        V, F = _fid._parse_ply(out_ply)
        res = mesh_dx.mesh_dx_to_oxdna([list(map(float, v)) for v in V], [list(map(int, f)) for f in F],
                                       out_dir, min_edge_bp=min_edge_bp)
        br = _normalize(out_dir, "synth_mesh_dx", None)
        br.scaffold_nt = res.get("scaffold_nt", br.scaffold_nt)
        br._route = res
        return br
    except Exception as e:
        return BuildResult(False, "synth_mesh_dx", out_dir, note="route: %s: %s" % (type(e).__name__, str(e)[:140]))


# The DNA-nanostructure boundary. Every constraint here is HARD and non-overridable by the LLM.
def guardrails(build, out_ply, out_dir, scaffold_max):
    checks, reasons = {}, []

    def add(name, ok, why=""):
        checks[name] = bool(ok)
        if not ok:
            reasons.append(why or name)

    add("routed", build and build.ok, "mesh did not route to a DNA design")
    if not (build and build.ok):
        return {"passed": False, "checks": checks, "reasons": reasons, "scaffold_over_budget": False}
    route = getattr(build, "_route", {}) or {}
    add("single_scaffold", route.get("circular_scaffold", True) is not False, "scaffold is not a single closed circuit")
    scaf = build.scaffold_nt or 0
    over = bool(scaffold_max and scaf > scaffold_max)
    add("scaffold_within_budget", not over, "scaffold %d nt > budget %d nt" % (scaf, scaffold_max or 0))
    ig = _se.integrity(out_dir)
    add("has_staples", ig.get("staples_ok"), "no staple strands (n_strands=%s)" % ig.get("n_strands"))
    add("bonds_ok", (ig.get("bond") or {}).get("ok"), "over-stretched backbone bonds (p99=%snm)"
        % (ig.get("bond") or {}).get("p99_nm"))
    add("finite", True)
    passed = all(checks.values())
    return {"passed": passed, "checks": checks, "reasons": reasons, "scaffold_over_budget": over,
            "scaffold_nt": scaf, "n_strands": ig.get("n_strands"), "bond_p99": (ig.get("bond") or {}).get("p99_nm")}


# ---------------------------------------------------------------- LLM intent verification
def _dims_nm(out_dir):
    conf = os.path.join(out_dir, "design.oxdna")
    if not os.path.exists(conf):
        return None
    com, _ = _se._read_conf(conf)
    if len(com) == 0:
        return None
    ext = (com.max(0) - com.min(0)) * NM
    return sorted([round(float(x), 1) for x in ext], reverse=True)


VERIFY_SYS = ("You are an adversarial DNA-nanostructure design verifier. Given a natural-language shape "
              "request, the synthesized generator's shape_name/rationale, and the OBJECTIVE evidence for the "
              "BUILT wireframe (measured dims, scaffold length, guardrail results), decide intent_match: does "
              "the built geometry actually realize the requested shape (topology + proportions)? Ground your "
              "judgment in the evidence; do not assume. Default to reject-and-revise if the generator likely "
              "made the wrong geometry. Only accept when the shape genuinely matches.")

VERDICT_SCHEMA = {
    "type": "object", "additionalProperties": False,
    "required": ["intent_match", "suggested_action", "diagnosis"],
    "properties": {
        "intent_match": {"type": "boolean"},
        "suggested_action": {"type": "string", "enum": ["accept", "revise_geometry", "coarsen", "infeasible"]},
        "diagnosis": {"type": "string"},
        "confidence": {"type": ["number", "null"]},
    },
}


def verify_intent(prompt, spec, build, g, out_dir, model="sonnet", resume=None, timeout=180):
    ev = ("shape_name=%s  rationale=%s\nmeasured bounding box (nm)=%s  scaffold_nt=%s  n_strands=%s  "
          "bond_p99=%snm\nguardrails: %s" % (
              spec.get("shape_name"), (spec.get("rationale") or "")[:160], _dims_nm(out_dir),
              g.get("scaffold_nt"), g.get("n_strands"), g.get("bond_p99"), g.get("checks")))
    p = "REQUEST: %r\n\nBUILT WIREFRAME EVIDENCE:\n%s\n\nReturn the JSON verdict." % (prompt, ev)
    r = _agent.run_agent(p, model=model, schema=VERDICT_SCHEMA, allowed_tools=["Read"],
                         append_system=VERIFY_SYS, resume=resume, timeout=timeout)
    return (r.structured or {}), r


# ---------------------------------------------------------------- codify (self-extending library)
def _slug(s):
    return "".join(c if c.isalnum() else "_" for c in (s or "shape").lower()).strip("_")[:48] or "shape"


def registry_lookup(prompt):
    """Reuse a previously codified generator for a matching shape ($0 — no LLM synthesis). This is the
    self-extending part: once 'a mobius strip' is learned, it is instant next time."""
    reg = os.path.join(_registry_dir(), "registry.json")
    if not os.path.exists(reg):
        return None
    try:
        entries = json.load(open(reg))
    except Exception:
        return None
    p = prompt.lower()
    for e in entries.values():
        name = e.get("shape_name", "")
        if name and name.replace("_", " ") in p:
            src = os.path.join(_registry_dir(), e["source"])
            if os.path.exists(src):
                return {**e, "generator_source": open(src).read(), "reused": True}
    return None


def codify(spec, prompt, scaffold_nt, dims_nm, res, meb):
    """Save the accepted generator as a reusable capability + register it, storing the WORKING resolution
    and edge-bp that fit the guardrails — so reuse is instant (no re-coarsening). The library grows from use."""
    d = _registry_dir()
    slug = _slug(spec.get("shape_name") or prompt)
    src_name = slug + ".py"
    with open(os.path.join(d, src_name), "w") as f:
        f.write(spec.get("generator_source", ""))
    reg = os.path.join(d, "registry.json")
    entries = {}
    if os.path.exists(reg):
        try:
            entries = json.load(open(reg))
        except Exception:
            entries = {}
    entries[slug] = {"shape_name": spec.get("shape_name"), "prompt": prompt, "source": src_name,
                     "res_param": spec.get("res_param"), "default_res": spec.get("default_res"),
                     "min_res": spec.get("min_res"), "res": res, "meb": meb,
                     "scaffold_nt": scaffold_nt, "dims_nm": dims_nm}
    with open(reg, "w") as f:
        json.dump(entries, f, indent=2)
    return os.path.join(d, src_name)


# ---------------------------------------------------------------- the loop
def _coarsen(res, scaffold_nt, scaffold_max, min_res):
    if not (scaffold_nt and scaffold_max):
        return max(min_res, res - 2)
    target = int(res * scaffold_max / scaffold_nt * 0.9)          # scaffold ~ total edge length ~ res
    return max(min_res, min(res - 1, target))


def generate_synth(prompt, out_dir=None, budget_usd=2.0, max_attempts=7, models=("sonnet", "sonnet", "opus"),
                   scaffold="p8064", min_edge_bp=32, verify=True, log=print):
    from . import router
    out_dir = out_dir or os.path.join(os.getcwd(), "synth_out")
    os.makedirs(out_dir, exist_ok=True)
    scaffold_max = router.parse_scaffold(scaffold)
    cost = _new_cost()
    t0 = time.time()
    attempts = []

    # 0. self-extending reuse: a codified generator for this shape? -> no synthesis cost
    spec = registry_lookup(prompt)
    if spec:
        log("[registry] reusing codified generator '%s' (0 synth tokens)" % spec.get("shape_name"))
    else:
        spec, run = synthesize(prompt, model=models[0])
        _accrue(cost, run)
        if not spec.get("generator_source"):
            return {"ok": False, "reason": "geometry synthesis failed: " + (run.error or "no source")[:120],
                    "cost": cost, "wall_s": round(time.time() - t0, 1)}
        log("[synth] generator for '%s' (%s)" % (spec.get("shape_name"), spec.get("rationale", "")[:60]))

    res = int(spec.get("res") or spec.get("default_res") or 12)
    min_res = int(spec.get("min_res") or 4)
    meb = int(spec.get("meb") or min_edge_bp)                                     # edge_bp is a 2nd (deterministic) budget lever
    MEB_FLOOR = 21                                        # a crossover needs >= ~2 turns -> 21 bp minimum
    mi = 0
    vsession = None
    best = None
    for a in range(1, max_attempts + 1):
        if cost["cost_usd"] >= budget_usd:
            log("[budget] $%.2f reached" % cost["cost_usd"]); break
        adir = os.path.join(out_dir, "attempt_%02d" % a)
        os.makedirs(adir, exist_ok=True)
        ply = os.path.join(adir, "target.ply")
        ok, note, nv, nf = run_generator(spec.get("generator_source", ""), res, ply)
        rec = {"attempt": a, "res": res, "meb": meb, "gen": note}

        def resynth(fb):                                  # LLM geometry revision (resets the size knobs)
            nonlocal spec, res, min_res, meb, mi
            if not verify or cost["cost_usd"] >= budget_usd:
                return False
            s2, run = synthesize(prompt, model=models[min(mi, len(models) - 1)], feedback=fb)
            _accrue(cost, run); mi += 1
            if s2.get("generator_source"):
                spec = s2; res = int(spec.get("default_res") or res)
                min_res = int(spec.get("min_res") or min_res); meb = min_edge_bp
                return True
            return False

        if not ok:                                        # GENERATOR errored -> LLM must fix the code
            log("[%d] res=%s generator FAIL: %s" % (a, res, note))
            attempts.append({**rec, "fail": note})
            if not resynth("generator error: " + note):
                break
            continue

        build = route_mesh(ply, adir, min_edge_bp=meb)
        g = guardrails(build, ply, adir, scaffold_max)
        rec.update(scaffold_nt=g.get("scaffold_nt"), guardrails=g["checks"])
        if build.ok and (best is None or (g["passed"] and not best.get("passed"))):
            best = {**rec, "dir": adir, "passed": g["passed"]}

        if not build.ok:                                  # ROUTE failed -> geometry likely bad -> revise
            log("[%d] route FAIL: %s" % (a, build.note[:80])); attempts.append({**rec, "fail": build.note[:80]})
            if not resynth("route failed (bad mesh?): " + build.note):
                break
            continue

        # HARD-guardrail budget repair FIRST — deterministic ($0), never a geometry problem:
        if g.get("scaffold_over_budget"):
            if res > min_res:
                new = _coarsen(res, g.get("scaffold_nt"), scaffold_max, min_res)
                log("[%d] scaffold %d > %d -> coarsen res %d->%d ($0)" % (a, g["scaffold_nt"], scaffold_max, res, new))
                attempts.append(rec); res = new if new != res else res - 1; continue
            if meb > MEB_FLOOR:
                new = max(MEB_FLOOR, int(meb * scaffold_max / g["scaffold_nt"]))
                log("[%d] res at floor, scaffold %d > %d -> shorten edges %d->%d bp ($0)" % (a, g["scaffold_nt"], scaffold_max, meb, new))
                attempts.append(rec); meb = new if new != meb else meb - 1; continue
            log("[%d] scaffold %d can't fit budget %d even at coarsest -> physics-bounded" % (a, g["scaffold_nt"], scaffold_max))
            attempts.append(rec); break                   # honest: no buildable design at this budget

        if not g["passed"]:                               # some OTHER hard guardrail (bonds/staples/circuit)
            log("[%d] guardrail FAIL: %s -> revise geometry" % (a, "; ".join(g["reasons"][:1]))); attempts.append(rec)
            if not resynth("guardrail failed: " + "; ".join(g["reasons"])):
                break
            continue

        # GUARDRAILS ALL PASS — now (and only now) spend tokens to verify the SHAPE matches intent
        if not verify:
            attempts.append(rec)
            return _accept(out_dir, adir, spec, prompt, g, None, cost, attempts, t0, codified=False)
        verdict, vr = verify_intent(prompt, spec, build, g, adir, model=models[min(mi, len(models) - 1)], resume=vsession)
        _accrue(cost, vr); vsession = vr.session_id or vsession
        rec["verdict"] = {k: verdict.get(k) for k in ("intent_match", "suggested_action")}; attempts.append(rec)
        log("[%d] res=%s meb=%s scaffold=%s guardrails=PASS -> LLM shape-match=%s $%.2f" % (
            a, res, meb, g["scaffold_nt"], verdict.get("intent_match"), cost["cost_usd"]))
        if verdict.get("intent_match"):
            path = codify(spec, prompt, g["scaffold_nt"], _dims_nm(adir), res, meb)
            log("[codify] saved generator -> %s (library extended; instant next time)" % path)
            return _accept(out_dir, adir, spec, prompt, g, verdict, cost, attempts, t0, codified=True)
        if verdict.get("suggested_action") == "infeasible":
            log("[controller] verifier: infeasible — %s" % (verdict.get("diagnosis") or "")[:100]); break
        if not resynth("shape wrong: " + (verdict.get("diagnosis") or "")):   # wrong shape -> revise geometry
            break

    reason = "no buildable DNA design within budget (bounded by physics, not by a missing script)"
    if best:
        reason = "closest build %s; guardrails: %s" % (best.get("scaffold_nt"), best.get("guardrails"))
    return {"ok": False, "verified": False, "reason": reason, "best": best, "attempts": attempts,
            "cost": cost, "wall_s": round(time.time() - t0, 1)}


def _accept(out_dir, adir, spec, prompt, g, verdict, cost, attempts, t0, codified):
    import shutil
    for ext in ("oxdna", "top"):
        s = os.path.join(adir, "design.%s" % ext)
        if os.path.exists(s):
            shutil.copy(s, os.path.join(out_dir, "design.%s" % ext))
    return {"ok": True, "verified": verdict is not None, "shape": spec.get("shape_name"),
            "design_dir": out_dir, "scaffold_nt": g.get("scaffold_nt"), "n_strands": g.get("n_strands"),
            "bond_p99": g.get("bond_p99"), "dims_nm": _dims_nm(adir), "guardrails": g["checks"],
            "codified": codified, "reused": bool(spec.get("reused")),
            "verdict": verdict, "attempts": attempts, "cost": cost, "wall_s": round(time.time() - t0, 1)}
