"""Prompt -> DNA structure, with token-cost measurement.

Two backends, same interface and same CostMeter instrumentation:

  backend="sdk"    the shippable path — an Anthropic tool-use loop where the model
                   reads the prompt and calls the DNA emitters as tools. Every API
                   call's response.usage is fed to the CostMeter, so the returned
                   GenResult.cost is the real token/$ cost of generating that shape.
                   Requires the `anthropic` SDK + credentials.

  backend="local"  a no-LLM heuristic that maps the prompt straight to one emitter
                   call (keyword routing). Cost is zero (no model call) — it exists
                   so the rest of the harness (validation, export, study plumbing)
                   is runnable and testable without spending tokens.

The emitters themselves are the project's verified generators under
experiments/chimera_v0/ (emit_hemisphere_dnaxis, emit_mesh_pydaedalus, bend_oxdna).
"""
import os, re, json, time, subprocess, tempfile, shutil
from .core import CostMeter, GenResult
from .paths import REPO, EMIT, CONDA
from .agent import resolve_model
MODEL_DEFAULT = "claude-opus-4-8"


def _score_design(design_dir, prompt):
    """Run the SAME objective shape-fidelity gate the native router uses on ANY backend's output
    (the code-writing `agent`, the `sdk` tool loop) — so OPEN-ENDED, agent-generated designs are
    verified, not trusted. The intended shape is resolved from the prompt; when no target geometry is
    constructible, score() returns LOW_CONFIDENCE (fail-closed): an honest 'built, but not verifiable
    against a known target', never a fabricated OK. This is what lets the escalation path claim the
    same verification as the native path."""
    try:
        from . import router as _router
        from . import fidelity_target as _ft
    except Exception:
        return {}
    ox = None
    for cand in ("design.oxdna", "chimera.oxdna"):
        p = os.path.join(design_dir, cand)
        if os.path.exists(p):
            ox = p; break
    if not ox:
        return {}
    try:
        intent = _router.resolve_intent(prompt)
        target = _ft.build_target({"kind": "sor", "shape": intent.get("shape", "sphere"),
                                   "aspect": intent.get("aspect", 1.0)}) if intent.get("kind") == "sor" else None
        if target is None and intent.get("kind") in ("mesh", "polyhedron"):
            from . import proc_mesh
            ply = os.path.join(design_dir, "fidelity_target.ply")
            try:
                proc_mesh.polyhedron_ply(intent.get("shape", "octahedron"), ply)
                target = _ft.build_target({"kind": "mesh", "ply": ply})
            except Exception:
                target = None
        return _ft.score(ox, target)
    except Exception as e:
        return {"verdict": "ERR", "note": "%s: %s" % (type(e).__name__, str(e)[:100])}


def _fid_suffix(fid):
    """A compact ' | fidelity <verdict> <score>' note from a score() dict."""
    if not fid:
        return ""
    v = fid.get("verdict", "?")
    s = fid.get("iou", fid.get("egi_corr", fid.get("chamfer")))
    return " | fidelity %s%s" % (v, (" %.2f" % s) if isinstance(s, (int, float)) else "")


# ---------------- emitter tool bodies (shared by both backends) ----------------
def _nt(top_path):
    try:
        return int(open(top_path).readline().split()[0])
    except Exception:
        return 0

def _scaffold_nt(design_dir):
    """Longest strand = scaffold. Parse the .top: col2 is strand id, count per strand."""
    top = os.path.join(design_dir, "chimera.top")
    if not os.path.exists(top):
        return None
    counts = {}
    with open(top) as f:
        next(f, None)
        for line in f:
            p = line.split()
            if len(p) >= 2:
                counts[p[0]] = counts.get(p[0], 0) + 1
    return max(counts.values()) if counts else None

# Per-shape elongation (height / diameter) for a WHOLE closed object. A sphere is round (1.0).
# The old code forced aspect 2.0 on every shape AND omitted --full, so a "sphere" came out a
# shallow half-dome — the "three rings, not a full sphere" regression the fidelity fix addressed.
_SOR_ASPECT = {"sphere": 1.0, "ellipsoid": 1.8, "capsule": 2.2, "paraboloid": 1.6, "cone": 1.8}

