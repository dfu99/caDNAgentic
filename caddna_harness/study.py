"""Repeatability + prompt-robustness study over a selection of shapes.

For each shape prompt:
  - REPEATABILITY: run the same prompt N times; report success rate + variance in
    scaffold length, nt, token cost, and dollars across the N trials.
  - ROBUSTNESS: generate K diction-permutations (same intent, different wording);
    run each; report whether the produced structure is stable across phrasings.

Metrics are computed from the actual generated designs + the CostMeter. Results are
written as JSONL (one record per generation) plus a per-shape summary.
"""
import os, json, statistics, time
from .generate import generate
from .permute import permute


def _stats(xs):
    xs = [x for x in xs if x is not None]
    if not xs:
        return {"n": 0}
    return {"n": len(xs), "mean": round(statistics.mean(xs), 2),
            "std": round(statistics.pstdev(xs), 2) if len(xs) > 1 else 0.0,
            "min": min(xs), "max": max(xs)}


def repeatability(prompt, n_trials=5, backend="local", model="claude-opus-4-8", workdir=None, log=None):
    rows = []
    for t in range(n_trials):
        out = os.path.join(workdir, "rep_%02d" % t) if workdir else None
        r = generate(prompt, backend=backend, model=model, out_dir=out)
        rec = r.row(); rec["trial"] = t; rec["mode"] = "repeat"
        rows.append(rec)
        if log: log(rec)
    ok = [r for r in rows if r["ok"]]
    return {"prompt": prompt, "n_trials": n_trials, "backend": backend, "model": model,
            "success_rate": round(len(ok) / n_trials, 3),
            "scaffold_nt": _stats([r["scaffold_nt"] for r in ok]),
            "n_nt": _stats([r["n_nt"] for r in ok]),
            "tokens": _stats([r["tokens"] for r in rows]),
            "cost_usd": {"total": round(sum((r["cost_usd"] or 0) for r in rows), 6),
                         **_stats([r["cost_usd"] for r in rows])},
            "wall_s": _stats([r["wall_s"] for r in rows]),
            "rows": rows}


def robustness(prompt, n_perms=5, backend="local", model="claude-opus-4-8", workdir=None, log=None):
    variants = permute(prompt, n=n_perms, include_original=True)
    rows = []
    for i, v in enumerate(variants):
        out = os.path.join(workdir, "perm_%02d" % i) if workdir else None
        r = generate(v, backend=backend, model=model, out_dir=out)
        rec = r.row(); rec["variant_idx"] = i; rec["mode"] = "permute"; rec["variant_prompt"] = v
        rows.append(rec)
        if log: log(rec)
    ok = [r for r in rows if r["ok"]]
    scaf = [r["scaffold_nt"] for r in ok]
    return {"prompt": prompt, "n_perms": len(variants), "variants": variants,
            "success_rate": round(len(ok) / len(variants), 3),
            "scaffold_nt": _stats(scaf),
            # coefficient of variation of scaffold length across phrasings — the robustness signal
            "scaffold_cv": round((statistics.pstdev(scaf) / statistics.mean(scaf)), 4) if len(scaf) > 1 and statistics.mean(scaf) else 0.0,
            "tokens": _stats([r["tokens"] for r in rows]),
            "rows": rows}


def run_study(prompts, n_trials=5, n_perms=5, backend="local", model="claude-opus-4-8", outdir="."):
    """prompts: list of shape prompts (10-20 recommended). Writes <outdir>/study_records.jsonl
    and returns a summary list."""
    os.makedirs(outdir, exist_ok=True)
    jl = open(os.path.join(outdir, "study_records.jsonl"), "w")
    def log(rec): jl.write(json.dumps(rec) + "\n"); jl.flush()
    summary = []
    for p in prompts:
        wd = os.path.join(outdir, "work", _slug(p))
        rep = repeatability(p, n_trials=n_trials, backend=backend, model=model, workdir=wd, log=log)
        rob = robustness(p, n_perms=n_perms, backend=backend, model=model, workdir=wd, log=log)
        summary.append({"prompt": p,
                        "repeat_success": rep["success_rate"], "repeat_scaffold": rep["scaffold_nt"],
                        "repeat_tokens": rep["tokens"], "repeat_cost_total": rep["cost_usd"]["total"],
                        "robust_success": rob["success_rate"], "robust_scaffold_cv": rob["scaffold_cv"]})
    json.dump(summary, open(os.path.join(outdir, "study_summary.json"), "w"), indent=1)
    jl.close()
    return summary


def _slug(s):
    return "".join(c if c.isalnum() else "_" for c in s.lower())[:40]
