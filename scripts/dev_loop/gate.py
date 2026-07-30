#!/usr/bin/env python3
"""Deterministic merge gate for a dev-loop tick. Runs the native benchmark on the WORKTREE code and
compares to the pre-tick baseline: prints MERGE iff coverage strictly increased AND no previously-
passing shape regressed; otherwise BLOCK. The shell (dev_loop_tick.sh) — not the model — makes the
merge decision from this verdict, so an over-eager or broken tick can never land.

Usage (invoked with PYTHONPATH=<worktree> so it imports the tick's code):
    gate.py <worktree_dir> <baseline_results_jsonl>
"""
import os, sys, json, tempfile

def passing_ids(results_jsonl):
    ids = set()
    if os.path.exists(results_jsonl):
        for line in open(results_jsonl):
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except Exception:
                continue
            if r.get("ok"):
                ids.add(r.get("id"))
    return ids


def main():
    wt, baseline_jsonl = sys.argv[1], sys.argv[2]
    before = passing_ids(baseline_jsonl)
    try:
        from caddna_harness import benchmark as bm    # worktree code (PYTHONPATH=wt)
    except Exception as e:
        print("BLOCK")
        sys.stderr.write("gate: import failed: %s: %s\n" % (type(e).__name__, e))
        return
    out = tempfile.mkdtemp(prefix="tickgate_")
    try:
        summ = bm.run(out_root=out, per_shape_budget=60, log=lambda *a: None)
    except Exception as e:
        print("BLOCK")
        sys.stderr.write("gate: benchmark crashed: %s: %s\n" % (type(e).__name__, e))
        return
    after = passing_ids(os.path.join(out, "benchmark_results.jsonl"))
    regressed = sorted(before - after)
    gained = sorted(after - before)
    sys.stderr.write("gate: before=%d after=%d gained=%s regressed=%s\n"
                     % (len(before), len(after), gained, regressed))
    if len(after) > len(before) and not regressed:
        print("MERGE")
    else:
        print("BLOCK")


if __name__ == "__main__":
    main()
