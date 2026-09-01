"""caddna-gen — command-line front-end for the DNA-origami generation harness.

Generation:
  caddna-gen gen "Make a sphere, 40 nm diameter"            # metered agent (subscription, no key)
  caddna-gen gen "..." --backend local                      # no-LLM keyword router (cost 0)
Full A/B pipeline (the exact one the benchmark runs), as installable software:
  caddna-gen ab --shapes sphere_30nm,poly_octahedron --models fable,opus
  caddna-gen ab --only-missing                              # fill the gaps in the A/B tree
  caddna-gen pipeline "a 30 nm sphere" --relax --video      # one shape end-to-end
Evaluation / MD / viz / reports:
  caddna-gen fidelity <design_dir> --shape sphere           # objective hull-IoU
  caddna-gen relax <design_dir>        |  caddna-gen relax --batch
  caddna-gen render <design_dir>       |  caddna-gen render <design_dir> --video
  caddna-gen report --experiment ab_fidelity --verdict
Study / cost:
  caddna-gen repeat "..." --trials 5   |  caddna-gen study --prompts-file shapes.txt
  caddna-gen cost --model claude-opus-4-8 --in 1200 --out 800
"""
import argparse, json, os, sys
from .core import CostMeter, Usage
from .generate import generate
from .exporters import export
from . import study as study_mod


