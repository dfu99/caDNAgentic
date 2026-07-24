#!/usr/bin/env python3
"""SDK-driven design generation — the teardown-proof replacement for the in-session
benchmark Workflow (scripts/benchmark_workflow.js).

For each still-missing (shape, model) it runs one `claude_agent_sdk.query()` autonomous
agent with the SAME benchmark-driven prompt the Workflow used (ported verbatim from
scripts/benchmark_gen_workflow.py), writing design.oxdna/design.top under
experiments/ab_test_fidelity/{model}/{shape}/ — the exact on-disk contract the existing
relax/report/verdict scripts already consume.

Key parity improvement over the Workflow path: token cost is FIRST-CLASS. The Workflow
metered by path-based transcript scraping (journal result.model is null; message.model is
a parent artifact — lesson #252). Here every agent's ResultMessage carries
`total_cost_usd`, `usage`, and `model_usage` directly, written to sdk_agent.json.

Run detached so it survives session teardown:
    setsid nohup conda run -n cn24-agentic python -m caddna_sdk.generate \
        > experiments/ab_test_fidelity/_sdk_gen.log 2>&1 < /dev/null &

Smoke test one agent:
    conda run -n cn24-agentic python -m caddna_sdk.generate --limit 1 --models fable --concurrency 1
"""
import argparse, asyncio, json, os, sys, time

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, "..", "scripts"))
import benchmark as B  # noqa: E402

from claude_agent_sdk import query, ClaudeAgentOptions, ResultMessage  # noqa: E402

ROOT = B.ROOT
OUTROOT = "experiments/ab_test_fidelity"
# 'fable'/'opus' were Workflow model aliases; the SDK/CLI takes real model strings.
MODEL_MAP = {"fable": "claude-fable-5", "opus": "claude-opus-4-8"}
ALLOWED_TOOLS = ["Bash", "Read", "Write", "Edit", "Glob", "Grep"]

# INTEGRITY NOTE (verified 2026-07-17): the local headless `claude` CLI on this Max
# credential SILENTLY serves claude-opus-4-8 for any Fable request (`--model fable` /
# `--model claude-fable-5`) — no stderr warning. So the `cli` backend cannot run a real
# Fable arm here; running one would produce an Opus-in-a-fable-path result. We therefore
# VERIFY the actually-served model from ground-truth model_usage (below) and flag any
# mismatch as an integrity failure rather than banking a mislabeled design. Real Fable
# needs the `api` backend with an ANTHROPIC_API_KEY that carries Fable entitlement.


def _primary_served_model(model_usage):
    """The model that did the real work = the model_usage entry with the most output
    tokens. Ignores the tiny haiku helper the CLI uses for titles/quick classification.
    Ground truth for what actually ran, vs the name we requested."""
    if not model_usage:
        return None
    best, best_out = None, -1
    for name, u in model_usage.items():
        if not isinstance(u, dict):
            continue
        o = u.get("outputTokens") or u.get("output_tokens") or 0
        if o > best_out:
            best, best_out = name, o
    return best

