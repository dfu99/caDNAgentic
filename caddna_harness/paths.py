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

# Repo root = parent of this package directory. Independent of where it's cloned.
REPO = os.environ.get("CADDNA_REPO") or os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

# Interpreter that runs the emitter subprocesses. The active interpreter is the
# cn24-agentic env when you `conda activate cn24-agentic` (as the README says),
# so sys.executable is correct without knowing the conda install path.
CONDA = os.environ.get("CADDNA_PYTHON") or sys.executable

# The Claude CLI (frontier `agent` backend). Absent is fine for the local/sdk paths.
CLAUDE = os.environ.get("CADDNA_CLAUDE") or shutil.which("claude") or "claude"

# Verified emitter/generator tools.
EMIT = os.path.join(REPO, "experiments", "chimera_v0")
