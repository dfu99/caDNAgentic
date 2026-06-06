#!/usr/bin/env python3
"""mapelites_run_generation.py — run ONE MAP-Elites generation on the pod, close the loop.

Reads mapelites_proposals.json and evaluates each genotype through the PROVEN
explore_sor_standalone.do_shape path (emit -> CUDA MD on RunPod -> disassoc -> ChimeraX
render -> commit), then re-runs shape_fidelity.py + mapelites_sor.py to fold the new results
into the archive and emit the next batch. This is the codified, deterministic loop the PI
asked for: `mapelites_run_generation.py` then `mapelites_sor.py` repeats, no LLM nagging.

Per-shape Slack uploads are SUPPRESSED here (12 auto-posts would spam); the agent posts one
generation summary (updated archive map + tally) afterwards. Renders still happen locally so
the videos exist for the notable shapes.

Usage: mapelites_run_generation.py [--limit N] [--steps 3e6]
"""
import argparse
import importlib.util
import json
import os
import subprocess
from pathlib import Path

EXP = Path(__file__).resolve().parent
PROPOSALS = EXP / "mapelites_proposals.json"


def load_ess(steps):
    os.environ["SOR_MD_STEPS"] = steps          # do_shape reads module STEPS at import
    spec = importlib.util.spec_from_file_location("ess", EXP / "explore_sor_standalone.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    # quiet the per-shape Slack upload; keep a log breadcrumb
    setattr(mod, "notify",
            lambda msg, fig=None: mod.log_line({"event": "gen_notify_suppressed", "msg": msg, "fig": fig}))
    return mod


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0, help="evaluate only first N proposals (0=all)")
    ap.add_argument("--steps", default="3e6")
    args = ap.parse_args()

    ess = load_ess(args.steps)
    proposals = json.loads(PROPOSALS.read_text())
    if args.limit:
        proposals = proposals[:args.limit]
    st = ess.load_state()

    done = []
    evaluated = []
    for p in proposals:
        spec = {"label": p["label"], **p["genotype"]}
        if spec["label"] in st["done"]:   # done OR failed/attempting -> already tried, don't redo
            print(f"skip {spec['label']} ({st['done'][spec['label']].get('status')})", flush=True)
            done.append(spec["label"])
            continue
        print(f"=== evaluate {spec['label']}  (parent {p['parent']}) ===", flush=True)
        # claim it BEFORE running so a hard OOM-kill leaves a marker (daemon won't retry forever)
        st["done"][spec["label"]] = {"status": "attempting"}
        ess.save_state(st)
        ess.do_shape(spec, st)
        res = st["done"].get(spec["label"], {})
        print(f"    -> {res.get('status')} {res.get('verdict','')} frac={res.get('frac')}", flush=True)
        done.append(spec["label"])
        if res.get("status") == "done":
            evaluated.append((spec["label"], res))

    print("\n=== re-ingest: shape_fidelity + mapelites_sor ===", flush=True)
    subprocess.run(["python", str(EXP / "shape_fidelity.py")], check=False)
    subprocess.run(["python", str(EXP / "mapelites_sor.py")], check=False)

    # archive each evaluated structure (video + input oxDNA + sequences) and PRUNE the raw
    # trajectory (PI 2026-06-06: don't keep >100MB traj data). Fidelity is cached per-dir, so the
    # archive entry + the MAP-Elites re-ingest both survive pruning.
    from glob import glob as _glob
    for lab, res in evaluated:
        src = ess.ITER / f"sor_{lab}"
        vids = sorted(_glob(str(ess.FIG / f"sor_{lab}_*.mp4")))
        cmd = ["python", str(EXP / "archive_structure.py"), "--name", f"sor_{lab}", "--src", str(src),
               "--inspiration", "DNAxiS surface-of-revolution",
               "--verdict", str(res.get("verdict")), "--frac", str(res.get("frac") or 0.0)]
        if vids:
            cmd += ["--video", vids[-1]]
        subprocess.run(cmd, check=False)
    # sweep-prune any older sor_* raw trajectories whose fidelity is already cached
    for tp in ess.ITER.glob("sor_*/md_pi/traj_relax.dat"):
        if (tp.parent / "fidelity.json").exists():
            try:
                tp.unlink()
            except OSError:
                pass
    for tp in ess.ITER.glob("sor_*/md_pi/traj_min.dat"):
        try:
            tp.unlink()
        except OSError:
            pass
    print(f"generation complete: {len(done)} processed, {len(evaluated)} archived+pruned", flush=True)


if __name__ == "__main__":
    main()
