#!/usr/bin/env python3
"""explore_generation.py — run ONE generation of the GENERALIZED explore queue (PI 2026-06-06).

Reads explore_proposals.json and evaluates each genotype through a SHARED, generator-agnostic
pipeline. The only per-family step is emit() (dispatched via generators.py); everything after is
identical for a sphere, a dodecahedron, a torus, or a chimeric tube:

    claim 'attempting'  ->  emit (generator plugin)  ->  CUDA MD on RunPod (run_md_runpod.sh)
      ->  disassoc verdict  ->  shape_fidelity (caches md_pi/fidelity.json)  ->  ChimeraX video
      ->  archive_structure (video + input oxDNA + sequences)  +  PRUNE raw trajectories

Then re-runs explore_queue.py to fold the new results into the archive and emit the next batch.
Per-shape Slack posts are suppressed (the agent sends one summary); videos are still rendered and
archived so the deliverables exist.

Usage: explore_generation.py [--limit N] [--steps 3e6]
"""
import argparse
import fcntl
import json
import os
import subprocess
import sys
from glob import glob
from pathlib import Path

import generators as G

EXP = Path(__file__).resolve().parent
REPO = EXP.parent.parent
ITER = EXP / "iterations"
FIG = REPO / "figures"
PROPOSALS = EXP / "explore_proposals.json"
STATE = EXP / "explore_state.json"


def load_state():
    if STATE.exists():
        try:
            return json.loads(STATE.read_text())
        except Exception:
            pass
    return {"done": {}}


def save_state(st):
    STATE.write_text(json.dumps(st, indent=2))


