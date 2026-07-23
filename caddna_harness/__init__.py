"""caddna_harness — installable front-end for agentic DNA-origami generation + evaluation.

Prompt -> DNA structure, with the exact token/$ cost of generation measured on the Claude
subscription (no API key), plus the full downstream pipeline the A/B runs: objective hull
fidelity, oxDNA relaxation, rendering, and the canonical reports.

    from caddna_harness import generate
    r = generate("Make a sphere, 40 nm diameter", backend="agent", model="opus")
    print(r.scaffold_nt, r.cost["cost_usd"])         # exact, billed to the subscription

    from caddna_harness import ab, pipeline, fidelity, oxdna, viz, report
    ab.run_ab(["sphere_30nm"], models=("fable", "opus"))   # the Fable-vs-Opus A/B, as software
    pipeline.run("a 30 nm sphere", relax=True, video=True) # one shape, every stage
"""
from .core import CostMeter, Usage, GenResult
from .generate import generate, generate_sdk, generate_local, generate_agent
from .agent import run_agent, AgentRun, resolve_model, MODEL_ALIASES
from .exporters import export
from .permute import permute
from . import study, fidelity, oxdna, viz, report, ab, pipeline

__all__ = ["CostMeter", "Usage", "GenResult", "generate", "generate_sdk", "generate_local",
           "generate_agent", "run_agent", "AgentRun", "resolve_model", "MODEL_ALIASES",
           "export", "permute", "study", "fidelity", "oxdna", "viz", "report", "ab", "pipeline"]
__version__ = "0.2.0"
