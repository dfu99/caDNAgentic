"""MD folding-quality scorer — the REAL arbiter for the staple/crossover optimization.

The proxy (staple_eval) only sees staple LENGTHS. What actually matters is whether the nick + crossover
layout holds the object together under molecular dynamics: a good layout keeps every backbone bond near
its rest length and the object near its designed shape; a bad one (short staples, off-phase crossovers,
gaps) locally unravels — bonds over-stretch and the radius of gyration swells.

This runs oxDNA on a RunPod GPU (the local CUDA driver is mismatched — see run_md_runpod.sh): ship
design.top + design.oxdna, minimize + short CUDA MD (DNA2, the PI's proven params), pull the relaxed
conf back, and score:
    rg_growth        Rg(relaxed)/Rg(initial) - 1     (lower = holds shape; the object didn't swell)
    bond_frac_gt1nm  fraction of backbone bonds > 1 nm in the relaxed conf (over-stretch)
    md_cost          rg_growth + bond_frac_gt1nm     (single scalar, lower = better fold)

Pod connection comes from env (RUNPOD_HOST/PORT/KEY) or the pod arg; defaults match the launcher.
"""
import math
import os
import subprocess

_UNIT_NM = 0.8518                       # 1 oxDNA length unit in nm

# Proven CUDA MD relax params (from experiments/.../md_pi/input_relax), short steps for a loop metric.
_INPUT_RELAX = """backend = CUDA
backend_precision = mixed
interaction_type = DNA2
sim_type = MD
CUDA_list = verlet
CUDA_sort_every = 0
use_edge = 1
edge_n_forces = 1
salt_concentration = 0.5
verlet_skin = 0.05
max_backbone_force = 5
max_backbone_force_far = 1
T = 300K
dt = {dt}
thermostat = john
diff_coeff = 0.5
seed = {seed}
newtonian_steps = 103
max_density_multiplier = 10
cells_auto_optimisation = true
steps = {steps}
refresh_vel = 1
print_conf_interval = {pci}
conf_file = design.oxdna
topology = design.top
lastconf_file = relax_last.conf
trajectory_file = traj.dat
energy_file = energy.dat
restart_step_counter = 1
print_energy_every = {pci}
time_scale = linear
max_io = 100.
"""


def _pod_config():
    """Pod connection from ~/.cadnagentic/runpod.json (survives pod restarts — the launch agent and
    manual runs both read it; update this one file when the pod IP/port changes)."""
    import json
    home = os.environ.get("CADDNA_HOME") or os.path.join(os.path.expanduser("~"), ".cadnagentic")
    try:
        with open(os.path.join(home, "runpod.json")) as f:
            return json.load(f)
    except Exception:
        return {}


def _pod(pod=None):
    cfg = _pod_config()
    pod = pod or {}
    host = pod.get("host") or os.environ.get("RUNPOD_HOST") or cfg.get("host")
    port = str(pod.get("port") or os.environ.get("RUNPOD_PORT") or cfg.get("port") or "")
    key = (pod.get("key") or os.environ.get("RUNPOD_KEY") or cfg.get("key")
           or os.path.expanduser("~/.ssh/runpod_key"))
    return host, port, key


def _ssh(host, port, key):
    return ["ssh", "-o", "StrictHostKeyChecking=no", "-o", "ConnectTimeout=20",
            "-p", port, "-i", key, "root@%s" % host]


def _conf_positions(path):
    """Parse an oxDNA conf/dat -> list of (x,y,z) center-of-mass positions (first 3 cols after 3 headers)."""
    pos = []
    with open(path) as f:
        lines = f.readlines()
    for ln in lines[3:]:
        p = ln.split()
        if len(p) >= 3:
            try:
                pos.append((float(p[0]), float(p[1]), float(p[2])))
            except ValueError:
                pass
    return pos


def _rg(pos):
    n = len(pos)
    if n < 2:
        return 0.0
    cx = sum(p[0] for p in pos) / n
    cy = sum(p[1] for p in pos) / n
    cz = sum(p[2] for p in pos) / n
    return math.sqrt(sum((p[0] - cx) ** 2 + (p[1] - cy) ** 2 + (p[2] - cz) ** 2 for p in pos) / n)