# Ported verbatim from scripts/benchmark_gen_workflow.py taskPrompt(). Placeholders are
# substituted by str.replace so the shape's JSON `target` braces never hit str.format.
_PROMPT_TMPL = r"""You are an autonomous DNA-origami design agent in a timed capability test (caDNAgentic repo).

ENVIRONMENT: /home/dan/Documents/code/caDNAgentic. `conda activate cn24-agentic` for tools that need it. Tools live in experiments/chimera_v0/ (emit_*.py generators, emit_mesh_pydaedalus.py, splice_chimera_v12_auto.py) and scripts/ (fix_strand_ids.py, hull_fidelity.py). LOCAL oxDNA at .repos/oxDNA/build/bin/oxDNA (CPU). DO NOT use the RunPod pod. 1 oxDNA unit = 0.8518 nm; ~0.34 nm/bp.

*** DESIGN STRATEGY (formalized benchmark, benchmark/strategies.json) ***
A shape CLASS is WHAT; a design STRATEGY is HOW. Build THIS shape with the strategy below. If it is a no-design FIX, the point is to use the ALTERNATIVE strategy that the default could not route (e.g. a sharp cone or a large/prolate ellipsoid as a FACETED MESH via pyDAEDALUS instead of a smooth DNAxiS surface of revolution).
STRATEGY = <<STRATEGY>>
<<HINT>>
FIDELITY GATE: <<GATE>>

TARGET: "<<PROMPT>>"  (spec: <<TARGET>>; class: <<CATEGORY>>)

Produce under <<OUTDIR>>/ :
1) SCHEMATIC — schematic.png (and/or .ply) of the target shape.
2) DESIGN — realize it as DNA origami with the STRATEGY above. Save design.oxdna + design.top (rename the tool's output to design.*). If you splice a chimera, RUN scripts/fix_strand_ids.py on the .top (or oxDNA SIGSEGVs). For multi-helix solids (blocks, bundles, sheets) ADD inter-helix crossovers — WEAVE it; a loose duplex array is poor craft.
3) FIDELITY CHECK — 2D silhouette / convex-hull vs the target outline; set silhouette_matches_target and describe it in shape_fidelity_note. Report strategy_used.

DO NOT run oxDNA / MD yourself — relaxation is a SEPARATE batch step. Set md_ran=false. Focus the budget on a correct schematic + design + fidelity check.

RESOURCE: this box is shared. Cap total effort ~6 min. Wrap any emitter/router call in `timeout 180`; if it hangs, shrink the scale ONCE and note it (routing limits are real, report them honestly). If a tool fails, try ONE alternative strategy from the hint and record which.

When finished, write a one-line JSON object to <<OUTDIR>>/result.json with keys: shape_id, design_ok (bool), design_tool, strategy_used, n_nt (int), n_strands (int), scaffold_closed (bool), silhouette_matches_target (bool), shape_fidelity_note, md_ran (=false), success_level (one of full_trifecta|design_no_md|schematic_only|failed), notes."""

_GATE_DEFAULT = ("project the design to a 2D silhouette, convex-hull it, and confirm the "
                 "OUTLINE matches the target (scripts/hull_fidelity.py).")


def task_prompt(shape: dict, model: str) -> str:
    out_dir = f"{OUTROOT}/{model}/{shape['id']}"
    return (_PROMPT_TMPL
            .replace("<<STRATEGY>>", str(shape["strategy"]))
            .replace("<<HINT>>", str(shape["hint"]))
            .replace("<<GATE>>", str(shape.get("gate") or _GATE_DEFAULT))
            .replace("<<PROMPT>>", str(shape["prompt"]))
            .replace("<<TARGET>>", str(shape["target"]))
            .replace("<<CATEGORY>>", str(shape["category"]))
            .replace("<<OUTDIR>>", out_dir))


def resolve_missing(models):
    """Recompute the still-missing (shape, model) work from disk — idempotent, so a
    detached run picks up exactly what earlier runs / Workflow cycles did not bank."""
    run_root = os.path.join(ROOT, OUTROOT)
    shapes = []
    for m in B.missing(run_root):
        s = B.get_shape(m["id"])
        r = B.resolve(m["id"])
        shapes.append({
            "id": s["id"], "prompt": s["prompt"], "category": s["category"],
            "target": json.dumps(s.get("target", {})), "difficulty": s.get("difficulty", "medium"),
            "strategy": r["strategy"], "hint": r["agent_hint"], "gate": r["fidelity_gate"],
            "is_fix": "fix" in s,
        })
    order = {"easy": 0, "medium": 1, "hard": 2}
    shapes.sort(key=lambda c: (order.get(c["difficulty"], 3), c["category"], len(c["prompt"])))
    return shapes


