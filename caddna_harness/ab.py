"""The A/B pipeline as installable software — Fable vs Opus over the benchmark corpus.

This reproduces scripts/benchmark_workflow.js (the in-session Workflow that runs the A/B) as a
standalone driver: for each (shape x model) it builds the SAME strategy-driven task prompt from
the formalized benchmark (benchmark/corpus.json + strategies.json via scripts/benchmark.py),
runs a headless code-writing agent (caddna_harness.agent, metered on the subscription), reads
the design back as ground truth, and scores objective hull-fidelity. MD is decoupled (batch,
caddna_harness.oxdna). Results append to <out_root>/ab_results.jsonl.

Parity, not a re-implementation: the prompt below is a line-for-line Python port of the JS
taskPrompt so the harness and the workflow issue identical instructions. Designs land in the
same experiments/ab_test_fidelity/{model}/{shape}/ tree and are consumed by the same relax +
report stages.
"""
import os, sys, json, time
from concurrent.futures import ThreadPoolExecutor, as_completed

REPO = os.environ.get("CADDNA_REPO") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(REPO, "scripts")
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)
import benchmark as B          # noqa: E402  (the formalized corpus + strategy resolver)

from .agent import run_agent   # noqa: E402
from . import fidelity as _fid  # noqa: E402

DEFAULT_OUT = "experiments/ab_test_fidelity"


def task_prompt(shape, model, out_root=DEFAULT_OUT):
    """Faithful Python port of taskPrompt() in scripts/benchmark_gen_workflow.py.
    `shape` is a resolved dict (id, prompt, category, target, strategy, agent_hint, fidelity_gate)."""
    sid = shape.get("id") or shape["shape_id"]   # resolve() returns 'shape_id', get_shape() 'id'
    target = shape.get("target", {})
    tgt = json.dumps(target) if not isinstance(target, str) else target
    gate = shape.get("fidelity_gate") or ("project the design to a 2D silhouette, convex-hull it, and "
        "confirm the OUTLINE matches the target (scripts/hull_fidelity.py).")
    return f"""You are an autonomous DNA-origami design agent in a timed capability test (caDNAgentic repo).

ENVIRONMENT: /home/dan/Documents/code/caDNAgentic. `conda activate cn24-agentic` for tools that need it. Tools live in experiments/chimera_v0/ (emit_*.py generators, emit_mesh_pydaedalus.py, splice_chimera_v12_auto.py) and scripts/ (fix_strand_ids.py, hull_fidelity.py). LOCAL oxDNA at .repos/oxDNA/build/bin/oxDNA (CPU). DO NOT use the RunPod pod. 1 oxDNA unit = 0.8518 nm; ~0.34 nm/bp.

*** DESIGN STRATEGY (formalized benchmark, benchmark/strategies.json) ***
A shape CLASS is WHAT; a design STRATEGY is HOW. Build THIS shape with the strategy below. If it is a no-design FIX, the point is to use the ALTERNATIVE strategy that the default could not route (e.g. a sharp cone or a large/prolate ellipsoid as a FACETED MESH via pyDAEDALUS instead of a smooth DNAxiS surface of revolution).
STRATEGY = {shape['strategy']}
{shape.get('agent_hint', '')}
FIDELITY GATE: {gate}

TARGET: "{shape['prompt']}"  (spec: {tgt}; class: {shape['category']})

Produce under {out_root}/{model}/{sid}/ :
1) SCHEMATIC — schematic.png (and/or .ply) of the target shape.
2) DESIGN — realize it as DNA origami with the STRATEGY above. Save design.oxdna + design.top (rename the tool's output to design.*). If you splice a chimera, RUN scripts/fix_strand_ids.py on the .top (or oxDNA SIGSEGVs). For multi-helix solids (blocks, bundles, sheets) ADD inter-helix crossovers — WEAVE it; a loose duplex array is poor craft.
3) FIDELITY CHECK — 2D silhouette / convex-hull vs the target outline; describe it briefly.

DO NOT run oxDNA / MD yourself — relaxation is a SEPARATE batch step. Focus the budget on a correct schematic + design + fidelity check.

RESOURCE: cap total effort ~6 min. Wrap any emitter/router call in `timeout 180`; if it hangs, shrink the scale ONCE and note it (routing limits are real, report them honestly). If a tool fails, try ONE alternative strategy from the hint and record which. When the design files exist, reply with one short sentence naming the shape and strategy you used."""