def run(cmd, timeout=None):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def evaluate(label, g, steps):
    """Full shared pipeline for one genotype. Returns a result dict {status, verdict, frac}."""
    out_dir = ITER / label
    out_dir.mkdir(parents=True, exist_ok=True)
    md_dir = out_dir / "md_pi"

    # --- emit (the only per-generator step) ---
    try:
        G.get(g["gen"]).emit(g, out_dir)
    except NotImplementedError as e:
        print(f"    emit not wired: {e}", flush=True)
        return {"status": "emit_fail", "reason": "not_wired"}
    except Exception as e:
        print(f"    emit_fail: {e}", flush=True)
        return {"status": "emit_fail", "reason": str(e)[-200:]}
    if not ((out_dir / "chimera.top").exists() and (out_dir / "chimera.oxdna").exists()):
        return {"status": "emit_fail", "reason": "no chimera.{top,oxdna}"}
    n_nt = int((out_dir / "chimera.top").read_text().split()[0])
    print(f"    emitted {n_nt} nt", flush=True)

    # --- MD on the pod (GPU flock serializes; shared by every family) ---
    md = run(["bash", str(EXP / "run_md_runpod.sh"), str(out_dir), steps], timeout=5400)
    if not ((md_dir / "traj_relax.dat").exists() or (md_dir / "relax_last.conf").exists()):
        print(f"    md_fail rc={md.returncode}: {(md.stderr or md.stdout)[-200:]}", flush=True)
        return {"status": "md_fail"}

    # --- verdict (staple shed) ---
    dj = md_dir / "disassoc.json"
    run(["python", str(EXP / "analyze_disassociation.py"), "--dir", str(md_dir), "--json", str(dj)], timeout=600)
    verdict, frac = "UNKNOWN", None
    if dj.exists():
        try:
            d = json.loads(dj.read_text())
            verdict = d.get("verdict", "UNKNOWN")
            frac = (d.get("final") or {}).get("frac") or (d.get("series") or [{}])[-1].get("frac")
        except Exception:
            pass

    # --- shape fidelity (caches md_pi/fidelity.json BEFORE we prune the trajectory) ---
    run(["python", str(EXP / "shape_fidelity.py"), "--root", str(ITER), "--glob", label,
         "--json", f"/tmp/explore_fid_{label}.json", "--plot", f"/tmp/explore_fid_{label}.png"], timeout=900)

    # --- ChimeraX video (matplotlib fallback) ---
    fig_prefix = FIG / label
    traj = md_dir / "traj_relax.dat"
    if traj.exists():
        cx = run(["python", str(EXP / "render_traj_chimerax.py"), "--top", str(md_dir / "init.top"),
                  "--traj", str(traj), "--out", str(fig_prefix), "--max-frames", "30"], timeout=2400)
        if not (Path(str(fig_prefix) + ".mp4")).exists():
            print(f"    chimerax fallback ({(cx.stderr or '')[-120:]})", flush=True)
            run(["python", str(EXP / "render_md_trajectory.py"), "--dir", str(md_dir),
                 "--out", str(fig_prefix), "--title", f"{label} -> {verdict}"], timeout=900)
    video = str(fig_prefix) + ".mp4"

    # --- archive (video + input oxDNA + sequences) and PRUNE raw trajs ---
    cmd = ["python", str(EXP / "archive_structure.py"), "--name", label, "--src", str(out_dir),
           "--inspiration", G.get(g["gen"]).inspiration, "--verdict", str(verdict)]
    if isinstance(frac, (int, float)):
        cmd += ["--frac", str(frac)]
    if Path(video).exists():
        cmd += ["--video", video]
    run(cmd, timeout=600)
    return {"status": "done", "verdict": verdict, "frac": frac, "n_nt": n_nt,
            "video": video if Path(video).exists() else None}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--steps", default=os.environ.get("SOR_MD_STEPS", "3e6"))
    args = ap.parse_args()

    # generation-level single-instance lock: cron driver + a manual/daemon run can never run two
    # generations at once (which would race the same proposals + the same GPU). Non-blocking — a
    # second caller just exits cleanly.
    lock_fh = open(EXP / ".explore_generation.lock", "w")
    try:
        fcntl.flock(lock_fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        # EX_TEMPFAIL(75): a driver (cron/daemon/manual) is mid-generation. Distinct code so the
        # caller YIELDS this fire instead of busy-spinning the drain loop.
        print("another generation is already running — yielding (exit 75)", flush=True)
        sys.exit(75)

    proposals = json.loads(PROPOSALS.read_text())
    if args.limit:
        proposals = proposals[:args.limit]
    st = load_state()

    done, evaluated = [], []
    for p in proposals:
        label, g = p["label"], p["genotype"]
        if label in st["done"]:
            print(f"skip {label} ({st['done'][label].get('status')})", flush=True)
            done.append(label)
            continue
        print(f"=== [{g.get('gen','?')}] evaluate {label}  (parent {p.get('parent')}) ===", flush=True)
        st["done"][label] = {"status": "attempting", "gen": g.get("gen")}   # claim before run (OOM-safe)
        save_state(st)
        try:
            res = evaluate(label, g, args.steps)
        except Exception as e:
            res = {"status": "error", "reason": str(e)[-200:]}
        res["gen"] = g.get("gen")
        st["done"][label] = res
        save_state(st)
        print(f"    -> {res.get('status')} {res.get('verdict','')} "
              f"{'%.0f%% shed' % (100*res['frac']) if isinstance(res.get('frac'), (int,float)) else ''}", flush=True)
        done.append(label)
        if res.get("status") == "done":
            evaluated.append(label)

    print("\n=== re-ingest: explore_queue (rebuild archive + next batch) ===", flush=True)
    subprocess.run(["python", str(EXP / "explore_queue.py")], check=False)

    # sweep-prune any straggler raw trajectories whose fidelity is already cached
    for tp in list(ITER.glob("*/md_pi/traj_relax.dat")) + list(ITER.glob("*/md_pi/traj_min.dat")):
        if (tp.parent / "fidelity.json").exists() or tp.name == "traj_min.dat":
            try:
                tp.unlink()
            except OSError:
                pass
    print(f"generation complete: {len(done)} processed, {len(evaluated)} new structures archived", flush=True)
    for lab in evaluated:
        v = glob(str(EXP / 'archive' / lab / 'trajectory.mp4'))
        print(f"  {lab}: {'video '+v[0] if v else 'no video'}")


if __name__ == "__main__":
    main()
