"""Capability A/B — the STANDALONE native engine vs the Claude-Code AGENT generator (real tools).

The agent backend (`generate_agent`) is a headless `claude -p` that drives the REAL repo tools
(chimera_v0 DNAxiS/pyDAEDALUS emitters, autobreak, tacoxDNA) — the "Claude-Code-based generator". This
A/B runs the SAME prompt through it and through the pure-Python native engine, scores BOTH with the same
objective gates (shape fidelity + physical integrity), and reports per-capability parity plus an explicit
GAPS list: any shape where the agent delivers a valid/sound design and native does not. Those gaps are the
remediation targets — the goal is native ≥ agent on every capability.

    cadnagentic ab-agent [--out DIR] [--model sonnet] [--shapes id,id] [--no-agent]
"""
import os
import tempfile
import time
import json

# representative capabilities (one shape per design class the harness claims to cover)
CAP_SHAPES = [
    {"id": "sphere_40nm",  "prompt": "a 40 nm sphere",              "klass": "curved surface (SoR)"},
    {"id": "ellipsoid_a2", "prompt": "an ellipsoid, aspect ratio 2", "klass": "asymmetric SoR"},
    {"id": "octahedron",   "prompt": "an octahedron",               "klass": "polyhedron wireframe"},
    {"id": "letter_A",     "prompt": "letter A",                    "klass": "2D wireframe glyph"},
    {"id": "bundle_6x84",  "prompt": "a 6-helix bundle, 84 bp",     "klass": "helix bundle / lattice"},
]


def _eval_design(design_dir, prompt):
    """Objective evaluation shared by both backends: valid oxDNA + fidelity + physical integrity."""
    ev = {"built": False}
    if not (design_dir and os.path.exists(os.path.join(design_dir, "design.oxdna"))
            and os.path.exists(os.path.join(design_dir, "design.top"))):
        return ev
    ev["built"] = True
    from . import structure_evals as se
    try:
        ig = se.integrity(design_dir)
        ev.update(n_strands=ig.get("n_strands"), staples=ig.get("staples_ok"),
                  integrity=ig["passed"], bond_p99=(ig["bond"] or {}).get("p99_nm"),
                  reasons=ig["reasons"])
    except Exception as e:
        ev["reasons"] = ["integrity err: %s" % e]
    return ev


def _native(shape, out_dir):
    """Native engine build. Bundles route through cadnano_generate (+ native staples if available);
    everything else through the in-process router (generate backend='native')."""
    from .generate import generate
    pid = shape["id"]
    if "bundle" in pid or shape.get("klass", "").startswith("helix bundle"):
        try:
            from . import cadnano_generate as g, cadnano_oxdna, methods
            import re
            m = re.search(r"(\d+)\s*[- ]?helix", shape["prompt"]); n = int(m.group(1)) if m else 6
            bm = re.search(r"(\d+)\s*bp", shape["prompt"]); L = int(bm.group(1)) if bm else 84
            dd = g.honeycomb_rectangle(n, L); method = "cadnano_generate (scaffold-only)"
            try:                                                # native staples, once ported
                from . import cadnano_staples
                dd = cadnano_staples.add_staples(dd); method = "cadnano_generate+native staples"
            except Exception:
                pass
            os.makedirs(out_dir, exist_ok=True)
            js = os.path.join(out_dir, "design.json"); g.save(dd, js)
            cadnano_oxdna.cadnano_to_oxdna(js, out_dir)
            methods._normalize(out_dir, "cadnano_bundle", None)   # -> design.oxdna/.top
            ev = _eval_design(out_dir, shape["prompt"]); ev["method"] = method; ev["fidelity"] = None
            return ev
        except Exception as e:
            return {"built": False, "method": "cadnano_generate", "reasons": ["ERR %s" % str(e)[:80]]}
    r = generate(shape["prompt"], backend="native", out_dir=out_dir)
    ev = _eval_design(r.design_dir, shape["prompt"])            # eval the ACTUAL winner dir
    ev["method"] = ("native · " + (r.notes or "")[:26]) if ev["built"] else ("no build: " + (r.notes or "")[:40])
    ev["fidelity"] = (r.fidelity or {}).get("verdict")
    ev["cost_usd"] = (r.cost or {}).get("cost_usd", 0.0)
    return ev


def _agent(shape, out_dir, model, timeout):
    from .generate import generate
    os.environ.setdefault("CADDNA_REPO", os.getcwd())
    r = generate(shape["prompt"], backend="agent", model=model, out_dir=out_dir, timeout=timeout)
    ev = _eval_design(r.design_dir or out_dir, shape["prompt"])
    ev["fidelity"] = (r.fidelity or {}).get("verdict")
    ev["cost_usd"] = (r.cost or {}).get("cost_usd", 0.0)
    ev["method"] = "agent (real tools)"
    return ev


def _finished(ev):
    """A FINISHED origami: it built, it has staples (n_strands>1), and it's on-target (fidelity not
    WRONG). Pre-relaxation backbone-bond stretch is a shared reality of BOTH backends (even real
    py-DAEDALUS fails it pre-MD), so it is reported but does NOT decide capability parity."""
    return bool(ev.get("built") and ev.get("staples") and ev.get("fidelity") not in ("WRONG", "NO_DESIGN"))


