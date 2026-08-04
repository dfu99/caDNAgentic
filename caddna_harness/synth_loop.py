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


# ---------------------------------------------------------------- sandboxed generator run
# The generator is LLM-authored code driven by a user-supplied prompt (a prompt-injection surface). It is
# NOT trusted. Containment is defense-in-depth: (1) AST allowlist rejects anything outside numpy/math/sys +
# the obvious escape hatches; (2) the child runs with a SCRUBBED env (no secrets to exfiltrate), a throwaway
# cwd, and hard resource limits (address space / CPU / file size); (3) its own process group is killed on
# timeout so spawned children die too. AST checks alone are bypassable — the env scrub + rlimits are the
# real boundary. (For a fully hostile setting, run under bubblewrap/nsjail; this is the local-tool tier.)
import ast as _ast

_ALLOWED_IMPORTS = {"numpy", "math", "sys"}
# `open` is ALLOWED — the generator must write its output .ply. Containment comes from the import
# allowlist (no os/socket/subprocess/shutil/requests -> no network, no exec, nothing to exfiltrate with),
# the scrubbed env (no secrets), and the rlimits (bounded file size / memory / CPU).
_FORBIDDEN_CALLS = {"exec", "eval", "compile", "__import__", "input", "breakpoint", "globals", "locals"}


def _validate_source(src):
    try:
        tree = _ast.parse(src)
    except SyntaxError as e:
        return "syntax error: %s" % e
    for node in _ast.walk(tree):
        if isinstance(node, _ast.Import):
            for n in node.names:
                if n.name.split(".")[0] not in _ALLOWED_IMPORTS:
                    return "forbidden import %r (only numpy/math/sys allowed)" % n.name
        elif isinstance(node, _ast.ImportFrom):
            if (node.module or "").split(".")[0] not in _ALLOWED_IMPORTS:
                return "forbidden import-from %r" % node.module
        elif isinstance(node, _ast.Call):
            fn = node.func
            nm = fn.id if isinstance(fn, _ast.Name) else (fn.attr if isinstance(fn, _ast.Attribute) else None)
            if nm in _FORBIDDEN_CALLS:
                return "forbidden call %r" % nm
        elif isinstance(node, _ast.Attribute) and isinstance(node.attr, str) \
                and node.attr.startswith("__") and node.attr.endswith("__"):
            return "forbidden dunder access %r" % node.attr
    return None


def _limit_child(mem_mb=512, cpu_s=30, fsize_mb=25):
    import resource
    for res_name, lim in (("RLIMIT_AS", mem_mb * 1024 * 1024), ("RLIMIT_CPU", cpu_s),
                          ("RLIMIT_FSIZE", fsize_mb * 1024 * 1024)):
        r = getattr(resource, res_name, None)
        if r is not None:
            try:
                resource.setrlimit(r, (lim, lim))
            except Exception:
                pass


