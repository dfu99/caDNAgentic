"""oxDNA relaxation — the MD stage of the pipeline, decoupled from generation.

The A/B relaxes designs as an idempotent batch (scripts/relax_ab_fidelity.sh): a proven
oxDNA min -> relax protocol on the LOCAL CPU build, skipping any design already relaxed so it
survives interruption. This module exposes that same protocol as installable software — one
design at a time (relax) or the whole experiment tree (relax_batch, which drives the committed
shell script verbatim so there is exactly one relaxation recipe).

MD is deliberately SEPARATE from the agent: the agent produces design.oxdna/.top only; MD runs
afterward. That decoupling is a hard-won lesson — in-session workflows die on teardown and long
MD oversubscribes the box (planning checkpoint 2026-07-15).
"""
import os, shutil, subprocess

REPO = os.environ.get("CADDNA_REPO") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OXDNA = os.path.join(REPO, ".repos", "oxDNA", "build", "bin", "oxDNA")
# proven min/relax inputs from the original A/B (staged min_backbone_force, John thermostat, etc.)
TEMPLATE = os.path.join(REPO, "experiments", "ab_test", "opus", "block_20x20x10")
BATCH_SCRIPT = os.path.join(REPO, "scripts", "relax_ab_fidelity.sh")


def available():
    return os.path.exists(OXDNA)


def relax(design_dir, min_timeout=300, relax_timeout=480):
    """Min + relax one design directory in place (idempotent: skips if relaxed.conf exists).

    Reads design.oxdna/.top, writes relaxed.conf/relaxed.top. Returns a status dict. Uses the
    LOCAL CPU oxDNA build and the committed proven min/relax inputs — no pod, no GPU.
    """
    d = design_dir
    if os.path.exists(os.path.join(d, "relaxed.conf")):
        return {"ok": True, "status": "skip(done)", "relaxed": os.path.join(d, "relaxed.conf")}
    if not (os.path.exists(os.path.join(d, "design.top")) and os.path.exists(os.path.join(d, "design.oxdna"))):
        return {"ok": False, "status": "skip(nodesign)", "note": "no design.top/.oxdna"}
    if not available():
        return {"ok": False, "status": "no_oxdna", "note": "local oxDNA not built at %s" % OXDNA}
    for f in ("input_min", "input_relax"):
        src = os.path.join(TEMPLATE, f)
        if not os.path.exists(src):
            return {"ok": False, "status": "no_template", "note": "missing %s" % src}
        shutil.copy(src, os.path.join(d, f))
    # minimization
    with open(os.path.join(d, "min.log"), "w") as log:
        try:
            subprocess.run([OXDNA, "input_min"], cwd=d, stdout=log, stderr=subprocess.STDOUT, timeout=min_timeout)
        except subprocess.TimeoutExpired:
            pass
    if not os.path.exists(os.path.join(d, "min_last.conf")):
        return {"ok": False, "status": "FAIL(min)", "note": "no min_last.conf"}
    # relaxation (oxDNA writes lastconf on SIGTERM, so a timed-out relax still leaves a partial relaxed.conf)
    with open(os.path.join(d, "relax.log"), "w") as log:
        try:
            subprocess.run([OXDNA, "input_relax"], cwd=d, stdout=log, stderr=subprocess.STDOUT, timeout=relax_timeout)
        except subprocess.TimeoutExpired:
            pass
    if os.path.exists(os.path.join(d, "relaxed.conf")):
        shutil.copy(os.path.join(d, "design.top"), os.path.join(d, "relaxed.top"))
        return {"ok": True, "status": "OK", "relaxed": os.path.join(d, "relaxed.conf")}
    return {"ok": False, "status": "FAIL(relax)", "note": "no relaxed.conf"}


def relax_batch(root=None, n_parallel=6):
    """Relax an entire experiment tree by driving the committed idempotent batch script
    (scripts/relax_ab_fidelity.sh). This is the exact recipe the A/B uses. Returns the tail
    of the batch log with the relaxed=<n>/<total> summary line."""
    env = dict(os.environ)
    proc = subprocess.run(["bash", BATCH_SCRIPT, str(n_parallel)], cwd=REPO, capture_output=True,
                          text=True, env=env, timeout=6 * 3600)
    tail = "\n".join((proc.stdout or "").splitlines()[-8:])
    summary = next((l for l in (proc.stdout or "").splitlines() if l.startswith("ALL_RELAX_DONE")), "")
    return {"ok": proc.returncode == 0, "summary": summary, "log_tail": tail}


# --- remote GPU relaxation (RunPod) ------------------------------------------
# There is usually no local CUDA build (e.g. macOS), so MD offloads to a RunPod pod's CUDA
# oxDNA. This drives a self-contained CPU-min -> CUDA-MD-relax protocol (remote_relax.sh,
# shipped as package data) on the pod, so remote relax has no dependency on the repo's
# experiments/ scripts. The pod's oxDNA (default /workspace/oxDNA/build/bin/oxDNA) is used.
REMOTE_SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "remote_relax.sh")