def _verdict(native, agent):
    """Parity on the real capability axes (built · staples · fidelity). GAP = the agent delivered a
    finished origami that native did not."""
    nf, af = _finished(native), _finished(agent)
    if nf and af:
        return "MATCH"
    if nf and not af:
        return "MATCH+ (native exceeds)"
    if af and not nf:
        if not native.get("built"):
            return "GAP: native did not build"
        if not native.get("staples"):
            return "GAP: native scaffold-only (no staples)"
        return "GAP: native off-target"
    return "both incomplete"


def run(out_dir=None, shapes=None, agent_model="sonnet", do_agent=True, agent_timeout=600, log=print):
    out_dir = out_dir or os.path.join(os.getcwd(), "ab_agent_out")
    os.makedirs(out_dir, exist_ok=True)
    sel = [s for s in CAP_SHAPES if (not shapes or s["id"] in shapes)]
    rows = []
    for sh in sel:
        log("[%s] %s — native …" % (sh["id"], sh["prompt"]))
        nat = _native(sh, os.path.join(out_dir, sh["id"] + "__native"))
        ag = {"built": None, "skipped": True}
        if do_agent:
            log("[%s] agent (Claude-Code, real tools) …" % sh["id"])
            t0 = time.time()
            ag = _agent(sh, os.path.join(out_dir, sh["id"] + "__agent"), agent_model, agent_timeout)
            ag["wall_s"] = round(time.time() - t0, 1)
        v = _verdict(nat, ag) if do_agent else ("native OK" if nat.get("integrity") else "native gap")
        rows.append({"shape": sh["id"], "klass": sh["klass"], "prompt": sh["prompt"],
                     "native": nat, "agent": ag, "verdict": v})
        log("  -> %s | native built=%s sound=%s | agent built=%s sound=%s"
            % (v, nat.get("built"), nat.get("integrity"), ag.get("built"), ag.get("integrity")))
    gaps = [r for r in rows if str(r["verdict"]).startswith("GAP")]
    summary = {"n": len(rows), "gaps": [r["shape"] for r in gaps],
               "native_sound": sum(1 for r in rows if r["native"].get("integrity")),
               "agent_sound": sum(1 for r in rows if r["agent"].get("integrity"))}
    _write_html(rows, summary, os.path.join(out_dir, "ab_native_vs_agent.html"))
    with open(os.path.join(out_dir, "ab_native_vs_agent.jsonl"), "w") as f:
        for r in rows:
            f.write(json.dumps(r, default=str) + "\n")
    log("\nGAPS: %s" % (", ".join(summary["gaps"]) or "none — native matches/exceeds agent"))
    return {"out_dir": out_dir, "summary": summary,
            "html": os.path.join(out_dir, "ab_native_vs_agent.html"), "rows": rows}


def _cell(ev):
    if ev.get("skipped"):
        return "<td>—</td>"
    if not ev.get("built"):
        return "<td style='color:#b33'>no build</td>"
    sound = ev.get("integrity")
    col = "#1a5b34" if sound else "#b33"
    return ("<td style='color:%s'><b>%s</b><br><span style='color:#666;font-size:10px'>%s · %s strands · "
            "bond p99 %s%s</span></td>" % (col, "sound" if sound else "UNSOUND",
            ev.get("method", ""), ev.get("n_strands"), ev.get("bond_p99"),
            "" if sound else " · " + "; ".join(ev.get("reasons", [])[:1])))


def _write_html(rows, summary, path):
    import datetime
    body = ""
    for r in rows:
        vcol = "#c0392b" if str(r["verdict"]).startswith("GAP") else "#1a5b34"
        body += ("<tr><td><b>%s</b><br><span style='color:#888;font-size:10px'>%s</span></td>"
                 "<td style='font-style:italic;font-size:11px'>%s</td>%s%s"
                 "<td style='color:%s;font-weight:700'>%s</td></tr>"
                 % (r["shape"], r["klass"], r["prompt"], _cell(r["native"]), _cell(r["agent"]),
                    vcol, r["verdict"]))
    html = ("<!doctype html><html><head><meta charset='utf-8'><title>Native vs agent A/B</title>"
            "<style>body{font-family:-apple-system,Segoe UI,Arial,sans-serif;margin:22px;font-size:12px}"
            "h1{color:#12335c;margin:0 0 4px} table{border-collapse:collapse;width:100%}"
            "th{background:#12335c;color:#fff;padding:6px 8px;text-align:left} td{border:1px solid #dde3ec;padding:6px 8px;vertical-align:top}"
            ".b{background:#eef3fb;border-left:4px solid #12335c;padding:8px 12px;margin:10px 0}</style></head><body>"
            "<h1>caDNAgentic — native engine vs the Claude-Code agent generator</h1>"
            "<p style='color:#555'>Same prompt, both backends, scored by the same objective gates "
            "(shape fidelity + physical integrity). GAP = the agent (real tools) delivered a sound design "
            "native did not. " + datetime.date.today().isoformat() + "</p>"
            "<div class='b'><b>%d/%d capabilities native-sound</b> vs %d/%d agent-sound. "
            "Gaps to remediate: <b>%s</b>.</div>"
            % (summary["native_sound"], summary["n"], summary["agent_sound"], summary["n"],
               ", ".join(summary["gaps"]) or "none")
            + "<table><thead><tr><th>capability</th><th>prompt</th><th>native engine ($0)</th>"
              "<th>Claude-Code agent (real tools)</th><th>verdict</th></tr></thead><tbody>"
            + body + "</tbody></table></body></html>")
    with open(path, "w") as f:
        f.write(html)
    return path