def _bond_frac_gt1nm(top_path, conf_path):
    """Fraction of adjacent-in-strand backbone bonds longer than 1 nm in `conf` (over-stretch)."""
    # topology line i (after header) = strand base3 base5 : neighbours by index in the same strand
    with open(top_path) as f:
        tlines = f.readlines()
    n = int(tlines[0].split()[0])
    nxt = {}
    for i in range(n):
        p = tlines[1 + i].split()
        # p = [strand, base, prime3_idx, prime5_idx]; prime3 neighbour is a bond partner
        p3 = int(p[2])
        if p3 >= 0:
            nxt[i] = p3
    pos = _conf_positions(conf_path)
    if len(pos) < n:
        return 1.0
    over = tot = 0
    for i, j in nxt.items():
        if i < len(pos) and j < len(pos):
            d = math.sqrt(sum((pos[i][k] - pos[j][k]) ** 2 for k in range(3))) * _UNIT_NM
            tot += 1
            if d > 1.0:
                over += 1
    return (over / tot) if tot else 1.0


def score_md(design_dir, steps=200000, pod=None, timeout=None, dt=0.001, seed=42, log=lambda *a: None):
    """Ship design.top/.oxdna in `design_dir` to the pod, run CUDA MD, pull relax_last.conf, score.
    Returns {ok, rg_initial, rg_final, rg_growth, bond_frac_gt1nm, md_cost, note}.

    NOTE: 150k steps is too short — the metric is dominated by UNRELAXED initial crossover stress
    (bond_frac ~0.27), which drops to ~0.10 by 1M steps. Use >=1M steps for a discriminating folding
    signal. timeout auto-scales with steps (a fixed 900s spuriously times out 1M runs under contention)."""
    if timeout is None:
        timeout = max(3600, int(steps / 150))          # generous: a SHARED/contended GPU runs slow
    host, port, key = _pod(pod)
    import glob as _glob
    def _find(exts):
        for base in ("design", "cadnano"):
            for e in exts:
                p = os.path.join(design_dir, base + e)
                if os.path.exists(p):
                    return p
        g = _glob.glob(os.path.join(design_dir, "*" + exts[0]))
        return g[0] if g else None
    top = _find([".top"])
    conf = _find([".oxdna", ".conf", ".dat"])
    if not (host and top and conf):
        return {"ok": False, "note": "missing pod host or .top/.oxdna in %s" % design_dir}
    name = os.path.basename(os.path.normpath(design_dir))
    remote = "/workspace/mdopt/%s" % name
    ssh = _ssh(host, port, key)
    scp = ["scp", "-o", "StrictHostKeyChecking=no", "-P", port, "-i", key]
    pci = max(steps // 4, 1)
    inp = os.path.join(design_dir, "input_relax")
    with open(inp, "w") as f:
        f.write(_INPUT_RELAX.format(steps=int(steps), pci=int(pci), dt=dt, seed=int(seed)))
    try:
        subprocess.run(ssh + ["mkdir -p %s" % remote], capture_output=True, timeout=60)
        subprocess.run(scp + [top, conf, inp, "root@%s:%s/" % (host, remote)],
                       capture_output=True, timeout=180, check=True)
        # normalize the uploaded names to what input_relax references; find oxDNA (path varies by pod
        # instance — /root on the original, /workspace persistent volume on a fresh restart)
        cmd = ("cd %s && cp -f %s design.top && cp -f %s design.oxdna && "
               "OXDNA=$(command -v oxDNA || ls /root/oxDNA/build/bin/oxDNA "
               "/workspace/*/oxDNA/build/bin/oxDNA 2>/dev/null | head -1) && "
               "$OXDNA input_relax > oxdna.log 2>&1; "
               "tail -3 oxdna.log" % (remote, os.path.basename(top), os.path.basename(conf)))
        r = subprocess.run(ssh + [cmd], capture_output=True, text=True, timeout=timeout)
        log("[md] %s: %s" % (name, (r.stdout or "").strip()[-120:]))
        subprocess.run(scp + ["root@%s:%s/relax_last.conf" % (host, remote),
                              os.path.join(design_dir, "relax_last.conf")],
                       capture_output=True, timeout=120, check=True)
    except subprocess.CalledProcessError as e:
        return {"ok": False, "note": "pod transfer/run failed: %s" % (e.stderr or e)[:120]}
    except subprocess.TimeoutExpired:
        return {"ok": False, "note": "pod MD timed out"}
    relaxed = os.path.join(design_dir, "relax_last.conf")
    if not os.path.exists(relaxed) or os.path.getsize(relaxed) < 100:
        return {"ok": False, "note": "no relax_last.conf returned"}
    rg0 = _rg(_conf_positions(conf))
    rg1 = _rg(_conf_positions(relaxed))
    growth = (rg1 / rg0 - 1.0) if rg0 else 0.0
    frac = _bond_frac_gt1nm(top, relaxed)
    return {"ok": True, "rg_initial": round(rg0, 2), "rg_final": round(rg1, 2),
            "rg_growth": round(growth, 4), "bond_frac_gt1nm": round(frac, 4),
            "md_cost": round(abs(growth) + frac, 4), "steps": int(steps)}
