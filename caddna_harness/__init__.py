"""caddna_harness — installable front-end for agentic DNA-origami generation.

Prompt -> DNA structure, with the token/$ cost of generation measured, plus export
to oxDNA (native) and PDB, and a repeatability + prompt-robustness study runner.

    from caddna_harness import generate, export, CostMeter
    r = generate("Make a sphere, 40 nm diameter", backend="sdk")
    print(r.cost)            # {'model':..., 'total_tokens':..., 'cost_usd':...}
    export(r.design_dir, "out", formats=["oxdna", "pdb"])
"""
from .core import CostMeter, Usage, GenResult
from .generate import generate, generate_sdk, generate_local
from .exporters import export
from .permute import permute
from . import study

__all__ = ["CostMeter", "Usage", "GenResult", "generate", "generate_sdk",
           "generate_local", "export", "permute", "study"]
__version__ = "0.1.0"
