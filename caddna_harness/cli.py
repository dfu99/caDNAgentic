"""caddna-gen — command-line front-end for the DNA-origami generation harness.

  caddna-gen gen "Make a sphere, 40 nm diameter" --export oxdna,pdb
  caddna-gen repeat "Make an octahedron ~50 nm" --trials 5
  caddna-gen study --prompts-file shapes.txt --trials 5 --perms 5
  caddna-gen cost --model claude-opus-4-8 --in 1200 --out 800   # price a usage
"""
import argparse, json, os, sys
from .core import CostMeter, Usage
from .generate import generate
from .exporters import export
from . import study as study_mod


def _print(obj):
    print(json.dumps(obj, indent=2))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="caddna-gen", description="Generate DNA-origami structures from prompts, metering token cost.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    g = sub.add_parser("gen", help="generate one structure from a prompt")
    g.add_argument("prompt")
    g.add_argument("--backend", default="sdk", choices=["sdk", "local"])
    g.add_argument("--model", default="claude-opus-4-8")
    g.add_argument("--out", default=None)
    g.add_argument("--export", default="oxdna", help="comma list: oxdna,pdb,cadnano")

    r = sub.add_parser("repeat", help="repeatability: N trials of the same prompt")
    r.add_argument("prompt"); r.add_argument("--trials", type=int, default=5)
    r.add_argument("--backend", default="sdk", choices=["sdk", "local"]); r.add_argument("--model", default="claude-opus-4-8")
    r.add_argument("--out", default="repeat_out")

    s = sub.add_parser("study", help="repeatability + robustness over many shapes")
    s.add_argument("--prompts-file", required=True)
    s.add_argument("--trials", type=int, default=5); s.add_argument("--perms", type=int, default=5)
    s.add_argument("--backend", default="sdk", choices=["sdk", "local"]); s.add_argument("--model", default="claude-opus-4-8")
    s.add_argument("--out", default="study_out")

    c = sub.add_parser("cost", help="price a token usage with the committed pricing table")
    c.add_argument("--model", default="claude-opus-4-8")
    c.add_argument("--in", dest="tin", type=int, required=True); c.add_argument("--out", dest="tout", type=int, required=True)
    c.add_argument("--cache-read", type=int, default=0); c.add_argument("--cache-write", type=int, default=0)

    a = ap.parse_args(argv)

    if a.cmd == "gen":
        res = generate(a.prompt, backend=a.backend, model=a.model, out_dir=a.out)
        if res.ok and a.export:
            res.exports = export(res.design_dir, os.path.join(res.design_dir, "export"), formats=a.export.split(","))
        _print(res.row() | {"exports": res.exports})
    elif a.cmd == "repeat":
        _print(study_mod.repeatability(a.prompt, n_trials=a.trials, backend=a.backend, model=a.model, workdir=a.out))
    elif a.cmd == "study":
        prompts = [l.strip() for l in open(a.prompts_file) if l.strip() and not l.startswith("#")]
        _print(study_mod.run_study(prompts, n_trials=a.trials, n_perms=a.perms, backend=a.backend, model=a.model, outdir=a.out))
    elif a.cmd == "cost":
        m = CostMeter(a.model)
        m.add(Usage(input_tokens=a.tin, output_tokens=a.tout,
                    cache_creation_input_tokens=a.cache_write, cache_read_input_tokens=a.cache_read))
        _print(m.to_dict())


if __name__ == "__main__":
    main()
