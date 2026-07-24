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

REPO = os.environ.get("CADDNA_REPO") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EMIT = os.path.join(REPO, "experiments", "chimera_v0")
CONDA = os.environ.get("CADDNA_PYTHON") or __import__("sys").executable
MODEL_DEFAULT = "claude-opus-4-8"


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

def emit_sor(out_dir, shape="sphere", radius=12, aspect=2.0, scaf="p8064"):
    """Surface-of-revolution / curved shape via DNAxiS (sphere, ellipsoid, cone,
    paraboloid, capsule)."""
    os.makedirs(out_dir, exist_ok=True)
    cmd = [CONDA, "emit_hemisphere_dnaxis.py", "--shape", shape, "--radius", str(radius),
           "--aspect", str(aspect), "--out", out_dir, "--scaf", scaf]
    r = subprocess.run(cmd, cwd=EMIT, capture_output=True, text=True, timeout=600)
    for ext in ("top", "oxdna"):
        src = os.path.join(out_dir, "hemisphere.%s" % ext); dst = os.path.join(out_dir, "chimera.%s" % ext)
        if os.path.exists(src) and not os.path.exists(dst):
            shutil.copy(src, dst)
    return _finish(out_dir, "sor:%s R%s a%s" % (shape, radius, aspect), r)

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
    else:  # icosahedron
        phi = (1+5**0.5)/2; s = R/math.sqrt(1+phi*phi)
        V = [[-1,phi,0],[1,phi,0],[-1,-phi,0],[1,-phi,0],[0,-1,phi],[0,1,phi],
             [0,-1,-phi],[0,1,-phi],[phi,0,-1],[phi,0,1],[-phi,0,-1],[-phi,0,1]]
        V = [[x*s,y*s,z*s] for x,y,z in V]
        F = [[0,11,5],[0,5,1],[0,1,7],[0,7,10],[0,10,11],[1,5,9],[5,11,4],[11,10,2],
             [10,7,6],[7,1,8],[3,9,4],[3,4,2],[3,2,6],[3,6,8],[3,8,9],[4,9,5],[2,4,11],[6,2,10],[8,6,7],[9,8,1]]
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
    res = emit_sor(out_dir, shape=kind, radius=R) if fam == "sor" else emit_polyhedron(out_dir, kind=kind, R=R)
    return GenResult(prompt=prompt, model=model, ok=res["ok"], scaffold_nt=res["scaffold_nt"],
                     n_nt=res["n_nt"], design_dir=res["design_dir"], cost=meter.to_dict(),
                     notes="local(no-LLM) " + res["note"], wall_s=time.time()-t0)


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
    return GenResult(prompt=prompt, model=model, ok=result_meta["ok"], scaffold_nt=result_meta.get("scaffold_nt"),
                     n_nt=result_meta.get("n_nt"), design_dir=out_dir, cost=meter.to_dict(),
                     notes="sdk " + result_meta.get("note", ""), wall_s=time.time()-t0)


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
    note = "agent " + (run.result_text or run.error or "")[:200]
    return GenResult(prompt=prompt, model=run.model, ok=ok,
                     scaffold_nt=_scaffold_nt_design(out_dir), n_nt=nt, design_dir=out_dir,
                     cost=run.cost, notes=note if ok else ("agent NO DESIGN: " + (run.error or run.result_text)[:200]),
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


def generate(prompt, backend="agent", model=MODEL_DEFAULT, out_dir=None, **kw):
    if backend == "local":
        return generate_local(prompt, model=model, out_dir=out_dir)
    if backend == "agent":
        return generate_agent(prompt, model=model, out_dir=out_dir,
                              timeout=kw.get("timeout", 1800), task_prompt=kw.get("task_prompt"))
    return generate_sdk(prompt, model=model, out_dir=out_dir, **kw)
