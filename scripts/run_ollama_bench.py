#!/usr/bin/env python3
"""Run a FEW benchmark shapes through a local Ollama model (default qwen3:4b).

Same benchmark contract as the frontier A/B (identical task_prompt from caddna_harness.ab), but
driven by caddna_harness.ollama_agent — a hard-capped local tool loop. Deliberately a SMALL
subset (default 3 easy shapes), sequential, so we never saturate the local box.

Usage: python scripts/run_ollama_bench.py [shape_id ...]   (default: rect_20x30 sphere_50nm cuboid_20x20x20)
Writes experiments/ab_test_fidelity/<model_tag>/<shape>/ and .../ollama_results.jsonl
"""
import os, sys, json, time
REPO = os.environ.get("CADDNA_REPO") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "scripts"))
import benchmark as B
from caddna_harness.ab import task_prompt
from caddna_harness.ollama_agent import run_ollama_agent

MODEL = os.environ.get("OLLAMA_MODEL", "qwen3:4b")
MODEL_TAG = "ollama_" + MODEL.replace(":", "_")
OUT_ROOT = os.path.join(REPO, "experiments", "ab_test_fidelity")
DEFAULT_SHAPES = ["rect_20x30", "sphere_50nm", "cuboid_20x20x20"]


def main():
    args = sys.argv[1:]
    if args == ["all"]:
        # thorough 1:1 run: the SAME 88 benchmark shapes the frontier arms ran (opus dir is the set).
        opusdir = os.path.join(OUT_ROOT, "opus")
        shapes = sorted(d for d in os.listdir(opusdir) if os.path.isdir(os.path.join(opusdir, d))) if os.path.isdir(opusdir) else DEFAULT_SHAPES
    else:
        shapes = args or DEFAULT_SHAPES
    results_path = os.path.join(OUT_ROOT, "ollama_results.jsonl")
    print("OLLAMA BENCH: model=%s  shapes=%s" % (MODEL, shapes), flush=True)
    for sid in shapes:
        r = B.resolve(sid)
        out_dir = os.path.join(OUT_ROOT, MODEL_TAG, sid)
        os.makedirs(out_dir, exist_ok=True)
        prompt = task_prompt(r, MODEL_TAG, out_root="experiments/ab_test_fidelity")
        print("\n=== %s (%s) ===" % (sid, r["category"]), flush=True)
        t0 = time.time()
        row = run_ollama_agent(prompt, model=MODEL, out_dir=out_dir,
                               max_turns=10, wall_s=300, bash_timeout=90, log=print)
        row.update({"shape_id": sid, "category": r["category"], "strategy": r["strategy"],
                    "model_tag": MODEL_TAG, "design_dir": out_dir})
        with open(results_path, "a") as jl:
            jl.write(json.dumps(row) + "\n")
        print("  -> design_ok=%s turns=%d tools=%d wall=%.0fs timed_out=%s | %s"
              % (row["design_ok"], row["turns"], row["tool_calls"], row["wall_s"],
                 row["timed_out"], (row["final_text"] or row["error"])[:120]), flush=True)
    print("\nDONE. results -> %s" % results_path, flush=True)


if __name__ == "__main__":
    main()
