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

REPO = "/home/dan/Documents/code/caDNAgentic"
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
