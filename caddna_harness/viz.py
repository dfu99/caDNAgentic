"""Visualization — still structure renders and MD trajectory videos.

Reuses the project's proven renderers so harness output is pixel-identical to the reports:
  - render_structure : the exact per-cell renderer the design-infographic reports use
  - trajectory_video : drives scripts/render_traj_video.py (ideal -> relaxed frames -> mp4)

The PI's standing instruction is to attach the rendered trajectory video when reporting an MD
run, not just the verdict (memory: send-trajectory-video).
"""
import os, sys, subprocess

REPO = os.environ.get("CADDNA_REPO") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(REPO, "scripts")
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)


def render_structure(top, conf, out_png):
    """Render one DNA structure (top+conf) to a PNG using the report renderer."""
    import design_infographic as di
    di.render_structure(top, conf, out_png)
    return out_png if os.path.exists(out_png) else None


def render_design_dir(design_dir, out_png=None, which="design"):
    """Render a design directory's {design|relaxed}.{top,oxdna/conf} to PNG."""
    out_png = out_png or os.path.join(design_dir, which + ".png")
    if which == "relaxed":
        top = os.path.join(design_dir, "relaxed.top"); conf = os.path.join(design_dir, "relaxed.conf")
        if not os.path.exists(top):
            top = os.path.join(design_dir, "design.top")
    else:
        top = os.path.join(design_dir, "design.top"); conf = os.path.join(design_dir, "design.oxdna")
    if not (os.path.exists(top) and os.path.exists(conf)):
        return None
    return render_structure(top, conf, out_png)


def trajectory_video(design_dir, out=None, fps=3, timeout=1200):
    """Render an MD trajectory (ideal -> relaxed) to an mp4 via the proven script.
    Needs design.top + traj_relax.dat in design_dir (produced by the relax stage)."""
    cmd = [sys.executable, os.path.join(SCRIPTS, "render_traj_video.py"), design_dir]
    if out:
        cmd.append(out)
    cmd += ["--fps", str(fps)]
    proc = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True, timeout=timeout)
    line = next((l for l in proc.stdout.splitlines() if l.startswith("wrote ")), "")
    path = line.split()[1] if line else None
    return {"ok": bool(path), "path": path, "log": (proc.stdout or proc.stderr)[-300:]}
