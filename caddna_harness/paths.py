"""Portable path resolution for the harness — no machine-specific absolutes.

Every other module imports REPO / CONDA / CLAUDE / EMIT from here instead of
hardcoding `/home/dan/...`, so a fresh clone runs the generation + evaluation
pipeline on any machine (Linux dev host, a laptop, a CI runner) unchanged.

Resolution order (all overridable by env for unusual layouts):
  REPO   = $CADDNA_REPO   or the repo root inferred from this file's location
  CONDA  = $CADDNA_PYTHON or the active interpreter (sys.executable) — which is
           the cn24-agentic env when the harness is run as documented
  CLAUDE = $CADDNA_CLAUDE or whatever `claude` is on PATH
"""
import os
import sys
import shutil

# Repo root: $CADDNA_REPO, else a mirror recorded by `cadnagentic setup-backends` (the fallback that
# clones the real tool repos into the user's data dir so subprocess backends light up), else the parent
# of this package directory. The mirror config read is inlined so paths.py stays import-light.
def _mirror_repo():
    try:
        home = os.environ.get("CADDNA_HOME") or os.path.join(os.path.expanduser("~"), ".cadnagentic")
        cfg = os.path.join(home, "repo_path")
        if os.path.exists(cfg):
            r = open(cfg).read().strip()
            if r and os.path.isdir(r):
                return r
    except Exception:
        pass
    return None


REPO = (os.environ.get("CADDNA_REPO") or _mirror_repo()
        or os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Interpreter that runs the emitter subprocesses. The active interpreter is the
# cn24-agentic env when you `conda activate cn24-agentic` (as the README says),
# so sys.executable is correct without knowing the conda install path.
CONDA = os.environ.get("CADDNA_PYTHON") or sys.executable

# The Claude CLI (frontier `agent` backend). Absent is fine for the local/sdk paths.
CLAUDE = os.environ.get("CADDNA_CLAUDE") or shutil.which("claude") or "claude"

# Verified emitter/generator tools.
EMIT = os.path.join(REPO, "experiments", "chimera_v0")


def template(name):
    """Absolute path to a verified template JSON. Prefers the copy PACKAGED in the wheel
    (caddna_harness/data/templates/) so template-based tooling works on a bare `pip install` with no
    repo checkout, then falls back to REPO/templates/ for a dev tree. Raises if neither has it."""
    try:
        from importlib.resources import files
        cand = files("caddna_harness").joinpath("data", "templates", name)
        if cand.is_file():
            return str(cand)
    except Exception:
        pass
    for base in (os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "templates"),
                 os.path.join(REPO, "templates")):
        p = os.path.join(base, name)
        if os.path.exists(p):
            return p
    raise FileNotFoundError("verified template not found: %s" % name)