def _aspect_of(target):
    t = target if isinstance(target, dict) else {}
    dims = [t.get(k) for k in ("length_nm", "height_nm", "major_nm", "diameter_nm", "width_nm") if t.get(k)]
    if len(dims) >= 2:
        try:
            return round(max(dims) / min(dims), 2)
        except Exception:
            return 2.0
    return 2.0


def build_one(shape_id, model, out_root=DEFAULT_OUT, timeout=1200, do_fidelity=True):
    """Generate one (shape, model) design end-to-end (gen -> read -> fidelity). Returns a row dict.

    timeout defaults to 1200s: an agent finishes in ~1-3 min on a free box, but under heavy
    concurrency (a full A/B fleet saturating the cores) each step is slower — too short a cap
    kills the agent before it emits its cost JSON (metering lost). Scale it with n_workers.
    """
    r = B.resolve(shape_id)
    out_dir = os.path.join(REPO, out_root, model, shape_id)
    os.makedirs(out_dir, exist_ok=True)
    t0 = time.time()
    run = run_agent(task_prompt(r, model, out_root), model=model, timeout=timeout, capture_dir=out_dir)
    top = os.path.join(out_dir, "design.top")
    conf = os.path.join(out_dir, "design.oxdna")
    design_ok = os.path.exists(top) and os.path.exists(conf) and os.path.getsize(top) > 0
    timed_out = bool(run.cost.get("timed_out"))
    row = {
        "shape_id": shape_id, "model": run.model, "category": r["category"],
        "strategy": r["strategy"], "design_ok": design_ok, "design_dir": out_dir,
        "cost_usd": run.cost.get("cost_usd"), "total_tokens": run.cost.get("total_tokens"),
        "output_tokens": run.cost.get("output_tokens"), "num_turns": run.cost.get("num_turns"),
        # cost_metered: False when the agent timed out -> cost is null-because-unknown, not $0.
        # Downstream cost stats must EXCLUDE unmetered rows, never treat them as zero.
        "cost_metered": (run.cost.get("cost_usd") is not None) and not timed_out,
        "timed_out": timed_out, "agent_ok": run.ok, "wall_s": round(time.time() - t0, 1),
        "result": (run.result_text or run.error)[:240],
    }
    if design_ok and do_fidelity:
        try:
            fam = r["category"].split("_")[0]
            row["fidelity"] = _fid.evaluate(out_dir, shape=fam, aspect=_aspect_of(r.get("target", {})))
        except Exception as e:
            row["fidelity"] = {"verdict": "ERR", "note": str(e)[:120]}
    return row


def run_ab(shape_ids=None, models=("fable", "opus"), out_root=DEFAULT_OUT, only_missing=True,
           timeout=900, max_workers=4, do_fidelity=True, log=print):
    """Drive the A/B over a set of shapes x models. If shape_ids is None, use the benchmark
    corpus (or, with only_missing, just the gaps in out_root). Writes ab_results.jsonl."""
    run_root = os.path.join(REPO, out_root)
    if shape_ids is None:
        if only_missing:
            shape_ids = [m["id"] for m in B.missing(run_root, models=models)]
        else:
            shape_ids = [s["id"] for s in B._corpus_shapes()]
    jobs = [(sid, m) for sid in shape_ids for m in models
            if not (only_missing and B.has_design(run_root, m, sid))]
    log("A/B: %d designs (%d shapes x %d models), out=%s, workers=%d"
        % (len(jobs), len(shape_ids), len(models), out_root, max_workers))
    results_path = os.path.join(run_root, "ab_results.jsonl")
    os.makedirs(run_root, exist_ok=True)
    rows = []
    with open(results_path, "a") as jl, ThreadPoolExecutor(max_workers=max_workers) as ex:
        futs = {ex.submit(build_one, sid, m, out_root, timeout, do_fidelity): (sid, m) for sid, m in jobs}
        for fut in as_completed(futs):
            sid, m = futs[fut]
            try:
                row = fut.result()
            except Exception as e:
                row = {"shape_id": sid, "model": m, "design_ok": False, "error": str(e)[:200]}
            rows.append(row)
            jl.write(json.dumps(row) + "\n"); jl.flush()
            fv = (row.get("fidelity") or {}).get("iou")
            log("  [%s] %s/%s  ok=%s  $%.3f  iou=%s"
                % (len(rows), m, sid, row.get("design_ok"), row.get("cost_usd") or 0, fv))
    return {"n": len(rows), "results": results_path,
            "built": sum(1 for r in rows if r.get("design_ok")),
            "cost_usd": round(sum((r.get("cost_usd") or 0) for r in rows), 4), "rows": rows}
