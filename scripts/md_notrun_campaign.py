#!/usr/bin/env python3
"""Run a fast CPU oxDNA relaxation screen on NOT_RUN designs and keep only the
relaxed conf (for the post-MD collage). The RunPod GPU is offline, so this uses
the local CPU DNA2 backend (run_pi_md.sh ... cpu). It is a SCREEN (short relax),
not the PI's full 1e7 CUDA validation — it shows the MD-relaxed conformation and
gross instability, fast, at scale.

Per design: copy to LOCAL /tmp scratch (avoid churning the WD_BLACK USB archive),
run min + short MD relax on CPU, copy ONLY relax_last.conf back to <dir>/md_pi/
(so we don't regenerate the 130 GB of trajectories we just deleted), drop scratch.

Usage:
  md_notrun_campaign.py --selection FILE.json [--steps 1e5] [--workers 16]
  md_notrun_campaign.py --all-notrun [--steps 1e5] [--workers 16] [--limit N] [--smallest-first]
"""
import os, sys, json, glob, shutil, subprocess, tempfile, time
from concurrent.futures import ProcessPoolExecutor, as_completed

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ITER = os.path.join(ROOT, "experiments", "chimera_v0", "iterations")
RUNNER = os.path.join(ROOT, "experiments", "chimera_v0", "run_pi_md.sh")
GPU_RUNNER = os.path.join(ROOT, "experiments", "chimera_v0", "run_md_runpod.sh")
GPU = "--gpu" in sys.argv  # use the RunPod CUDA launcher instead of local CPU
PROG = os.path.join(ROOT, "experiments", "chimera_v0", "md_notrun_progress.jsonl")


def arg(flag, default=None):
    return sys.argv[sys.argv.index(flag) + 1] if flag in sys.argv else default


STEPS = arg("--steps", "1e5")
WORKERS = int(arg("--workers", "16"))
LIMIT = int(arg("--limit", "0")) or None


def load_meta():
    m = {}
    for l in open(os.path.join(ROOT, "designs", "all_structures_manifest.jsonl")):
        l = l.strip()
        if not l:
            continue
        try:
            r = json.loads(l)
        except Exception:
            continue
        m[r.get("name")] = r
    return m


def run_one(name):
    d = os.path.join(ITER, name)
    conf = os.path.join(d, "chimera.oxdna")
    top = os.path.join(d, "chimera.top")
    if not (os.path.exists(conf) and os.path.exists(top)):
        return name, "no_design", 0.0
    out_conf = os.path.join(d, "md_pi", "relax_last.conf")
    if os.path.exists(out_conf) and os.path.getsize(out_conf) > 1000:
        return name, "cached", 0.0
    t0 = time.time()
    if GPU:
        # RunPod CUDA launcher: pushes design, runs min+CUDA-MD, pulls md_pi/ back
        # into the design dir. Its built-in RUNPOD_SLOTS semaphore serializes GPU access.
        try:
            subprocess.run(["bash", GPU_RUNNER, d, STEPS, "80", "1e4"],
                           capture_output=True, text=True, timeout=5400)
        except Exception as e:
            return name, "gpu_err:%s" % type(e).__name__, time.time() - t0
        mp = os.path.join(d, "md_pi")
        if not (os.path.exists(out_conf) and os.path.getsize(out_conf) > 1000):
            return name, "md_fail", time.time() - t0
        # compute the real DNA2 verdict from the pulled trajectory...
        try:
            subprocess.run(["python3", os.path.join(ROOT, "experiments", "chimera_v0",
                            "analyze_disassociation.py"), "--dir", mp,
                            "--json", os.path.join(mp, "disassoc.json")],
                           capture_output=True, text=True, timeout=600)
        except Exception:
            pass
        # ...then DROP the bulky trajectory/scratch so we don't refill the disk we
        # just cleared. Keep relax_last.conf + init.top + disassoc.json only.
        keep = {"relax_last.conf", "init.top", "disassoc.json"}
        for f in os.listdir(mp):
            if f not in keep:
                try:
                    os.remove(os.path.join(mp, f))
                except OSError:
                    pass
        return name, "ok", time.time() - t0
    w = tempfile.mkdtemp(prefix="mdnr_", dir="/tmp")
    try:
        shutil.copy(conf, os.path.join(w, "chimera.oxdna"))
        shutil.copy(top, os.path.join(w, "chimera.top"))
        r = subprocess.run(["bash", RUNNER, w, STEPS, "80", "1e4", "cpu"],
                           capture_output=True, text=True, timeout=3600)
        rc = os.path.join(w, "md_pi", "relax_last.conf")
        if os.path.exists(rc) and os.path.getsize(rc) > 1000:
            os.makedirs(os.path.join(d, "md_pi"), exist_ok=True)
            shutil.copy(rc, out_conf)
            # also keep the topology used (init.top) for rendering
            it = os.path.join(w, "md_pi", "init.top")
            if os.path.exists(it):
                shutil.copy(it, os.path.join(d, "md_pi", "init.top"))
            return name, "ok", time.time() - t0
        return name, "md_fail", time.time() - t0
    except subprocess.TimeoutExpired:
        return name, "timeout", time.time() - t0
    except Exception as e:
        return name, "err:%s" % type(e).__name__, time.time() - t0
    finally:
        shutil.rmtree(w, ignore_errors=True)


def main():
    meta = load_meta()
    if "--selection" in sys.argv:
        sel = json.load(open(arg("--selection")))
        names = [it["name"] for it in sel]
    elif "--all-notrun" in sys.argv:
        names = [n for n, r in meta.items() if r.get("verdict") == "NOT_RUN"
                 and os.path.exists(os.path.join(ITER, n, "chimera.oxdna"))]
        if "--smallest-first" in sys.argv:
            names.sort(key=lambda n: meta[n].get("n_nt") or 1e9)
    else:
        print("need --selection FILE or --all-notrun")
        return
    if LIMIT:
        names = names[:LIMIT]
    print("MD screen: %d designs, steps=%s, workers=%d" % (len(names), STEPS, WORKERS), flush=True)
    done = ok = 0
    t0 = time.time()
    with open(PROG, "a") as pf, ProcessPoolExecutor(max_workers=WORKERS) as ex:
        futs = {ex.submit(run_one, n): n for n in names}
        for fu in as_completed(futs):
            n, status, dt = fu.result()
            done += 1
            if status in ("ok", "cached"):
                ok += 1
            pf.write(json.dumps({"name": n, "status": status, "sec": round(dt, 1),
                                 "t": round(time.time())}) + "\n")
            pf.flush()
            if done % 10 == 0 or done == len(names):
                el = time.time() - t0
                rate = done / el if el else 0
                eta = (len(names) - done) / rate / 3600 if rate else 0
                print("  [%5d/%5d] ok=%d last=%s(%s,%.0fs) rate=%.1f/min eta=%.1fh"
                      % (done, len(names), ok, n, status, dt, rate * 60, eta), flush=True)
    print("DONE: %d/%d relaxed in %.1f min" % (ok, len(names), (time.time() - t0) / 60), flush=True)


if __name__ == "__main__":
    main()