def _print(obj):
    print(json.dumps(obj, indent=2, default=str))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="cadnagentic", description="Design + evaluate DNA-origami structures from prompts. Run with no subcommand for an interactive shell.")
    from .version import version_string
    ap.add_argument("--version", action="version", version=version_string())  # which build am I running?
    # subcommand OPTIONAL: bare `cadnagentic` (or `cadnagentic shell`) drops into the interactive REPL.
    sub = ap.add_subparsers(dest="cmd", required=False)
    # native = in-process ledger (standalone default, no LLM/key/repo); agent/sdk = metered Claude; local = repo emitters
    BK = ["native", "agent", "local", "sdk"]

    sub.add_parser("chat", help="conversational LLM chat agent (needs an Anthropic key or local Ollama)")
    sub.add_parser("shell", help="deterministic command shell — no LLM (type a shape, it routes + reports)")
    sub.add_parser("session", help="multi-design workspace REPL — no LLM (hold several designs, edit, graft pieces between them)")

    g = sub.add_parser("gen", help="generate one structure from a prompt")
    g.add_argument("prompt")
    g.add_argument("--backend", default="native", choices=BK)
    g.add_argument("--model", default="opus")
    g.add_argument("--out", default=None)
    g.add_argument("--export", default="oxdna", help="comma list: oxdna,pdb,cadnano")
    g.add_argument("--no-synth", dest="synth", action="store_false", help="disable the geometry-synthesis fallback for shapes with no script (\$0-only)")

    p = sub.add_parser("pipeline", help="one shape end-to-end: gen -> fidelity -> (relax) -> render")
    p.add_argument("prompt"); p.add_argument("--model", default="opus"); p.add_argument("--out", default=None)
    p.add_argument("--shape", default="sphere"); p.add_argument("--aspect", type=float, default=2.0)
    p.add_argument("--relax", action="store_true"); p.add_argument("--video", action="store_true")

    bm = sub.add_parser("benchmark", help="run the corpus as a STANDALONE native benchmark (no key/repo/agent)")
    bm.add_argument("--shapes", default=None, help="comma list of shape ids or categories (default: all)")
    bm.add_argument("--out", default=None, help="output dir for designs + results.jsonl + summary.json")
    bm.add_argument("--budget", type=int, default=90, help="per-shape wall-clock budget (s)")
    bm.add_argument("--corpus", default="main", choices=["main", "classes", "both"],
                    help="main = 89-shape A/B corpus; classes = per-class matrix (ring/multilayer_ring/talos/perdix/daedalus) with expected_backend + scaffold-length assertions; both = merged")
    bm.add_argument("--mutate", type=int, default=0, help="also probe prompt-paraphrase robustness: route N deterministic rephrasings per shape and report scaffold-length CV")

    ab = sub.add_parser("ab", help="Fable-vs-Opus A/B over benchmark shapes (the full pipeline)")
    ab.add_argument("--shapes", default=None, help="comma list of shape ids (default: benchmark corpus)")
    ab.add_argument("--models", default="fable,opus")
    ab.add_argument("--out-root", default="experiments/ab_test_fidelity")
    ab.add_argument("--only-missing", action="store_true", help="only build gaps in out-root")
    ab.add_argument("--workers", type=int, default=4); ab.add_argument("--timeout", type=int, default=900)

    fi = sub.add_parser("fidelity", help="objective hull-IoU fidelity of a design dir")
    fi.add_argument("design_dir"); fi.add_argument("--shape", default="sphere"); fi.add_argument("--aspect", type=float, default=2.0)

    rx = sub.add_parser("relax", help="oxDNA min+relax a design dir (or --batch the whole tree)")
    rx.add_argument("design_dir", nargs="?"); rx.add_argument("--batch", action="store_true"); rx.add_argument("--parallel", type=int, default=6)

    rd = sub.add_parser("render", help="render a design (still, or --video for MD trajectory)")
    rd.add_argument("design_dir"); rd.add_argument("--video", action="store_true"); rd.add_argument("--fps", type=int, default=3)

    rp = sub.add_parser("report", help="build the design-infographic report (+ --verdict figure)")
    rp.add_argument("--experiment", default="ab_fidelity", choices=["ab", "ab_fidelity", "fidelity", "permute", "all"])
    rp.add_argument("--verdict", action="store_true")

    r = sub.add_parser("repeat", help="repeatability: N trials of the same prompt")
    r.add_argument("prompt"); r.add_argument("--trials", type=int, default=5)
    r.add_argument("--backend", default="agent", choices=BK); r.add_argument("--model", default="opus"); r.add_argument("--out", default="repeat_out")

    s = sub.add_parser("study", help="repeatability + robustness over many shapes")
    s.add_argument("--prompts-file", required=True)
    s.add_argument("--trials", type=int, default=5); s.add_argument("--perms", type=int, default=5)
    s.add_argument("--backend", default="agent", choices=BK); s.add_argument("--model", default="opus"); s.add_argument("--out", default="study_out")

    c = sub.add_parser("cost", help="price a token usage with the committed pricing table")
    c.add_argument("--model", default="claude-opus-4-8")
    c.add_argument("--in", dest="tin", type=int, required=True); c.add_argument("--out", dest="tout", type=int, required=True)
    c.add_argument("--cache-read", type=int, default=0); c.add_argument("--cache-write", type=int, default=0)

    vf = sub.add_parser("verify", help="check a cadnano2 JSON design for structural integrity (8 failure modes)")
    vf.add_argument("design_json"); vf.add_argument("--verbose", action="store_true")

    cv = sub.add_parser("convert", help="convert a cadnano2 JSON design to oxDNA (.top/.oxdna) natively")
    cv.add_argument("design_json"); cv.add_argument("--out", default=None)
    cv.add_argument("--lattice", default="he", choices=["he", "sq"])

    bk = sub.add_parser("backends", help="capability scorecard: which design backends are ON + build a valid design standalone")
    bk.add_argument("--cadnano", default=None, help="a cadnano2 JSON to exercise the edit/convert backends")

    st = sub.add_parser("stress", help="modality stress test: force every generation modality across a broad shape matrix (native + OOD), canonical 7-col report")
    st.add_argument("--out", default=None, help="output dir for designs + stress_report.html + stress_matrix.jsonl")
    st.add_argument("--corpus", action="store_true", help="also run + include all 89 A/B corpus shapes (routed)")
    st.add_argument("--relax", action="store_true", help="run each built structure through the local oxDNA build (energy-min + short MD) and render the relaxed column")
    st.add_argument("--no-render", dest="render", action="store_false", help="skip 3D renders (fast; table + jsonl only)")

    ig = sub.add_parser("integrity", help="physical-integrity evals (backbone-bond stretch, strand stability, MD-survival) for a design dir — the checks shape-fidelity skips")
    ig.add_argument("path", help="a single design dir (design.top/.oxdna), OR a stress run dir with many <shape>__<modality> subdirs (builds the full scorecard)")

    eb = sub.add_parser("edit-bench", help="post-generation PRECISE-EDIT benchmark: move a hole / resize a cavity / change helix + staple lengths on built designs, asserting both structural validity AND the geometric goal ($0 native)")
    eb.add_argument("--out", default=None, help="output dir for edit_bench_results.jsonl + report.html")
    eb.add_argument("--items", default=None, help="comma list of item ids (default: the full ~16-item set)")

    aa = sub.add_parser("ab-agent", help="A/B the native engine vs the Claude-Code agent generator (real tools): capability parity + gaps")
    aa.add_argument("--out", default=None)
    aa.add_argument("--model", default="sonnet", help="model for the agent generator")
    aa.add_argument("--shapes", default=None, help="comma list of capability ids (default: all)")
    aa.add_argument("--no-agent", dest="agent", action="store_false", help="native-only pass (skip the metered agent runs)")

    sy = sub.add_parser("synth", help="OPEN geometry synthesis: any natural-language shape (a Mobius strip, a bent tapering tube, a gyroid) -> LLM writes a mesh generator -> routed to DNA -> gated on hard DNA guardrails -> codified as a reusable capability")
    sy.add_argument("prompt")
    sy.add_argument("--out", default=None)
    sy.add_argument("--budget", type=float, default=2.0, help="max USD to spend on synthesis/verify/repair")
    sy.add_argument("--max-attempts", type=int, default=7)
    sy.add_argument("--scaffold", default="p8064", help="scaffold budget (p8064|m13|p7560|nt) — designs over it are coarsened")
    sy.add_argument("--models", default="sonnet,sonnet,opus")
    sy.add_argument("--no-verify", dest="verify", action="store_false")

    vv = sub.add_parser("verified", help="generate WITH the verify-in-the-loop safeguard (metered): deterministic geometry + LLM verification of intent-match AND physical soundness + repair. Verify is ON by default.")
    vv.add_argument("prompt")
    vv.add_argument("--out", default=None)
    vv.add_argument("--budget", type=float, default=1.5, help="max USD to spend on verification/repair")
    vv.add_argument("--max-attempts", type=int, default=6)
    vv.add_argument("--models", default="fable,fable,sonnet,opus", help="verifier escalation ladder (comma list)")
    vv.add_argument("--no-verify", dest="verify", action="store_false", help="pure deterministic $0 path (accepts first sound build, UNVERIFIED against intent)")

    sb = sub.add_parser("setup-backends", help="mirror the real tool repos (DNAxiS/pyDAEDALUS/PERDIX/TALOS/cadnano/tacoxDNA) into your install so those backends turn ON")
    sb.add_argument("dir", nargs="?", default=None, help="target dir (default ~/.cadnagentic/repo)")
    sb.add_argument("--link", default=None, help="instead, point cadnagentic at an EXISTING caDNAgentic checkout (instant)")

    gn = sub.add_parser("generate", help="generate a cadnano2 JSON design from scratch (honeycomb rectangle, optional cavity) — re-openable in cadnano2")
    gn.add_argument("--helices", type=int, default=24); gn.add_argument("--length", type=int, default=168)
    gn.add_argument("--out", default="design.json")
    gn.add_argument("--cavity-helices", default=None, help="comma list of helix nums for a cavity, e.g. 8,9,10,11,12,13,14,15")
    gn.add_argument("--cavity-start", type=int, default=None); gn.add_argument("--cavity-len", type=int, default=None)

    a = ap.parse_args(argv)

    if a.cmd in (None, "chat"):
        # bare `cadnagentic` -> conversational chat (falls back to the shell if no LLM backend);
        # explicit `cadnagentic chat` requires a backend.
        from . import chat
        return chat.run(require_backend=(a.cmd == "chat"))
    if a.cmd == "shell":
        from . import repl
        return repl.run()
    if a.cmd == "session":
        from . import session_repl
        return session_repl.run()
    if a.cmd == "gen":
        res = generate(a.prompt, backend=a.backend, model=a.model, out_dir=a.out, synth_fallback=getattr(a, "synth", True))
        if res.ok and a.export:
            res.exports = export(res.design_dir, os.path.join(res.design_dir, "export"), formats=a.export.split(","))
        _print(res.row() | {"exports": res.exports})
    elif a.cmd == "pipeline":
        from . import pipeline
        _print(pipeline.run(a.prompt, model=a.model, out_dir=a.out, shape=a.shape, aspect=a.aspect, relax=a.relax, video=a.video))
    elif a.cmd == "benchmark":
        from . import benchmark as bm_mod
        shapes = a.shapes.split(",") if a.shapes else None
        # progress -> stderr so stdout stays pure JSON (pipe-friendly)
        _print(bm_mod.run(shapes=shapes, out_root=a.out, per_shape_budget=a.budget,
                          corpus=a.corpus, mutate=a.mutate,
                          log=lambda *m: print(*m, file=sys.stderr, flush=True)))
    elif a.cmd == "ab":
        from . import ab as ab_mod
        shapes = a.shapes.split(",") if a.shapes else None
        _print(ab_mod.run_ab(shape_ids=shapes, models=tuple(a.models.split(",")), out_root=a.out_root,
                             only_missing=a.only_missing, timeout=a.timeout, max_workers=a.workers))
    elif a.cmd == "fidelity":
        from . import fidelity as fid
        _print(fid.evaluate(a.design_dir, shape=a.shape, aspect=a.aspect))
    elif a.cmd == "relax":
        from . import oxdna
        _print(oxdna.relax_batch(n_parallel=a.parallel) if a.batch else oxdna.relax(a.design_dir))
    elif a.cmd == "render":
        from . import viz
        _print(viz.trajectory_video(a.design_dir, fps=a.fps) if a.video
               else {"png": viz.render_design_dir(a.design_dir)})
    elif a.cmd == "report":
        from . import report
        out = {"infographic": report.infographic(a.experiment)}
        if a.verdict:
            out["verdict"] = report.verdict_figure()
        _print(out)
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
    elif a.cmd == "verify":
        from . import cadnano_verify
        ok, report = cadnano_verify.verify(a.design_json, verbose=a.verbose)
        print(report)
        return 0 if ok else 1
    elif a.cmd == "convert":
        from . import cadnano_oxdna
        out = a.out or os.path.splitext(a.design_json)[0] + "_oxdna"
        _print(cadnano_oxdna.cadnano_to_oxdna(a.design_json, out, lattice=a.lattice))
    elif a.cmd == "backends":
        from . import backend_report
        backend_report.render(a.cadnano)
    elif a.cmd == "stress":
        from . import stress_bench
        _print(stress_bench.run(out_dir=a.out, do_corpus=a.corpus, do_render=a.render, do_relax=a.relax,
                                log=lambda *m: print(*m, file=sys.stderr, flush=True)))
    elif a.cmd == "integrity":
        import glob as _glob
        if _glob.glob(os.path.join(a.path, "*__*", "design.oxdna")):   # a stress run dir -> scorecard
            from . import stress_bench
            _print(stress_bench.integrity_scorecard(a.path,
                   log=lambda *m: print(*m, file=sys.stderr, flush=True)))
        else:                                                          # a single design dir
            from . import structure_evals
            _print(structure_evals.integrity(a.path))
    elif a.cmd == "edit-bench":
        from . import edit_bench
        ids = set(a.items.split(",")) if a.items else None
        items = [it for it in edit_bench.default_items() if (ids is None or it["id"] in ids)]
        summary, _rows = edit_bench.run(items=items, out_dir=a.out)
        _print(summary)
    elif a.cmd == "ab-agent":
        from . import ab_native_vs_agent
        _print(ab_native_vs_agent.run(out_dir=a.out, agent_model=a.model,
               shapes=a.shapes.split(",") if a.shapes else None, do_agent=a.agent,
               log=lambda *m: print(*m, file=sys.stderr, flush=True)))
    elif a.cmd == "synth":
        from . import synth_loop
        _print(synth_loop.generate_synth(a.prompt, out_dir=a.out, budget_usd=a.budget,
               max_attempts=a.max_attempts, scaffold=a.scaffold, models=tuple(a.models.split(",")),
               verify=a.verify, log=lambda *m: print(*m, file=sys.stderr, flush=True)))
    elif a.cmd == "verified":
        from . import verify_loop
        _print(verify_loop.generate_verified(a.prompt, out_dir=a.out, budget_usd=a.budget,
               max_attempts=a.max_attempts, models=tuple(a.models.split(",")), verify=a.verify,
               log=lambda *m: print(*m, file=sys.stderr, flush=True)))
    elif a.cmd == "setup-backends":
        from . import setup_backends
        if a.link:
            setup_backends.link(a.link)
        else:
            setup_backends.install(a.dir)
    elif a.cmd == "generate":
        from . import cadnano_generate as gen, cadnano_verify
        if a.cavity_helices:
            ch = [int(x) for x in a.cavity_helices.split(",")]
            d = gen.rectangle_with_cavity(a.helices, a.length, ch,
                                          a.cavity_start if a.cavity_start is not None else a.length // 3,
                                          a.cavity_len if a.cavity_len is not None else a.length // 3)
        else:
            d = gen.honeycomb_rectangle(a.helices, a.length)
        gen.save(d, a.out)
        ok, report = cadnano_verify.verify_design(d)
        print(report)
        _print({"out": a.out, "cadnano_valid": ok, "helices": a.helices, "length": len(d["vstrands"][0]["scaf"])})
        return 0 if ok else 1


if __name__ == "__main__":
    main()