def run_generator(source, res, out_ply, timeout=30, max_verts=4000, max_ply_mb=25):
    """Run the (untrusted) generator in a locked-down subprocess -> a .ply. Returns (ok, note, nv, nf)."""
    bad = _validate_source(source)
    if bad:
        return False, "generator rejected by sandbox: " + bad, 0, 0
    work = tempfile.mkdtemp(prefix="synthgen_")               # throwaway cwd
    gen = os.path.join(work, "gen.py")
    with open(gen, "w") as f:
        f.write(source)
    import re as _re                                          # scrub SECRETS but keep venv/PYTHONPATH (numpy
    env = {k: v for k, v in os.environ.items()                # needs them). `import os` is blocked anyway, so
           if not _re.search(r"KEY|TOKEN|SECRET|PASSWORD|CREDENTIAL|AWS_|ANTHROPIC|OPENAI|GITHUB|SSH", k, _re.I)}
    env["HOME"] = work
    try:
        pr = subprocess.run([sys.executable, gen, str(int(res)), out_ply], cwd=work, env=env,
                            capture_output=True, text=True, timeout=timeout,
                            start_new_session=True, preexec_fn=_limit_child)
    except subprocess.TimeoutExpired as e:
        try:
            import signal
            os.killpg(os.getpgid(e.args and 0 or 0), signal.SIGKILL)  # best-effort group kill
        except Exception:
            pass
        return False, "generator timed out (%ds)" % timeout, 0, 0
    except Exception as e:
        return False, "generator launch failed: %s" % e, 0, 0
    if not os.path.exists(out_ply):
        return False, "no .ply written: " + (pr.stderr or pr.stdout or "")[-200:], 0, 0
    sz = os.path.getsize(out_ply)
    if sz < 40:
        return False, "empty .ply", 0, 0
    if sz > max_ply_mb * 1024 * 1024:                         # ceiling BEFORE parsing (no giant read)
        return False, "output .ply too large (%d MB) — lower the resolution" % (sz // 1024 // 1024), 0, 0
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


# ---------------------------------------------------------------- mesh validity (a real guardrail)
def mesh_valid(out_ply):
    """Reject BROKEN meshes (out-of-range/degenerate faces, non-manifold edges shared by >2 faces). OPEN
    surfaces (boundary edges) and non-orientable ones (Mobius) are ALLOWED but reported — the DX router +
    the bond guardrail decide those. Returns (ok, note, {boundary_edges, non_manifold_edges})."""
    import numpy as np
    try:
        V, F = _fid._parse_ply(out_ply)
    except Exception as e:
        return False, "unparseable: %s" % e, {}
    nV = len(V)
    edge_faces = {}
    degenerate = 0
    for f in F:
        if len(f) < 3 or any((i < 0 or i >= nV) for i in f):
            return False, "face references a vertex out of range", {}
        p = [np.asarray(V[i], float) for i in f[:3]]
        if np.linalg.norm(np.cross(p[1] - p[0], p[2] - p[0])) < 1e-9:
            degenerate += 1
        for k in range(len(f)):
            e = tuple(sorted((int(f[k]), int(f[(k + 1) % len(f)]))))
            edge_faces[e] = edge_faces.get(e, 0) + 1
    non_manifold = sum(1 for c in edge_faces.values() if c > 2)
    boundary = sum(1 for c in edge_faces.values() if c == 1)
    if degenerate > 0.02 * max(len(F), 1):
        return False, "%d degenerate (zero-area) faces" % degenerate, {}
    if non_manifold > 0:
        return False, "%d non-manifold edges (shared by >2 faces)" % non_manifold, {"non_manifold_edges": non_manifold}
    return True, ("open surface, %d boundary edges" % boundary) if boundary else "closed manifold", \
        {"boundary_edges": boundary, "non_manifold_edges": 0}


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


def _single_scaffold(top, scaffold_nt):
    """One un-fragmented scaffold: exactly one strand is the long (>=0.9x scaffold_nt) scaffold; the rest
    are short staples. A fragmented A-trail would show two comparable large strands."""
    lens = {}
    try:
        for l in open(top).read().splitlines()[1:]:
            p = l.split()
            if p:
                lens[p[0]] = lens.get(p[0], 0) + 1
    except Exception:
        return False
    if not lens or not scaffold_nt:
        return False
    return sum(1 for c in lens.values() if c >= 0.9 * scaffold_nt) == 1


# The DNA-nanostructure boundary. Every constraint here is HARD and non-overridable by the LLM.
def guardrails(build, out_ply, out_dir, scaffold_max):
    import numpy as np
    checks, reasons = {}, []

    def add(name, ok, why=""):
        checks[name] = bool(ok)
        if not ok:
            reasons.append(why or name)

    mok, mnote, _minfo = mesh_valid(out_ply)
    add("mesh_valid", mok, "invalid mesh: " + mnote)
    add("routed", build and build.ok, "mesh did not route to a DNA design")
    if not (build and build.ok):
        return {"passed": False, "checks": checks, "reasons": reasons, "scaffold_over_budget": False, "mesh": mnote}
    scaf = build.scaffold_nt or 0
    top = os.path.join(out_dir, "design.top")
    add("single_scaffold", _single_scaffold(top, scaf), "scaffold is fragmented — not one A-trail circuit")
    over = bool(scaffold_max and scaf > scaffold_max)
    add("scaffold_within_budget", not over, "scaffold %d nt > budget %d nt" % (scaf, scaffold_max or 0))
    ig = _se.integrity(out_dir)
    add("has_staples", ig.get("staples_ok"), "no staple strands (n_strands=%s)" % ig.get("n_strands"))
    add("bonds_ok", (ig.get("bond") or {}).get("ok"), "over-stretched backbone bonds (p99=%snm)"
        % (ig.get("bond") or {}).get("p99_nm"))
    add("strands_ok", (ig.get("helix") or {}).get("ok"), "frayed/kinked strands (CV=%s, kinks=%.0f%%)"
        % ((ig.get("helix") or {}).get("bond_cv"), 100 * ((ig.get("helix") or {}).get("kink_frac") or 0)))
    try:
        com, _a = _se._read_conf(os.path.join(out_dir, "design.oxdna"))
        add("finite", len(com) > 0 and bool(np.isfinite(com).all()), "non-finite coordinates")
    except Exception:
        add("finite", False, "could not read coordinates")
    passed = all(checks.values())
    return {"passed": passed, "checks": checks, "reasons": reasons, "scaffold_over_budget": over,
            "scaffold_nt": scaf, "n_strands": ig.get("n_strands"),
            "bond_p99": (ig.get("bond") or {}).get("p99_nm"), "mesh": mnote}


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


def _render_views(out_dir):
    """Render the BUILT structure + the target mesh to PNGs so the verifier can actually SEE the shape
    (judging 'is this a torus?' from a bounding box alone is why it kept rejecting fitting shapes)."""
    from . import report_single as _rs
    top, conf = os.path.join(out_dir, "design.top"), os.path.join(out_dir, "design.oxdna")
    built = _rs.render_structure(top, conf, os.path.join(out_dir, "built.png")) if os.path.exists(conf) else None
    return built


def verify_intent(prompt, spec, build, g, out_dir, model="sonnet", resume=None, timeout=200):
    render = _render_views(out_dir)
    ev = ("shape_name=%s  rationale=%s\nmeasured bounding box (nm, sorted)=%s  scaffold_nt=%s  n_strands=%s  "
          "bond_p99=%snm\nguardrails: %s" % (
              spec.get("shape_name"), (spec.get("rationale") or "")[:160], _dims_nm(out_dir),
              g.get("scaffold_nt"), g.get("n_strands"), g.get("bond_p99"), g.get("checks")))
    vis = ("\n\nA 3D RENDER of the built DNA wireframe is at %s — Read/VIEW it and judge the shape from the "
           "image (it is a coarse wireframe; accept it if it clearly realizes the requested TOPOLOGY/form, "
           "even if faceted). " % render) if render else "\n\n(no render available — judge from the evidence.) "
    p = "REQUEST: %r\n\nBUILT WIREFRAME EVIDENCE:\n%s%s\nReturn the JSON verdict." % (prompt, ev, vis)
    r = _agent.run_agent(p, model=model, schema=VERDICT_SCHEMA, allowed_tools=["Read"],
                         add_dirs=[out_dir], append_system=VERIFY_SYS, resume=resume, timeout=timeout)
    return (r.structured or {}), r


# ---------------------------------------------------------------- codify (self-extending library)
def _slug(s):
    return "".join(c if c.isalnum() else "_" for c in (s or "shape").lower()).strip("_")[:48] or "shape"


def registry_lookup(prompt):
    """Reuse a codified generator for a matching shape ($0 — no LLM synthesis): the self-extending part.
    Match = EVERY token of the stored shape_name appears as a WORD in the prompt (word-boundary, so 'a
    tube' never reuses 'cube' and 'a torus' never reuses 'torus_knot'); the MOST-SPECIFIC (most tokens)
    match wins."""
    import re
    reg = os.path.join(_registry_dir(), "registry.json")
    if not os.path.exists(reg):
        return None
    try:
        entries = json.load(open(reg))
    except Exception:
        return None
    p = " " + re.sub(r"[^a-z0-9]+", " ", prompt.lower()).strip() + " "
    best, best_n = None, 0
    for e in entries.values():
        toks = [t for t in re.split(r"[^a-z0-9]+", (e.get("shape_name") or "").lower()) if t]
        if toks and all((" " + t + " ") in p for t in toks) and len(toks) > best_n:
            best, best_n = e, len(toks)
    if best:
        src = os.path.join(_registry_dir(), best["source"])
        if os.path.exists(src):
            return {**best, "generator_source": open(src).read(), "reused": True}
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
    tmp = reg + ".tmp"                                        # atomic write (no torn/corrupt registry)
    with open(tmp, "w") as f:
        json.dump(entries, f, indent=2)
    os.replace(tmp, reg)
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
        log("[synth] generator for '%s' (%s)" % (spec.get("shape_name"), (spec.get("rationale") or "")[:60]))

    res = int(spec.get("res") or spec.get("default_res") or 12)
    min_res = int(spec.get("min_res") or 4)
    meb = int(spec.get("meb") or min_edge_bp)            # edge_bp is a 2nd (deterministic) budget lever
    MEB_FLOOR = 21                                       # a crossover needs >= ~2 turns -> 21 bp minimum
    mi = 0                                               # LLM geometry-REVISIONS (bounded by max_attempts)
    vsession = None
    best = None
    last_cause = "synthesis produced no usable generator"
    refined = False                                      # refined (went finer) for the current generator?
    shape_tries = 0                                      # LLM shape-rejections of guardrail-passing builds

    def resynth(fb):                                     # LLM geometry revision -> a fresh generator
        nonlocal spec, res, min_res, meb, mi, refined
        if not verify or cost["cost_usd"] >= budget_usd or mi >= max_attempts:
            return False
        s2, run = synthesize(prompt, model=models[min(mi, len(models) - 1)], feedback=fb)
        _accrue(cost, run); mi += 1
        if s2.get("generator_source"):
            spec = s2; res = int(spec.get("default_res") or res)
            min_res = int(spec.get("min_res") or min_res); meb = min_edge_bp; refined = False
            return True
        return False

    def better(cur, cand):                               # best = guardrail-passing wins; else closest-to-budget
        if cur is None:
            return cand
        if cand["passed"] != cur["passed"]:
            return cand if cand["passed"] else cur
        d = lambda x: abs((x.get("scaffold_nt") or 0) - (scaffold_max or (x.get("scaffold_nt") or 0)))
        return cand if d(cand) < d(cur) else cur

    a = 0
    while mi <= max_attempts and a < 40 and cost["cost_usd"] < budget_usd:  # $0 repairs don't burn the LLM budget
        a += 1
        adir = os.path.join(out_dir, "attempt_%02d" % a)
        os.makedirs(adir, exist_ok=True)
        ply = os.path.join(adir, "target.ply")
        ok, note, nv, nf = run_generator(spec.get("generator_source", ""), res, ply)
        rec = {"attempt": a, "res": res, "meb": meb, "gen": note}

        if not ok:                                        # GENERATOR errored / sandbox-rejected -> LLM fixes it
            last_cause = "generator code failed: " + note
            log("[%d] res=%s generator FAIL: %s" % (a, res, note)); attempts.append({**rec, "fail": note})
            if not resynth("generator error: " + note):
                break
            continue

        build = route_mesh(ply, adir, min_edge_bp=meb)
        g = guardrails(build, ply, adir, scaffold_max)
        rec.update(scaffold_nt=g.get("scaffold_nt"), guardrails=g["checks"])
        best = better(best, {**rec, "dir": adir, "passed": g["passed"], "spec": dict(spec), "g": g})

        if not build.ok:                                  # ROUTE failed -> geometry likely bad -> revise
            last_cause = "mesh did not route to DNA: " + build.note[:80]
            log("[%d] route FAIL: %s" % (a, build.note[:80])); attempts.append({**rec, "fail": build.note[:80]})
            if not resynth("route failed (bad mesh?): " + build.note):
                break
            continue

        if g.get("scaffold_over_budget"):                 # budget repair — REDUCE EDGE COUNT, the reliable lever
            last_cause = "too large for the scaffold budget (physics-bounded)"
            attempts.append(rec)
            if res > min_res:                             # $0: fewer segments/subdivisions -> fewer edges
                new = _coarsen(res, g["scaffold_nt"], scaffold_max, min_res)
                new = new if new < res else res - 1
                log("[%d] scaffold %d > %d -> coarsen res %d->%d ($0)" % (a, g["scaffold_nt"], scaffold_max, res, new))
                res = new; continue
            # res at floor and still over -> the GENERATOR is intrinsically too dense; ask for a coarser one
            if resynth("the mesh is too DENSE to fit the %d nt scaffold budget (got %d even at the coarsest "
                       "resolution) — regenerate with FAR fewer vertices/edges (a much coarser polygonal "
                       "approximation; the DNA wireframe must fit under ~%d nt)"
                       % (scaffold_max, g["scaffold_nt"], int(scaffold_max * 0.8))):
                log("[%d] scaffold %d > %d at coarsest -> ask for a much coarser mesh" % (a, g["scaffold_nt"], scaffold_max))
                continue
            log("[%d] scaffold %d can't fit budget %d even at coarsest -> physics-bounded" % (a, g["scaffold_nt"], scaffold_max))
            break

        if not g["passed"]:                               # other HARD guardrail (mesh/bonds/staples/strands/circuit)
            last_cause = "physically unsound: " + "; ".join(g["reasons"][:1])
            log("[%d] guardrail FAIL: %s -> revise" % (a, "; ".join(g["reasons"][:1]))); attempts.append(rec)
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
        # shape rejected but guardrails pass. If there's scaffold HEADROOM the shape is likely too COARSE
        # (the reason a fitting torus can read wrong) -> REFINE (go finer) deterministically before resynth.
        if not refined and g["scaffold_nt"] and scaffold_max and g["scaffold_nt"] < 0.6 * scaffold_max \
                and verdict.get("suggested_action") != "infeasible":
            new = min(res * 2, max(res + 1, int(res * 0.85 * scaffold_max / max(g["scaffold_nt"], 1))))
            if new > res:
                log("[%d] shape too coarse (scaffold %d << budget %d) -> refine res %d->%d ($0)" % (
                    a, g["scaffold_nt"], scaffold_max, res, new))
                refined = True; res = new; attempts.append(rec); continue
        last_cause = "shape did not match intent: " + (verdict.get("diagnosis") or "")[:80]
        if verdict.get("suggested_action") == "infeasible":
            log("[controller] verifier: infeasible — %s" % (verdict.get("diagnosis") or "")[:100]); break
        shape_tries += 1
        if shape_tries >= 2:                              # 2 shape-rejects of SOUND builds -> stop burning
            log("[controller] guardrails pass but shape unconfirmed x%d -> deliver best sound build" % shape_tries)
            break
        if not resynth("shape wrong: " + (verdict.get("diagnosis") or "")):
            break

    # Deliver the best PHYSICALLY-SOUND build even if the LLM couldn't confirm the (coarse) shape — the
    # hard guardrails are the real gate; the shape-check is a bonus. Codified, flagged shape-unconfirmed.
    if best and best.get("passed"):
        path = codify(best["spec"], prompt, best["g"]["scaffold_nt"], _dims_nm(best["dir"]),
                      best.get("res"), best.get("meb"))
        log("[accept] delivering best sound build (%s nt); shape not LLM-confirmed. codified -> %s"
            % (best["g"]["scaffold_nt"], path))
        return _accept(out_dir, best["dir"], best["spec"], prompt, best["g"], None, cost, attempts, t0, codified=True)
    reason = last_cause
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
