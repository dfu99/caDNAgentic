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

from . import ui
from . import tui

# command name + help, fed to the / autocomplete popup (both /cmd and :cmd are accepted)
_REPL_COMMANDS = [("/help", "show help"), ("/backends", "list design backends"),
                  ("/last", "show the last route (JSON)"), ("/relax", "oxDNA-relax the last design"),
                  ("/report", "build + open the report on the last design"), ("/exit", "quit")]


def _summary(r):
    if not r:
        return ui.dim("  (no result)")
    if r.get("ok"):
        w = r["winner"]; fid = w.get("fidelity", {})
        score = fid.get("iou", fid.get("egi_corr", fid.get("chamfer")))
        shape = r["intent"].get("shape", r["intent"].get("kind"))
        rows = [
            ui.kv("shape", ui.paint(str(shape), ui.TEXT)),
            ui.kv("method", "%s %s" % (ui.paint(w["method"], ui.TEAL), ui.dim("· " + w["tool"]))),
            ui.kv("size", "%s nt %s" % (ui.paint("{:,}".format(w["n_nt"]), ui.TEXT),
                                        ui.dim("· scaffold %s" % w.get("scaffold_nt")))),
            ui.kv("fidelity", ui.verdict(fid.get("verdict")) +
                  (ui.dim("  %.2f" % score) if isinstance(score, (int, float)) else "") +
                  ui.dim("   [%d attempt(s): %s]" % (r["n_attempts"], ",".join(r["methods_tried"])))),
        ]
        return ui.panel(rows, accent=ui.GREEN)
    return ui.panel([ui.kv("no build", ui.paint((r.get("reason", "unknown") or "")[:64], ui.DIM),
                           markc=ui.RED)], accent=ui.RED)


def run(out_root=None):
    from . import router as _router
    from . import methods as _methods
    out_root = out_root or os.path.join("/tmp", "cadnagentic_shell")
    os.makedirs(out_root, exist_ok=True)
    print("\n" + ui.banner() + "\n")
    print(ui.panel([
        "%s Type a shape in plain language; I route it natively and gate it with fidelity."
        % ui.paint("✦", ui.TEAL),
        "  %s %s %s %s %s" % (ui.key(":backends"), ui.key(":last"), ui.key(":report"),
                              ui.key(":help"), ui.key(":quit")),
    ]) + "\n")
    last = None
    while True:
        try:
            line = tui.read_input(_REPL_COMMANDS, key="shell").strip()
        except (EOFError, KeyboardInterrupt):
            print(ui.dim("\nbye")); return 0
        if not line:
            continue
        low = line.lower().lstrip(":/")   # accept both `:cmd` and Claude-Code-style `/cmd` (e.g. /exit)
        if low in ("quit", "exit", "q"):
            print(ui.dim("bye")); return 0
        if low in ("help", "?", "h"):
            print(_help_text()); continue
        if low in ("backends", "methods"):
            for m in _methods.catalog():
                on = m.get("available")
                mark = ui.paint("●", ui.GREEN) if on else ui.dim("○")
                name = ui.paint(m["name"].ljust(17), ui.TEAL) if on else ui.dim(m["name"].ljust(17))
                tail = m["geometry"] if on else ui.dim(m["geometry"] + "  · unavailable here")
                print("  %s %s %s %s" % (mark, name, ui.dim(m["tool"].ljust(11)), tail))
            print("  " + ui.paint("●", ui.GREEN) + ui.dim(" available   ") + ui.dim("○ needs an external tool/repo"))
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
        print(ui.dim("  ▸ routing %r through the native ledger …" % line))
        t0 = time.time()
        try:
            odir = os.path.join(out_root, "req_%d" % int(t0))
            last = _router.route(line, out_dir=odir, log=lambda *a: None)
        except Exception as e:
            print("  " + ui.paint("error: %s: %s" % (type(e).__name__, str(e)[:200]), ui.RED)); continue
        print(_summary(last))
        print(ui.dim("  %.0fs · %s · :report to visualize" % (time.time() - t0, odir)))


def _help_text():
    k = ui.key
    return "\n".join([
        ui.dim("  Type a shape in plain language; I route it natively + report fidelity. Commands:"),
        "    %s  list the design backends (%s available / %s absent)"
        % (k(":backends"), ui.paint("●", ui.GREEN), ui.dim("○")),
        "    %s      show the full JSON of the last route" % k(":last"),
        "    %s    build the design-infographic report on the last design + open it" % k(":report"),
        "    %s     oxDNA-relax the last design on the RunPod GPU (needs RUNPOD_*)" % k(":relax"),
        "    %s  %s" % (k(":help"), k(":quit")),
    ])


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
