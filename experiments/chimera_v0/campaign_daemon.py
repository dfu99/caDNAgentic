#!/usr/bin/env python3
"""Self-refilling campaign daemon — NEVER stops (PI 2026-06-17: "WHAT CAUSED THE
CAMPAIGN TO STOP?"). Root cause of the stall: the watcher loop required the agent
to queue each next wave, and the agent treated milestones as stop points. This
daemon removes the agent from the critical path: it generates a fresh design every
cycle, runs MD, archives it, and repeats forever. Run detached:
    nohup python3 campaign_daemon.py >logs/daemon.log 2>&1 &

EVERY structure ever tried is kept under iterations/<name>/ (never deleted) and
appended to designs/all_structures_manifest.jsonl for the future "collage of every
single design" walk.
"""
import os, sys, json, time, random, subprocess, glob, math
EXP = os.path.dirname(os.path.abspath(__file__))
ITER = os.path.join(EXP, "iterations")
ROOT = os.path.abspath(os.path.join(EXP, "..", ".."))
MANIFEST = os.path.join(ROOT, "designs", "all_structures_manifest.jsonl")
HEARTBEAT = os.path.join(EXP, "logs", "daemon_heartbeat.txt")
COUNTER = os.path.join(EXP, "logs", "daemon_counter.txt")
os.makedirs(os.path.dirname(HEARTBEAT), exist_ok=True)

def sh(cmd, timeout=1800):
    try:
        r = subprocess.run(cmd, shell=True, cwd=EXP, capture_output=True, text=True, timeout=timeout)
        return r.returncode, r.stdout, r.stderr
    except subprocess.TimeoutExpired:
        return 124, "", "timeout"

def base_tube():
    """Ensure a straight DNAxiS tube exists for space-curve bending."""
    t = "/tmp/straight_tube/hemisphere.top"
    if not os.path.exists(t):
        sh("conda run -n cn24-agentic python emit_hemisphere_dnaxis.py --shape capsule "
           "--radius 8 --aspect 6 --out /tmp/straight_tube --scaf p8064", timeout=600)
    return ("/tmp/straight_tube/hemisphere.top", "/tmp/straight_tube/hemisphere.oxdna")

def write_ply(path, V, F):
    with open(path, "w") as f:
        f.write("ply\nformat ascii 1.0\nelement vertex %d\nproperty float x\nproperty float y\nproperty float z\n"
                "element face %d\nproperty list uchar int vertex_index\nend_header\n" % (len(V), len(F)))
        for v in V: f.write("%.4f %.4f %.4f\n" % (v[0], v[1], v[2]))
        for fc in F: f.write(("%d " % len(fc)) + " ".join(map(str, fc)) + "\n")

def gen_polyhedron(out, R):
    import numpy as np
    kind = random.choice(["octahedron", "cube", "tetrahedron", "icosahedron"])
    P = os.path.join(EXP, "custom_ply", "daemon_%s.ply" % kind)
    if kind == "octahedron":
        write_ply(P, [[R,0,0],[-R,0,0],[0,R,0],[0,-R,0],[0,0,R],[0,0,-R]],
                  [[0,2,4],[2,1,4],[1,3,4],[3,0,4],[2,0,5],[1,2,5],[3,1,5],[0,3,5]])
    elif kind == "tetrahedron":
        write_ply(P, [[R,R,R],[R,-R,-R],[-R,R,-R],[-R,-R,R]], [[0,1,2],[0,3,1],[0,2,3],[1,3,2]])
    elif kind == "cube":
        c=R/math.sqrt(3); V=[[x,y,z] for x in(-c,c) for y in(-c,c) for z in(-c,c)]
        write_ply(P, V, [[0,1,3,2],[4,6,7,5],[0,2,6,4],[1,5,7,3],[0,4,5,1],[2,3,7,6]])
    else:
        phi=(1+5**0.5)/2; s=R/math.sqrt(1+phi*phi)
        V=[[-1,phi,0],[1,phi,0],[-1,-phi,0],[1,-phi,0],[0,-1,phi],[0,1,phi],[0,-1,-phi],[0,1,-phi],
           [phi,0,-1],[phi,0,1],[-phi,0,-1],[-phi,0,1]]
        V=[[x*s,y*s,z*s] for x,y,z in V]
        F=[[0,11,5],[0,5,1],[0,1,7],[0,7,10],[0,10,11],[1,5,9],[5,11,4],[11,10,2],[10,7,6],[7,1,8],
           [3,9,4],[3,4,2],[3,2,6],[3,6,8],[3,8,9],[4,9,5],[2,4,11],[6,2,10],[8,6,7],[9,8,1]]
        write_ply(P, V, F)
    # turns=4: turns=3 triggers tacoxDNA "circular strand" failures on these meshes
    rc,_,_ = sh("conda run -n cn24-agentic python emit_mesh_pydaedalus.py --ply %s --out %s --turns 4" % (P, out))
    return "polyhedron:%s" % kind

def gen_sor(out):
    shape = random.choice(["sphere","ellipsoid","cone","paraboloid","capsule"])
    R = random.choice([10,11,12,13,14,16]); asp = round(random.uniform(1.0,2.6),1)
    sh("conda run -n cn24-agentic python emit_hemisphere_dnaxis.py --shape %s --radius %d --aspect %s "
       "--out %s --scaf p8064" % (shape, R, asp, out), timeout=600)
    for ext in ("top","oxdna"):
        src=os.path.join(out,"hemisphere.%s"%ext); dst=os.path.join(out,"chimera.%s"%ext)
        if os.path.exists(src): subprocess.run(["cp",src,dst])
    return "sor:%s_R%d_a%s" % (shape, R, asp)

