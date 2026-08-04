"""caddna_harness — installable front-end for agentic DNA-origami generation + evaluation.

Prompt -> DNA structure, with the exact token/$ cost of generation measured on the Claude
subscription (no API key), plus the full downstream pipeline the A/B runs: objective hull
fidelity, oxDNA relaxation, rendering, and the canonical reports.

    from caddna_harness import generate
    r = generate("Make a sphere, 40 nm diameter", backend="agent", model="opus")
    print(r.scaffold_nt, r.cost["cost_usd"])         # exact, billed to the subscription

    from caddna_harness import router
    router.route("an octahedron")            # pure-Python native engine, no external tool

Import policy: importing this package (for the CLI, `cost`, or the in-process native router) must
NOT drag in matplotlib / scipy / oxDNA or any code that lives outside the wheel. The light core
below is eager; the heavier / optional submodules (fidelity, oxdna, viz, report, ab, pipeline,
router, methods, ...) load lazily on first attribute access, so a clean `pip install` of just this
package imports and runs the standalone paths with zero repo files present.
"""
from .core import CostMeter, Usage, GenResult
from .generate import generate, generate_sdk, generate_local, generate_agent, generate_native
from .agent import run_agent, AgentRun, resolve_model, MODEL_ALIASES
from .exporters import export
from .permute import permute

# Loaded lazily via __getattr__ (PEP 562) — never at package import time.
_LAZY = frozenset({
    "study", "fidelity", "fidelity_target", "oxdna", "viz", "report", "ab", "pipeline",
    "methods", "router", "repl", "proc_mesh", "geom_profiles", "polyhedra", "hull_iou",
    "report_single", "route", "cli", "benchmark", "glyph2d", "chat", "ui", "tui", "version",
    "cadnano_verify", "cadnano_ops", "oxdna_input", "dnaxis_rings", "perdix2d", "cadnano_oxdna",
    "backend_report", "setup_backends", "cadnano_generate", "mesh_dx", "talos_bundle",
    "vhelix_relax", "stress_bench", "structure_evals", "verify_loop",
    "cadnano_staples", "ab_native_vs_agent", "synth_loop",
})


def __getattr__(name):
    if name in _LAZY:
        import importlib
        mod = importlib.import_module("." + name, __name__)
        globals()[name] = mod
        return mod
    raise AttributeError("module %r has no attribute %r" % (__name__, name))


def __dir__():
    return sorted(set(globals()) | _LAZY)


__all__ = ["CostMeter", "Usage", "GenResult", "generate", "generate_sdk", "generate_local",
           "generate_agent", "run_agent", "AgentRun", "resolve_model", "MODEL_ALIASES",
           "export", "permute", "router", "methods", "fidelity", "oxdna", "viz", "report",
           "ab", "pipeline", "study"]
__version__ = "0.3.0"
