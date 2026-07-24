"""Reports — the canonical per-trial design infographic + the A/B verdict figure.

These drive the committed report builders verbatim, so the harness emits the SAME fixed
7-column report (Trial notes | Prompt | Token cost | bp | Schematic | Design | Relaxed) the
project standardized as the design-infographic skill, plus the Fable-vs-Opus verdict figure.
Running them here means "installable software" produces byte-for-byte the same deliverables as
the in-session pipeline.
"""
import os, glob, subprocess, sys

REPO = os.environ.get("CADDNA_REPO") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(REPO, "scripts")
FIG = os.path.join(REPO, "figures")

EXPERIMENTS = ("ab", "ab_fidelity", "fidelity", "permute", "all")


def infographic(experiment="ab_fidelity", timeout=1800):
    """Build the per-trial design-infographic PDF for an experiment (design_infographic.py).
    Returns the newest matching report PDF path."""
    if experiment not in EXPERIMENTS:
        raise ValueError("experiment must be one of %s" % (EXPERIMENTS,))
    proc = subprocess.run([sys.executable, os.path.join(SCRIPTS, "design_infographic.py"),
                           "--experiment", experiment], cwd=REPO, capture_output=True, text=True, timeout=timeout)
    pdfs = sorted(glob.glob(os.path.join(FIG, "report_%s_*.pdf" % experiment)), key=os.path.getmtime)
    return {"ok": proc.returncode == 0 and bool(pdfs), "pdf": pdfs[-1] if pdfs else None,
            "log_tail": (proc.stdout or proc.stderr)[-400:]}


def verdict_figure(timeout=600):
    """Build the Fable-vs-Opus A/B verdict figure (ab_fidelity_summary.py)."""
    proc = subprocess.run([sys.executable, os.path.join(SCRIPTS, "ab_fidelity_summary.py")],
                          cwd=REPO, capture_output=True, text=True, timeout=timeout)
    pngs = sorted(glob.glob(os.path.join(FIG, "ab_fidelity_summary_*.png")), key=os.path.getmtime)
    return {"ok": proc.returncode == 0 and bool(pngs), "png": pngs[-1] if pngs else None,
            "log_tail": (proc.stdout or proc.stderr)[-400:]}