async def run_one(shape: dict, model: str, sem: asyncio.Semaphore) -> dict:
    async with sem:
        out_dir = os.path.join(ROOT, OUTROOT, model, shape["id"])
        os.makedirs(out_dir, exist_ok=True)
        rec = {"shape_id": shape["id"], "model": model, "model_id": MODEL_MAP[model],
               "strategy": shape["strategy"], "category": shape["category"],
               "is_fix": shape["is_fix"]}
        opts = ClaudeAgentOptions(
            model=MODEL_MAP[model],
            cwd=ROOT,
            allowed_tools=ALLOWED_TOOLS,
            permission_mode="bypassPermissions",
            setting_sources=[],          # clean, reproducible agent — instructions come only from the prompt
            max_turns=80,
        )
        t0 = time.time()
        try:
            async for msg in query(prompt=task_prompt(shape, model), options=opts):
                if isinstance(msg, ResultMessage):
                    rec["cost_usd"] = msg.total_cost_usd
                    rec["usage"] = msg.usage
                    rec["model_usage"] = msg.model_usage
                    rec["num_turns"] = msg.num_turns
                    rec["is_error"] = msg.is_error
                    rec["result_text"] = (msg.result or "")[-2000:] if isinstance(msg.result, str) else None
                    rec["structured_output"] = msg.structured_output
        except Exception as e:  # one agent failing must not sink the batch
            rec["error"] = repr(e)
        rec["wall_s"] = round(time.time() - t0, 1)
        # GROUND-TRUTH model verification — the served model must match what we requested,
        # else the arm is mislabeled (e.g. the CLI's silent Fable->Opus fallback).
        want = MODEL_MAP[model]
        served = _primary_served_model(rec.get("model_usage"))
        rec["served_model"] = served
        rec["model_verified"] = bool(served and (served == want or served.startswith(want + "-")))
        if not rec["model_verified"] and not rec.get("error"):
            rec["integrity_fail"] = f"requested {want} but served {served} — arm is mislabeled"
        rec["design_files_present"] = (os.path.exists(os.path.join(out_dir, "design.oxdna"))
                                       and os.path.exists(os.path.join(out_dir, "design.top")))
        # A design only counts for THIS model's arm if the model was actually served.
        rec["design_ok"] = bool(rec["design_files_present"] and rec["model_verified"])
        with open(os.path.join(out_dir, "sdk_agent.json"), "w") as fh:
            json.dump(rec, fh, indent=2, default=str)
        warn = ""
        if rec.get("integrity_fail"):
            warn = f"  !! INTEGRITY: {rec['integrity_fail']}"
        print(f"[done] {model}:{shape['id']:<26} served={served} cost={rec.get('cost_usd')} "
              f"turns={rec.get('num_turns')} wall={rec['wall_s']}s design_ok={rec['design_ok']}"
              + (f" ERR={rec['error']}" if rec.get("error") else "") + warn, flush=True)
        return rec


async def main_async(limit, concurrency, models):
    shapes = resolve_missing(models)
    if limit:
        shapes = shapes[:limit]
    sem = asyncio.Semaphore(concurrency)
    tasks = [run_one(s, model, sem) for s in shapes for model in models]
    print(f"[start] {len(tasks)} agents ({len(shapes)} shapes x {len(models)} models), "
          f"concurrency={concurrency}, models={MODEL_MAP}", flush=True)
    recs = await asyncio.gather(*tasks, return_exceptions=True)
    recs = [r for r in recs if isinstance(r, dict)]
    ok = sum(1 for r in recs if r.get("design_ok"))
    tot = sum((r.get("cost_usd") or 0) for r in recs)
    summ = {"n_agents": len(tasks), "n_returned": len(recs), "n_design_ok": ok,
            "total_cost_usd": round(tot, 4), "by_model": {}}
    for mdl in models:
        mr = [r for r in recs if r["model"] == mdl]
        summ["by_model"][mdl] = {"agents": len(mr),
                                 "design_ok": sum(1 for r in mr if r.get("design_ok")),
                                 "cost_usd": round(sum((r.get("cost_usd") or 0) for r in mr), 4)}
    summ_path = os.path.join(ROOT, OUTROOT, "_sdk_gen_summary.json")
    with open(summ_path, "w") as fh:
        json.dump({"summary": summ, "records": recs}, fh, indent=2, default=str)
    print(f"[end] design_ok={ok}/{len(tasks)}  total_cost=${tot:.2f}  -> {summ_path}", flush=True)
    return summ


def main():
    ap = argparse.ArgumentParser(description="SDK-driven benchmark A/B design generation")
    ap.add_argument("--limit", type=int, default=None, help="only the first N missing shapes")
    ap.add_argument("--concurrency", type=int, default=6, help="max concurrent SDK agents")
    ap.add_argument("--models", default="fable,opus", help="comma list of model aliases")
    args = ap.parse_args()
    models = tuple(m.strip() for m in args.models.split(",") if m.strip())
    for m in models:
        if m not in MODEL_MAP:
            sys.exit(f"unknown model alias {m!r}; known={list(MODEL_MAP)}")
    asyncio.run(main_async(args.limit, args.concurrency, models))


if __name__ == "__main__":
    main()
