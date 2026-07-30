"""Interactive cadnagentic shell.

`cadnagentic` with no subcommand drops you here: type a shape in plain language and it routes the
request through the method ledger (dnaxis / pyDAEDALUS / TALOS / PERDIX / cadnano), gates it with
shape-fidelity, and reports the design. Follow-up verbs act on the last winner (relax on the RunPod
GPU, build a report). It's the same router the batch CLI uses — a conversational front-end, not a
separate engine. Intent resolution is deterministic (keyword); set a model backend to upgrade it.
"""
import os
import json
import time

BANNER = r"""
  cadnagentic — DNA-origami design shell
  type a shape ("a 30 nm sphere", "an octahedron", "a solid 20nm block")
  commands: :help  :backends  :last  :relax  :report  :quit
"""

HELP = """  Type a shape request in plain language; I route it through the method ledger and report
  the design + fidelity. Commands (prefix ':'):
    :backends        list the generation methods in the ledger
    :last            show the full JSON of the last route
    :relax           oxDNA-relax the last design on the RunPod GPU (needs RUNPOD_HOST/PORT/KEY)
    :report          build the nominal design-infographic report on the last design + open it
    :help  :quit
"""


def _summary(r):
    if not r:
        return "  (no result)"
    if r.get("ok"):
        w = r["winner"]
        fid = w.get("fidelity", {})
        v = fid.get("verdict", "?")
        score = fid.get("iou", fid.get("egi_corr", fid.get("chamfer")))
        conf = fid.get("confidence", "")
        return ("  ✓ %s via %s (%s) — %s nt, scaffold %s; fidelity %s%s%s  [%d attempt(s): %s]"
                % (r["intent"].get("shape", r["intent"].get("kind")), w["method"], w["tool"],
                   w["n_nt"], w.get("scaffold_nt"), v,
                   (" %.2f" % score) if isinstance(score, (int, float)) else "",
                   (" ·%s" % conf) if conf else "",
                   r["n_attempts"], ",".join(r["methods_tried"])))
    return "  ✗ no fidelity-passing build — %s" % (r.get("reason", "unknown"))


def run(out_root=None):
    from . import router as _router
    from . import methods as _methods
    out_root = out_root or os.path.join("/tmp", "cadnagentic_shell")
    os.makedirs(out_root, exist_ok=True)
    print(BANNER)
    last = None
    while True:
        try:
            line = input("cadnagentic> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nbye"); return 0
        if not line:
            continue
        low = line.lower().lstrip(":")
        if low in ("quit", "exit", "q"):
            print("bye"); return 0
        if low in ("help", "?", "h"):
            print(HELP); continue
        if low in ("backends", "methods"):
            for m in _methods.catalog():
                mark = "●" if m.get("available") else "○"
                print("  %s %-16s %-11s %s%s" % (mark, m["name"], m["tool"], m["geometry"],
                      "" if m.get("available") else "   (unavailable here)"))
            print("  ● available   ○ needs an external tool/repo not present")
            continue
        if low == "last":
            print(json.dumps(last, indent=2, default=str) if last else "  (nothing routed yet)")
            continue
        if low.startswith("relax"):
            if not (last and last.get("ok")):
                print("  nothing to relax — route a shape first"); continue
            from . import oxdna
            d = last["winner"]["design_dir"]
            print("  relaxing %s on the RunPod GPU ..." % d)
            print("  " + json.dumps(oxdna.relax_remote(d), default=str))
            continue
        if low.startswith("report"):
            if not (last and last.get("ok")):
                print("  nothing to report — route a shape first"); continue
            _report(last); continue
        # otherwise: a design prompt
        print("  routing %r through the ledger ..." % line)
        t0 = time.time()
        try:
            odir = os.path.join(out_root, "req_%d" % int(t0))
            last = _router.route(line, out_dir=odir, log=lambda *a: None)
        except Exception as e:
            print("  error: %s: %s" % (type(e).__name__, str(e)[:200])); continue
        print(_summary(last))
        print("  (%.0fs · out: %s · :report to visualize, :relax to MD)" % (time.time() - t0, odir))


def _report(last):
    """Build the nominal single-design report on the last winner and open it — in-package
    (report_single.build_report), no repo script, so it works from a bare install."""
    import subprocess, sys
    from . import report_single
    w = last["winner"]
    prompt = last["intent"].get("prompt", "design")
    shape = str(last["intent"].get("shape", last["intent"].get("kind", "sphere")))
    fid = w.get("fidelity") or {}
    score = fid.get("iou", fid.get("egi_corr", fid.get("chamfer")))
    fline = ("%.2f %s" % (score, fid.get("verdict", ""))).strip() if isinstance(score, (int, float)) \
        else fid.get("verdict")
    try:
        info = report_single.build_report(w["design_dir"], prompt=prompt, shape=shape, fidelity=fline)
        html = info.get("html")
        print("  report: %s" % html)
        if html and os.path.exists(html):
            opener = "open" if sys.platform == "darwin" else "xdg-open"
            subprocess.run([opener, html], capture_output=True)
    except Exception as e:
        print("  report failed: %s: %s" % (type(e).__name__, e))