def emit_sor(out_dir, shape="sphere", radius=12, aspect=None, scaf="p8064", full=True, timeout=600):
    """Surface-of-revolution / curved shape via DNAxiS (sphere, ellipsoid, cone,
    paraboloid, capsule). Builds a WHOLE closed object by default (--full) — the shape-fidelity
    guardrail. Without --full, emit_hemisphere_dnaxis returns only a half-dome; that path is
    reserved for the chimera splicer, never for a standalone shape.

    NOTE: full-object routing of CLOSED (mirrored) SoR shapes — sphere/ellipsoid/capsule — can
    hang in the DNAxiS router even though ring generation succeeds (see lessons). We therefore
    time-bound it and FAIL LOUDLY with a pointer to the agent backend rather than hang or, worse,
    silently fall back to a half-dome."""
    os.makedirs(out_dir, exist_ok=True)
    if aspect is None:
        aspect = _SOR_ASPECT.get(shape, 1.8)
    tag = "sor:%s R%s a%s%s" % (shape, radius, aspect, "" if full else " HALF-DOME")
    cmd = [CONDA, "emit_hemisphere_dnaxis.py", "--shape", shape, "--radius", str(radius),
           "--aspect", str(aspect), "--out", out_dir, "--scaf", scaf]
    if full:
        cmd.append("--full")
    try:
        r = subprocess.run(cmd, cwd=EMIT, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return {"ok": False, "design_dir": out_dir, "n_nt": 0, "scaffold_nt": None, "desc": tag,
                "note": tag + " TIMEOUT after %ds: full-object routing did not converge "
                "(known DNAxiS limit for closed surfaces-of-revolution — use --backend agent)" % timeout}
    for ext in ("top", "oxdna"):
        src = os.path.join(out_dir, "hemisphere.%s" % ext); dst = os.path.join(out_dir, "chimera.%s" % ext)
        if os.path.exists(src) and not os.path.exists(dst):
            shutil.copy(src, dst)
    return _finish(out_dir, tag, r)

def emit_polyhedron(out_dir, kind="octahedron", R=18):
    """Faceted polyhedron via pyDAEDALUS + tacoxDNA (octa/cube/tetra/icosa/...)."""
    import math
    os.makedirs(out_dir, exist_ok=True)
    ply = os.path.join(EMIT, "custom_ply", "harness_%s.ply" % kind)
    _write_polyhedron_ply(ply, kind, R)
    cmd = [CONDA, "emit_mesh_pydaedalus.py", "--ply", ply, "--out", out_dir, "--turns", "4"]
    r = subprocess.run(cmd, cwd=EMIT, capture_output=True, text=True, timeout=900)
    return _finish(out_dir, "polyhedron:%s R%s" % (kind, R), r)

def _finish(out_dir, desc, proc):
    nt = _nt(os.path.join(out_dir, "chimera.top"))
    ok = nt > 0 and os.path.exists(os.path.join(out_dir, "chimera.oxdna"))
    note = desc if ok else ("%s FAILED: %s" % (desc, (proc.stderr or proc.stdout or "")[-200:]))
    return {"ok": ok, "design_dir": out_dir, "n_nt": nt,
            "scaffold_nt": _scaffold_nt(out_dir), "desc": desc, "note": note}

def _write_polyhedron_ply(path, kind, R):
    import math
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if kind == "octahedron":
        V = [[R,0,0],[-R,0,0],[0,R,0],[0,-R,0],[0,0,R],[0,0,-R]]
        F = [[0,2,4],[2,1,4],[1,3,4],[3,0,4],[2,0,5],[1,2,5],[3,1,5],[0,3,5]]
    elif kind == "tetrahedron":
        V = [[R,R,R],[R,-R,-R],[-R,R,-R],[-R,-R,R]]; F = [[0,1,2],[0,3,1],[0,2,3],[1,3,2]]
    elif kind == "cube":
        c = R/math.sqrt(3); V = [[x,y,z] for x in(-c,c) for y in(-c,c) for z in(-c,c)]
        F = [[0,1,3,2],[4,6,7,5],[0,2,6,4],[1,5,7,3],[0,4,5,1],[2,3,7,6]]
    elif kind == "icosahedron":
        phi = (1+5**0.5)/2; s = R/math.sqrt(1+phi*phi)
        V = [[-1,phi,0],[1,phi,0],[-1,-phi,0],[1,-phi,0],[0,-1,phi],[0,1,phi],
             [0,-1,-phi],[0,1,-phi],[phi,0,-1],[phi,0,1],[-phi,0,-1],[-phi,0,1]]
        V = [[x*s,y*s,z*s] for x,y,z in V]
        F = [[0,11,5],[0,5,1],[0,1,7],[0,7,10],[0,10,11],[1,5,9],[5,11,4],[11,10,2],
             [10,7,6],[7,1,8],[3,9,4],[3,4,2],[3,2,6],[3,6,8],[3,8,9],[4,9,5],[2,4,11],[6,2,10],[8,6,7],[9,8,1]]
    else:
        # HONEST: this generator only knows 4 platonics. Do NOT silently substitute an icosahedron
        # (the old `else: # icosahedron` bug made "dodecahedron" build an icosa). Use a real .ply from
        # caddna_harness.proc_mesh.polyhedron_ply (pyDAEDALUS library) for other solids.
        raise ValueError("_write_polyhedron_ply: no mesh for %r (have octa/cube/tetra/icosa; "
                         "use proc_mesh.polyhedron_ply for others)" % kind)
    with open(path, "w") as f:
        f.write("ply\nformat ascii 1.0\nelement vertex %d\nproperty float x\nproperty float y\nproperty float z\n"
                "element face %d\nproperty list uchar int vertex_index\nend_header\n" % (len(V), len(F)))
        for v in V: f.write("%.4f %.4f %.4f\n" % tuple(v))
        for fc in F: f.write(("%d " % len(fc)) + " ".join(map(str, fc)) + "\n")


# ---------------- local (no-LLM) backend: keyword routing ----------------
_SHAPE_WORDS = {"sphere": ("sor", "sphere"), "ball": ("sor", "sphere"),
                "ellipsoid": ("sor", "ellipsoid"), "egg": ("sor", "ellipsoid"),
                "cone": ("sor", "cone"), "paraboloid": ("sor", "paraboloid"),
                "capsule": ("sor", "capsule"), "vase": ("sor", "capsule"),
                "octahedron": ("poly", "octahedron"), "cube": ("poly", "cube"),
                "tetrahedron": ("poly", "tetrahedron"), "icosahedron": ("poly", "icosahedron")}

def _route_local(prompt):
    p = prompt.lower()
    for w, (fam, kind) in _SHAPE_WORDS.items():
        if w in p:
            return fam, kind
    return None, None

def _radius_from_prompt(prompt, default=12):
    m = re.search(r"(\d+(?:\.\d+)?)\s*nm", prompt.lower())
    if m:
        return max(8, min(20, int(round(float(m.group(1)) / 3))))  # ~diameter nm -> DNAxiS radius
    return default

def generate_local(prompt, model=MODEL_DEFAULT, out_dir=None):
    t0 = time.time()
    out_dir = out_dir or tempfile.mkdtemp(prefix="caddna_")
    fam, kind = _route_local(prompt)
    meter = CostMeter(model)  # stays zero — no LLM call in local mode
    if fam is None:
        return GenResult(prompt=prompt, model=model, ok=False, design_dir=out_dir,
                         cost=meter.to_dict(), notes="local backend: no keyword match (use sdk backend for NL)",
                         wall_s=time.time()-t0)
    R = _radius_from_prompt(prompt)
    if fam == "sor":
        aspect = _SOR_ASPECT.get(kind, 1.8)
        res = emit_sor(out_dir, shape=kind, radius=R, aspect=aspect, full=True, timeout=150)
        note = res["note"] + _fidelity_suffix(res, kind, aspect)
    else:
        res = emit_polyhedron(out_dir, kind=kind, R=R)
        note = res["note"]
    return GenResult(prompt=prompt, model=model, ok=res["ok"], scaffold_nt=res["scaffold_nt"],
                     n_nt=res["n_nt"], design_dir=res["design_dir"], cost=meter.to_dict(),
                     notes="local(no-LLM) " + note, wall_s=time.time()-t0)

def _fidelity_suffix(res, shape, aspect):
    """Run the convex-hull shape-fidelity gate on a built curved design and return a
    ' | hull-IoU <v> <verdict>' suffix (empty if the design failed or the check can't run).
    This is the guardrail that catches a degenerate/half-dome shape instead of shipping it."""
    if not res.get("ok"):
        return ""
    try:
        from .fidelity import evaluate
        m = evaluate(res["design_dir"], shape=shape, aspect=aspect, conf="chimera.oxdna")
        if m.get("iou") is not None:
            return " | hull-IoU %.2f %s" % (m["iou"], m["verdict"])
        return " | fidelity %s" % m.get("verdict", "n/a")
    except Exception as e:
        return " | fidelity check skipped (%s)" % type(e).__name__


# ---------------- sdk backend: Anthropic tool-use loop (the shippable path) ----------------
_TOOLS = [
    {"name": "emit_curved_shape",
     "description": "Generate a curved surface-of-revolution DNA origami shape (sphere, "
                    "ellipsoid, cone, paraboloid, or capsule) via DNAxiS. Call for round/organic targets.",
     "input_schema": {"type": "object", "additionalProperties": False,
        "properties": {"shape": {"type": "string", "enum": ["sphere","ellipsoid","cone","paraboloid","capsule"]},
                       "radius": {"type": "integer", "description": "DNAxiS ring radius 8-20 (~ diameter_nm/3)"},
                       "aspect": {"type": "number", "description": "elongation, 1.0 round .. 2.6 stretched"}},
        "required": ["shape", "radius", "aspect"]}},
    {"name": "emit_polyhedron",
     "description": "Generate a faceted wireframe polyhedron DNA origami (octahedron, cube, "
                    "tetrahedron, icosahedron) via pyDAEDALUS. Call for angular/faceted targets.",
     "input_schema": {"type": "object", "additionalProperties": False,
        "properties": {"kind": {"type": "string", "enum": ["octahedron","cube","tetrahedron","icosahedron"]},
                       "R": {"type": "integer", "description": "circumradius in nm, 12-25"}},
        "required": ["kind", "R"]}},
]
_SYSTEM = ("You are a DNA-origami design agent. Given a natural-language shape request, call exactly one "
           "emitter tool with parameters that best match the target geometry and size. After the tool "
           "returns a nucleotide count, reply with one short sentence naming the shape you built. Do not "
           "call more than one tool unless the first fails.")

def generate_sdk(prompt, model=MODEL_DEFAULT, out_dir=None, effort="low", max_tokens=4000):
    """Real token-cost measurement: drive the emitters through an Anthropic tool-use
    loop and meter every response.usage. Requires `pip install anthropic` + credentials
    (ANTHROPIC_API_KEY or an `ant auth login` profile)."""
    import anthropic  # imported lazily so the local backend has no hard dep
    t0 = time.time()
    out_dir = out_dir or tempfile.mkdtemp(prefix="caddna_")
    client = anthropic.Anthropic()
    meter = CostMeter(model)
    messages = [{"role": "user", "content": prompt}]
    result_meta = {"ok": False, "design_dir": out_dir, "n_nt": 0, "scaffold_nt": None, "note": "no tool call"}
    for _ in range(4):  # bounded agentic loop
        resp = client.messages.create(model=model, max_tokens=max_tokens, system=_SYSTEM,
                                      tools=_TOOLS, output_config={"effort": effort}, messages=messages)
        meter.add(resp.usage)
        if resp.stop_reason != "tool_use":
            break
        messages.append({"role": "assistant", "content": resp.content})
        results = []
        for b in resp.content:
            if b.type != "tool_use":
                continue
            if b.name == "emit_curved_shape":
                result_meta = emit_sor(out_dir, shape=b.input["shape"], radius=int(b.input["radius"]),
                                       aspect=float(b.input["aspect"]))
            elif b.name == "emit_polyhedron":
                result_meta = emit_polyhedron(out_dir, kind=b.input["kind"], R=int(b.input["R"]))
            results.append({"type": "tool_result", "tool_use_id": b.id,
                            "content": ("built %s: %d nt" % (result_meta["desc"], result_meta["n_nt"]))
                                       if result_meta["ok"] else ("FAILED: " + result_meta["note"]),
                            "is_error": not result_meta["ok"]})
        messages.append({"role": "user", "content": results})
        if result_meta["ok"]:
            break
    fid = _score_design(out_dir, prompt) if result_meta.get("ok") else {}
    return GenResult(prompt=prompt, model=model, ok=result_meta["ok"], scaffold_nt=result_meta.get("scaffold_nt"),
                     n_nt=result_meta.get("n_nt"), design_dir=out_dir, cost=meter.to_dict(), fidelity=fid,
                     notes="sdk " + result_meta.get("note", "") + _fid_suffix(fid), wall_s=time.time()-t0)


# ---------------- agent backend: headless `claude -p` code-writing agent (parity path) ----------------
_AGENT_PROMPT = """You are an autonomous DNA-origami design agent (caDNAgentic repo).

ENVIRONMENT: {repo}. Run `conda activate cn24-agentic` for tools that need it. Verified emitters live in
experiments/chimera_v0/ (emit_hemisphere_dnaxis.py for curved surfaces-of-revolution: sphere/ellipsoid/
capsule/cone/paraboloid — use --full for a WHOLE closed object; emit_mesh_pydaedalus.py for faceted
polyhedra/meshes from a .ply). Helper scripts in scripts/ (fix_strand_ids.py, hull_fidelity.py). 1 oxDNA
length unit = 0.8518 nm; ~0.34 nm/bp.

TARGET: "{prompt}"

Produce, under {out_dir}/ :
  design.oxdna + design.top   (rename the emitter's output to design.*)
Pick the emitter + parameters that best match the target geometry and size, write and run the code, and
if it fails try ONE alternative before giving up. If you splice a chimera, run scripts/fix_strand_ids.py on
the .top or oxDNA will SIGSEGV. DO NOT run oxDNA/MD yourself — relaxation is a separate batch step. When the
files exist, reply with one short sentence naming the shape you built and its scaffold length.
Wrap any emitter call in `timeout 180`; cap total effort ~6 min."""

def generate_agent(prompt, model="opus", out_dir=None, timeout=1800, task_prompt=None):
    """Real code-writing-agent generation via a headless `claude -p` run (no API key, on the
    subscription). The agent writes design.oxdna/.top itself; we read them back as ground truth
    and attach the run's EXACT token cost. This is the same regime as the A/B workflow."""
    from .agent import run_agent
    t0 = time.time()
    out_dir = out_dir or tempfile.mkdtemp(prefix="caddna_")
    os.makedirs(out_dir, exist_ok=True)
    tp = task_prompt or _AGENT_PROMPT.format(repo=REPO, prompt=prompt, out_dir=out_dir)
    run = run_agent(tp, model=model, timeout=timeout, capture_dir=out_dir)
    top = os.path.join(out_dir, "design.top")
    nt = _nt(top)
    ok = nt > 0 and os.path.exists(os.path.join(out_dir, "design.oxdna"))
    # VERIFY the open-ended agent's output with the same objective gate the native router uses —
    # the escalation path is checked, not trusted (fail-closed LOW_CONFIDENCE when unverifiable).
    fid = _score_design(out_dir, prompt) if ok else {}
    note = "agent " + (run.result_text or run.error or "")[:200] + _fid_suffix(fid)
    return GenResult(prompt=prompt, model=run.model, ok=ok,
                     scaffold_nt=_scaffold_nt_design(out_dir), n_nt=nt, design_dir=out_dir,
                     cost=run.cost, fidelity=fid,
                     notes=note if ok else ("agent NO DESIGN: " + (run.error or run.result_text)[:200]),
                     wall_s=time.time() - t0)


def _scaffold_nt_design(design_dir):
    """Longest strand in design.top (the scaffold). Mirror of _scaffold_nt for design.* filenames."""
    top = os.path.join(design_dir, "design.top")
    if not os.path.exists(top):
        return _scaffold_nt(design_dir)   # fall back to chimera.top
    counts = {}
    with open(top) as f:
        next(f, None)
        for line in f:
            p = line.split()
            if len(p) >= 2:
                counts[p[0]] = counts.get(p[0], 0) + 1
    return max(counts.values()) if counts else None


# ---------------- native backend: in-process method ledger (the STANDALONE default) ----------------
def generate_native(prompt, model=MODEL_DEFAULT, out_dir=None, synth_fallback=True):
    """Prompt -> DNA structure through the in-process method ledger (router.route): the pure-Python
    native A-trail engine plus any locally-available external backend. This is the shippable default
    — zero LLM, zero API key, and on a bare `pip install` (no repo, no binaries) zero external tools:
    it resolves the intent by keyword and routes to native_mesh, gating the build with shape fidelity.
    NB: the native engine makes NO model call — it does not use Opus or any LLM. `model` is ignored
    for design (intent resolution is deterministic keyword matching); the result is labelled "native"
    and cost is $0 so the output never falsely implies a model was used. To generate WITH a model, use
    --backend agent (headless Claude CLI) or --backend sdk (Anthropic API)."""
    out_dir = out_dir or tempfile.mkdtemp(prefix="caddna_")
    os.makedirs(out_dir, exist_ok=True)
    t0 = time.time()
    from . import router as _router
    meter = CostMeter(MODEL_DEFAULT)               # never charged — the native engine makes no model call
    res = _router.route(prompt, out_dir=out_dir, log=lambda *a: None)
    if res.get("ok"):
        w = res["winner"]
        fid = w.get("fidelity") or {}
        note = "native via %s (%s); fidelity %s [%d attempt(s): %s]" % (
            w["method"], w["tool"], fid.get("verdict", "?"), res.get("n_attempts", 0),
            ",".join(res.get("methods_tried", [])))
        return GenResult(prompt=prompt, model="native", ok=True, scaffold_nt=w.get("scaffold_nt"),
                         n_nt=w.get("n_nt"), design_dir=w.get("design_dir"), cost=meter.to_dict(),
                         fidelity=fid, notes=note, wall_s=time.time() - t0)
    # The keyword router couldn't build it. If the intent is UNKNOWN — a shape no script covers (a Mobius
    # strip, a bent tube, a gyroid) — fall back to OPEN GEOMETRY SYNTHESIS: the LLM writes a mesh generator,
    # the same DNA guardrails gate it, and it's codified. Bounded by physics, not by which scripts exist.
    intent = res.get("intent") or _router.resolve_intent(prompt)
    if synth_fallback and intent.get("kind") == "unknown":
        try:
            from . import synth_loop
            sr = synth_loop.generate_synth(prompt, out_dir=out_dir, log=lambda *a: None)
        except Exception as e:
            sr = {"ok": False, "reason": "synthesis unavailable: %s" % e}
        if sr.get("ok"):
            note = "open geometry synthesis: '%s' (guardrail-gated%s%s)" % (
                sr.get("shape"), "" if sr.get("verified") else ", shape-unconfirmed",
                ", codified" if sr.get("codified") else "")
            return GenResult(prompt=prompt, model="synth", ok=True, scaffold_nt=sr.get("scaffold_nt"),
                             n_nt=None, design_dir=sr.get("design_dir"), cost=sr.get("cost", {}),
                             notes=note, wall_s=time.time() - t0)
        return GenResult(prompt=prompt, model="synth", ok=False, design_dir=out_dir, cost=sr.get("cost", {}),
                         notes="no script for this shape; synthesis: " + (sr.get("reason", "failed")),
                         wall_s=time.time() - t0)
    bf = res.get("best_failed") or {}
    tail = (" (best iou %.2f via %s)" % (bf["iou"], bf.get("method")) if bf.get("iou") is not None else "")
    return GenResult(prompt=prompt, model="native", ok=False, design_dir=out_dir, cost=meter.to_dict(),
                     notes="native: " + res.get("reason", "no fidelity-passing build") + tail,
                     wall_s=time.time() - t0)


def generate(prompt, backend="native", model=MODEL_DEFAULT, out_dir=None, **kw):
    model = resolve_model(model)   # short alias ('opus') -> pricing id ('claude-opus-4-8')
    if backend == "native":
        return generate_native(prompt, model=model, out_dir=out_dir,
                               synth_fallback=kw.get("synth_fallback", True))
    if backend == "local":
        return generate_local(prompt, model=model, out_dir=out_dir)
    if backend == "agent":
        return generate_agent(prompt, model=model, out_dir=out_dir,
                              timeout=kw.get("timeout", 1800), task_prompt=kw.get("task_prompt"))
    return generate_sdk(prompt, model=model, out_dir=out_dir, **kw)
