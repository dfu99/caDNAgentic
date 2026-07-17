"""End-to-end single-shape pipeline: prompt -> design -> fidelity -> (oxDNA) -> render.

Composes the harness modules into the same flow the A/B runs per structure, for one shape, so
`caddna-gen pipeline "a 30 nm sphere"` exercises every stage as installable software. MD and the
full report are opt-in (they are slow / batch-oriented); generation + fidelity + a still render
always run.
"""
import os, time
from .generate import generate_agent
from . import fidelity as _fid
from . import oxdna as _ox
from . import viz as _viz


def run(prompt, model="opus", out_dir=None, shape="sphere", aspect=2.0,
        relax=False, video=False, timeout=1200, log=print):
    """Prompt -> design (metered agent) -> hull fidelity -> optional oxDNA relax + trajectory video.
    Returns a dict summarizing every stage with the exact token cost of generation."""
    t0 = time.time()
    out_dir = out_dir or os.path.join("/tmp", "caddna_pipe_%d" % int(t0))
    log("[gen] %r via %s ..." % (prompt, model))
    g = generate_agent(prompt, model=model, out_dir=out_dir, timeout=timeout)
    out = {"prompt": prompt, "model": g.model, "design_ok": g.ok, "design_dir": g.design_dir,
           "scaffold_nt": g.scaffold_nt, "n_nt": g.n_nt, "cost": g.cost, "notes": g.notes}
    if not g.ok:
        out["stage_failed"] = "generation"
        return out
    log("[fidelity] hull-IoU vs %s ..." % shape)
    out["fidelity"] = _fid.evaluate(g.design_dir, shape=shape, aspect=aspect)
    log("  fidelity: %s" % out["fidelity"])
    still = _viz.render_design_dir(g.design_dir, which="design")
    out["render"] = still
    if relax:
        log("[oxDNA] min+relax (local CPU) ...")
        out["relax"] = _ox.relax(g.design_dir)
        log("  relax: %s" % out["relax"].get("status"))
        if video and out["relax"].get("ok"):
            log("[video] trajectory ...")
            out["video"] = _viz.trajectory_video(g.design_dir)
    out["wall_s"] = round(time.time() - t0, 1)
    log("[done] %.0fs  $%.4f  design_ok=%s" % (out["wall_s"], (g.cost or {}).get("cost_usd", 0), g.ok))
    return out