def gen_spacecurve(out, top, conf):
    # valid bend_oxdna modes only (no "ring" — a 360deg arc already closes a ring)
    mode = random.choice(["arc","scurve","wave","helix","coil"])
    args = "--mode %s" % mode
    if mode in ("arc","scurve"): args += " --bend-deg %d" % random.choice([60,90,120,180,240,300,360])
    elif mode == "wave": args += " --bend-deg %d --n-wave %d" % (random.choice([120,200,240]), random.choice([3,4,5]))
    else: args += " --bend-deg %d --twist-deg %d" % (random.choice([180,240,360]), random.choice([90,120,180,240,360,540]))
    os.makedirs(out, exist_ok=True)
    sh("python bend_oxdna.py --top %s --conf %s %s --out-top %s/chimera.top --out-conf %s/chimera.oxdna"
       % (top, conf, args, out, out))
    return "spacecurve:%s" % args.replace("--","").replace(" ","_")

def nt_of(d):
    t=os.path.join(d,"chimera.top")
    if not os.path.exists(t): return 0
    try: return int(open(t).readline().split()[0])
    except: return 0

import threading
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED

_clock = threading.Lock()   # protects the counter
_mlock = threading.Lock()   # protects the manifest append
_TOP = [None]; _CONF = [None]

def do_one(i):
    fam = i % 3
    name = "auto_%05d" % i
    out = os.path.join(ITER, name)
    os.makedirs(out, exist_ok=True)
    open(HEARTBEAT, "w").write("cycle %d  %s  family=%d\n" % (i, time.strftime("%Y-%m-%d %H:%M:%S"), fam))
    try:
        if fam == 0: desc = gen_polyhedron(out, random.choice([16,18,20]))
        elif fam == 1: desc = gen_sor(out)
        else:
            if not _TOP[0] or not os.path.exists(_TOP[0]): _TOP[0], _CONF[0] = base_tube()
            desc = gen_spacecurve(out, _TOP[0], _CONF[0])
    except Exception as e:
        desc = "GENFAIL:%s" % e
    nt = nt_of(out)
    verdict = "NOT_RUN"; frac = None
    if 0 < nt <= 16500 and os.path.exists(os.path.join(out,"chimera.top")):
        if not os.path.exists(os.path.join(out,"chimera.conf")) and os.path.exists(os.path.join(out,"chimera.oxdna")):
            subprocess.run(["cp",os.path.join(out,"chimera.oxdna"),os.path.join(out,"chimera.conf")])
        sh("bash md_campaign.sh %s" % out, timeout=7200)   # 2h: N-way GPU sharing slows each relax ~4-7x
        dj = os.path.join(out,"md_pi","disassoc.json")
        if os.path.exists(dj):
            try:
                D=json.load(open(dj)); verdict=D.get("verdict","?"); frac=D.get("final",{}).get("frac")
            except: pass
    rec = {"i": i, "name": name, "desc": desc, "n_nt": nt, "verdict": verdict,
           "frac": frac, "ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "dir": "experiments/chimera_v0/iterations/%s" % name}
    with _mlock:
        with open(MANIFEST, "a") as f: f.write(json.dumps(rec) + "\n")
    # NEVER delete iteration dirs — every structure ever tried is kept (PI archive directive)
    return verdict

def _resume_index():
    """Next-design counter, robust to a missing/empty/corrupt counter file.
    An EMPTY daemon_counter.txt silently crash-looped this daemon for ~2 weeks
    (2026-06-22 -> 07-06): int('') raises ValueError at startup, BEFORE the first
    heartbeat write, so the 30-min watchdog kept "relaunching" a daemon that never
    actually lived (it only checks heartbeat age, not exit status). On any counter
    failure, resume from the highest existing auto_NNNNN so we always move FORWARD;
    never fall back to 0, which would re-generate + re-MD thousands of existing designs."""
    try:
        v = open(COUNTER).read().strip()
        if v:
            return int(v)
    except Exception:
        pass
    mx = 0
    for d in glob.glob(os.path.join(ITER, "auto_*")):
        try:
            mx = max(mx, int(os.path.basename(d).split("_")[1]))
        except Exception:
            pass
    return mx


def main():
    random.seed()  # wall-clock seed; daemon, not a workflow
    N = int(os.environ.get("DAEMON_WORKERS", "4"))   # concurrent designs -> saturate the GPU
    os.environ["RUNPOD_SLOTS"] = str(N)              # run_md_runpod allows N concurrent MD jobs
    _TOP[0], _CONF[0] = base_tube()
    i = _resume_index()
    def claim():
        nonlocal i
        with _clock:
            i += 1; open(COUNTER, "w").write(str(i)); return i
    with ThreadPoolExecutor(max_workers=N) as ex:
        futures = set()
        while True:
            while len(futures) < N:                  # keep N designs in flight at all times
                futures.add(ex.submit(do_one, claim()))
            done, futures = wait(futures, return_when=FIRST_COMPLETED)
            time.sleep(1)

if __name__ == "__main__":
    main()