def _pod():
    """Pod connection from env: RUNPOD_HOST / RUNPOD_PORT / RUNPOD_KEY (key defaults to ~/.ssh/runpod_key)."""
    host = os.environ.get("RUNPOD_HOST")
    port = os.environ.get("RUNPOD_PORT")
    key = os.environ.get("RUNPOD_KEY") or os.path.expanduser("~/.ssh/runpod_key")
    return host, port, key


def relax_remote(design_dir, steps="1e6", box=80, min_steps="1e4", timeout=3600):
    """Min + CUDA-MD-relax one design on a remote RunPod GPU, in place (idempotent).

    Pushes design.oxdna/.top to the pod, runs the packaged CPU-min -> CUDA relax protocol on
    the pod's oxDNA build, pulls relax_last.conf back as relaxed.conf (+ relaxed.top). Pod
    connection comes from RUNPOD_HOST/RUNPOD_PORT/RUNPOD_KEY. Returns a status dict.
    """
    d = os.path.abspath(design_dir)
    if os.path.exists(os.path.join(d, "relaxed.conf")):
        return {"ok": True, "status": "skip(done)", "relaxed": os.path.join(d, "relaxed.conf")}
    top, conf = os.path.join(d, "design.top"), os.path.join(d, "design.oxdna")
    if not (os.path.exists(top) and os.path.exists(conf)):
        return {"ok": False, "status": "skip(nodesign)", "note": "no design.top/.oxdna in %s" % d}
    if not os.path.exists(REMOTE_SCRIPT):
        return {"ok": False, "status": "no_script", "note": "missing %s" % REMOTE_SCRIPT}
    host, port, key = _pod()
    if not (host and port):
        return {"ok": False, "status": "no_pod", "note": "set RUNPOD_HOST and RUNPOD_PORT (RUNPOD_KEY optional)"}
    rt = "root@%s" % host
    # Stage on the pod's LOCAL overlay disk, not the networked /workspace volume: MooseFS
    # returns spurious scp "write ... Failure" on multi-MB writes (data lands but scp exits
    # non-zero). oxDNA itself still runs from /workspace/oxDNA (env OXDNA in the script).
    rdir = "/root/runs/%s" % (os.path.basename(d.rstrip("/")) or "design")
    ssh = ["ssh", "-o", "ConnectTimeout=20", "-o", "ServerAliveInterval=30",
           "-o", "StrictHostKeyChecking=accept-new", "-p", str(port), "-i", key]
    scp = ["scp", "-P", str(port), "-i", key]

    def sh(cmd, t=timeout):
        return subprocess.run(ssh + [rt, cmd], capture_output=True, text=True, timeout=t)

    def push(src, dst):
        return subprocess.run(scp + [src, "%s:%s" % (rt, dst)], capture_output=True, text=True, timeout=600)

    # 1) push protocol + design (the remote script expects chimera.top / chimera.oxdna)
    sh("mkdir -p %s" % rdir, t=60)
    sh("python3 -c 'import numpy' 2>/dev/null || pip install -q numpy", t=600)  # recenter step needs numpy
    if push(REMOTE_SCRIPT, "/root/run_md.sh").returncode != 0:
        return {"ok": False, "status": "FAIL(push_script)"}
    sh("chmod +x /root/run_md.sh", t=60)
    if push(top, "%s/chimera.top" % rdir).returncode != 0 or push(conf, "%s/chimera.oxdna" % rdir).returncode != 0:
        return {"ok": False, "status": "FAIL(push_design)"}
    # 2) CPU-min -> CUDA-MD-relax on the pod GPU
    run = sh("nvidia-smi --query-gpu=name --format=csv,noheader; bash /root/run_md.sh %s %s %s %s"
             % (rdir, steps, box, min_steps))
    # 3) pull the relaxed conf back
    got = subprocess.run(scp + ["%s:%s/md_pi/relax_last.conf" % (rt, rdir), os.path.join(d, "relaxed.conf")],
                         capture_output=True, text=True, timeout=600)
    relaxed = os.path.join(d, "relaxed.conf")
    if os.path.exists(relaxed) and os.path.getsize(relaxed) > 1000:
        shutil.copy(top, os.path.join(d, "relaxed.top"))
        return {"ok": True, "status": "OK(remote-gpu)", "relaxed": relaxed,
                "pod": "%s:%s" % (host, port), "gpu": (run.stdout or "").strip().splitlines()[:1]}
    return {"ok": False, "status": "FAIL(remote)",
            "note": (got.stderr or run.stderr or run.stdout or "")[-400:]}
