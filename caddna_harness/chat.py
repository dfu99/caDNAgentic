"""Conversational chat REPL — talk to a DNA-origami design agent, like Claude Code but for
nanostructures. An LLM drives a multi-turn conversation with the NATIVE design engine exposed as
tools: you ask for shapes in plain language, it builds them, reports nt/scaffold/fidelity, and
explains. Backends, in preference order:

  1. Anthropic SDK   — `pip install caddna-harness[sdk]` + ANTHROPIC_API_KEY   (best reasoning)
  2. local Ollama    — a model served at localhost:11434 (no key, no cloud)    (CADNAGENTIC_OLLAMA_MODEL)

If neither is configured it explains how to enable one and drops into the deterministic command shell
(caddna_harness.repl), which needs no LLM. The design TOOLS below are the same either way, so the chat
never invents structures — every build goes through the fidelity-gated native router.
"""
import os
import json
import urllib.request

from . import ui
from . import tui


_TRY_EXAMPLES = [
    'a 40 nm sphere',
    'an octahedron with 2-helix DX edges',
    'a 6-helix bundle, 84 bp',
    "letter 'A'",
    'make a 6-helix bundle of 84 bp, run the oxDNA relaxation, then produce the report',
]


def _welcome_body(backend_label):
    """The categorical welcome panel + 'Try something like…' block as a STRING (no banner) — shared by
    the inline welcome and the full-screen transcript so both surface the same rich onboarding."""
    from . import methods
    avail = [m for m in methods.catalog() if m["available"]]
    names = " · ".join(m["name"].replace("native_", "").replace("_", " ") for m in avail[:6])
    body = [
        ui.kv("model", backend_label),
        ui.kv("methods", "%d native tools  %s" % (len(avail), ui.ready())),
        ui.kv("", ui.dim(names), mark=" "),
        ui.kv("backends", "8 / 8 native+converter  "
              + ui.dim("pyDAEDALUS · DNAxiS · PERDIX · TALOS · vHelix · cadnano2 · tacoxDNA")),
        ui.kv("verifier", "shape fidelity + physical integrity  %s" % ui.paint("✓ armed", ui.GREEN)),
        ui.kv("", ui.dim("hull-IoU · EGI facet-normal · backbone-bond · strand · MD-survival"), mark=" "),
        ui.kv("pipeline", "build → oxDNA relax → report  " + ui.dim("— from one instruction")),
        ui.kv("scaffold", ui.dim("unbounded   (/set-scaffold p8064 | p7560 | m13 … to cap)")),
    ]
    out = [ui.panel(body), "",
           "  " + ui.paint("Try something like", ui.TEAL, bold=True) + ui.dim(" —")]
    for ex in _TRY_EXAMPLES:
        out.append("    " + ui.paint("›", ui.PINK) + " " + ui.key('"%s"' % ex))
    out.append("")
    out.append("  " + ui.dim("%s for commands · %s to quit · plain language for everything else"
                             % (ui.key("/help"), ui.key("/exit"))))
    return "\n".join(out)


def _welcome(backend_label):
    print("\n" + ui.banner())
    print()
    print(_welcome_body(backend_label))
    print()

SYSTEM = (
    "You are cadnagentic, a DNA-origami design assistant. You design DNA nanostructures for the user "
    "conversationally. When they want something built, call design_shape with a concise shape prompt "
    "(e.g. 'a 40 nm sphere', 'an octahedron', \"letter 'A'\"). Report the nucleotide count, scaffold "
    "length, and the fidelity verdict in plain language, and say honestly when a shape is not yet "
    "buildable natively (the tool will tell you). Use list_methods to show which design backends are "
    "available. Keep replies short and concrete. Never claim to have built something without calling "
    "the tool."
)

ANTHROPIC_TOOLS = [
    {"name": "design_shape",
     "description": "Design a DNA-origami structure. `prompt` is a human-readable label; the OPTIONAL "
                    "structured fields (kind/shape/aspect/...) give exact control and are what make an "
                    "edit like 'more elongated' take effect — set aspect for elongation (1.0 round..2.6 "
                    "long) and shape/kind for the exact geometry. Returns ok, method, nt count, scaffold "
                    "length, fidelity verdict, and the output dir — or ok=false with the reason.",
     "input_schema": {"type": "object", "additionalProperties": False,
                      "properties": {
                          "prompt": {"type": "string", "description": "human-readable shape, e.g. \"a 40 nm sphere\""},
                          "kind": {"type": "string", "enum": ["sor", "polyhedron", "wireframe2d", "lattice"]},
                          "shape": {"type": "string", "description": "sor: sphere|ellipsoid|capsule|cone|"
                                    "paraboloid|cylinder ; polyhedron: tetrahedron|cube|octahedron|"
                                    "dodecahedron|icosahedron|cuboctahedron"},
                          "aspect": {"type": "number", "description": "SoR elongation, 1.0 round..2.6 long"},
                          "radius": {"type": "integer", "description": "SoR ring radius 8-22"},
                          "glyph": {"type": "string", "description": "wireframe2d: one character A-Z/0-9"}},
                      "required": ["prompt"]}},
    {"name": "list_methods",
     "description": "List the design backends in the ledger and which are usable in this install.",
     "input_schema": {"type": "object", "additionalProperties": False, "properties": {}}},
]

OLLAMA_TOOLS = [{"type": "function", "function": {k: v for k, v in t.items() if k != "input_schema"} |
                 {"parameters": t["input_schema"]}} for t in ANTHROPIC_TOOLS]


# ---------------------------------------------------------------- tool implementations (shared)
_STRUCT_KEYS = ("kind", "shape", "aspect", "radius", "exponent", "glyph", "helix_len", "scaffold_max")


def _attach_integrity(res):
    """Run the fast physical-integrity check (staples present, bonds, strand) on a build result and
    attach the verdict, so the pipeline can be HONEST about a design instead of celebrating it. This is
    the gate that a scaffold-only 'bundle' (no staples -> single strand -> tangles under MD) must not slip
    past."""
    if not (res.get("ok") and res.get("design_dir")):
        return res
    try:
        from . import structure_evals
        ig = structure_evals.integrity(res["design_dir"])
        res["integrity_passed"] = bool(ig["passed"])
        res["integrity_reasons"] = ig["reasons"]
        res["n_strands"] = ig.get("n_strands")
    except Exception:
        pass
    return res


def _design_bundle(helices, length_bp, prompt):
    """Native N-helix honeycomb bundle of a given bp length -> cadnano2 JSON -> oxDNA. Handles requests
    like 'a 6-helix bundle of 84 bp' without any external repo."""
    import tempfile
    from . import cadnano_generate as gen, cadnano_oxdna, cadnano_verify, methods
    n = max(2, int(helices or 6)); L = max(42, int(length_bp or 84))
    d = tempfile.mkdtemp(prefix="cadchat_")
    dd = gen.honeycomb_rectangle(n, L)
    stapled = False
    try:                                                 # native autostaple + target-length break
        from . import cadnano_staples
        dd = cadnano_staples.add_staples(dd); stapled = True
    except Exception:
        pass
    js = os.path.join(d, "design.json"); gen.save(dd, js)
    okv, _ = cadnano_verify.verify_design(dd)
    cadnano_oxdna.cadnano_to_oxdna(js, d)
    br = methods._normalize(d, "cadnano_bundle", None)
    res = {"ok": bool(br.ok), "method": "cadnano_bundle", "tool": "cadnano2",
           "n_nt": br.n_nt, "scaffold_nt": br.scaffold_nt,
           "fidelity": "stapled origami" if stapled else "scaffold-only (no staples)", "score": None,
           "design_dir": d, "intent": {"kind": "bundle", "helices": n, "length_bp": L,
                                       "prompt": prompt or "%d-helix bundle, %d bp" % (n, L)}}
    return _attach_integrity(res)


def _relax_design(design_dir, min_timeout=90, relax_timeout=60):
    """Bounded LOCAL oxDNA relaxation (energy-min + short MD, step/timeout-capped for chat latency).
    Writes min_last.conf / relaxed.conf into design_dir. Returns (design_dir|None, label)."""
    import subprocess
    from . import oxdna, oxdna_input, structure_evals
    if not oxdna.available():
        return None, "no local oxDNA build"
    top = os.path.join(design_dir, "design.top"); conf = os.path.join(design_dir, "design.oxdna")
    if not (os.path.exists(top) and os.path.exists(conf)):
        return None, "no design.top/.oxdna in dir"
    try:
        n = structure_evals._read_conf(conf)[0].shape[0]
    except Exception:
        n = 5000
    min_steps = 2000 if n < 8000 else (1000 if n < 25000 else 500)
    oxdna_input.write_min_input(design_dir, steps=min_steps, print_conf_interval=max(200, min_steps // 4))
    try:
        subprocess.run([oxdna.OXDNA, "input_min"], cwd=design_dir, capture_output=True, timeout=min_timeout)
    except subprocess.TimeoutExpired:
        pass
    if not os.path.exists(os.path.join(design_dir, "min_last.conf")):
        return None, "oxDNA min produced no conf in %ds" % min_timeout
    label = "oxDNA energy-min (%d nt)" % n
    if n <= 15000:
        oxdna_input.write_relax_input(design_dir, conf="min_last.conf", steps=30000, print_conf_interval=5000)
        try:
            subprocess.run([oxdna.OXDNA, "input_relax"], cwd=design_dir, capture_output=True, timeout=relax_timeout)
        except subprocess.TimeoutExpired:
            pass
        if os.path.exists(os.path.join(design_dir, "relaxed.conf")):
            label = "oxDNA MD-relaxed (%d nt)" % n
    return design_dir, label


def _design_shape(prompt, params=None):
    """Build a shape and report ground-truth (nt / scaffold / fidelity). If the caller supplies
    STRUCTURED params (kind/shape/aspect/...), route them directly — so elongation ('aspect') and an
    exact shape/kind take effect. Otherwise fall back to keyword resolution of the prompt string. This
    is what lets 'make it more elongated' actually change the design: the keyword resolver pins SoR
    aspect at 1.0, so an edit MUST come through the structured path."""
    import tempfile
    from . import router
    params = params or {}
    if params.get("kind") == "bundle" or (params.get("helices") and not params.get("shape")):
        return _design_bundle(params.get("helices"), params.get("length_bp"), prompt)
    if params.get("kind"):
        intent = {k: params[k] for k in _STRUCT_KEYS if params.get(k) is not None}
        if intent.get("kind") == "sor":
            if "aspect" in intent:
                try: intent["aspect"] = max(0.5, min(3.0, float(intent["aspect"])))
                except Exception: intent["aspect"] = 1.0
            if "radius" in intent:
                try: intent["radius"] = max(8, min(22, int(intent["radius"])))
                except Exception: intent.pop("radius", None)
        intent["prompt"] = str(prompt or intent.get("shape") or intent.get("kind") or "design")
        arg = intent
    else:
        arg = str(prompt)
    r = router.route(arg, out_dir=tempfile.mkdtemp(prefix="cadchat_"), log=lambda *a: None)
    if r.get("ok"):
        w = r["winner"]; fid = w.get("fidelity") or {}
        return _attach_integrity({"ok": True, "method": w.get("method"), "tool": w.get("tool"),
                "n_nt": w.get("n_nt"),
                "scaffold_nt": w.get("scaffold_nt"), "fidelity": fid.get("verdict"),
                "score": fid.get("iou", fid.get("egi_corr")), "design_dir": w.get("design_dir"),
                "intent": r.get("intent"), "params": w.get("params"), "n_attempts": r.get("n_attempts"),
                "scaffold_max": r.get("scaffold_max")})
    return {"ok": False, "reason": r.get("reason", "no fidelity-passing build"),
            "methods_tried": r.get("methods_tried"), "best_failed": r.get("best_failed"),
            "scaffold_max": r.get("scaffold_max")}


def _list_methods():
    from . import methods
    return [{"name": m["name"], "geometry": m["geometry"], "available": m["available"]}
            for m in methods.catalog()]


def _dispatch(name, args):
    args = args or {}
    if name == "design_shape":
        return _design_shape(args.get("prompt", ""), args)
    if name == "list_methods":
        return _list_methods()
    return {"error": "unknown tool %r" % name}


# ---------------------------------------------------------------- slash commands (shared by all backends)
# Claude-Code-style /cmd (also :cmd). Every chat loop routes input through _slash first, so the command
# set is identical whichever LLM backend is driving. ctx is a mutable dict the loop shares with the
# handler (model/backend/catalog/last-design/cost, plus a clear() the loop supplies for its own history).
_MODEL_CHOICES = ("opus", "sonnet", "haiku", "fable")


def _default_model():
    """The planning model to start a session with. Precedence: CADNAGENTIC_CHAT_MODEL (explicit
    per-invocation override) -> the model persisted by a previous `/model` switch -> 'sonnet'. This is
    what makes the model choice STATEFUL: a `/model opus` sticks across sessions."""
    from . import userconfig
    return os.environ.get("CADNAGENTIC_CHAT_MODEL") or userconfig.get("model") or "sonnet"

_SLASH_HELP = [
    ("/help", "show these commands"),
    ("/model [name]", "show or switch the planning model (%s, or a full id)" % ", ".join(_MODEL_CHOICES)),
    ("/set-scaffold [name]", "cap the scaffold length (p8064, p7560, m13, or nt) — designs scale to fit"),
    ("/backends", "list the design backends and which are available here"),
    ("/last", "show the last design (full JSON)"),
    ("/report", "build + open the infographic report on the last design"),
    ("/relax", "oxDNA-relax the last design (needs a configured GPU/oxDNA)"),
    ("/cost", "token cost spent this session"),
    ("/status", "model, backend, last design, and cost at a glance"),
    ("/clear", "forget the conversation so far (keep the same session)"),
    ("/exit", "quit  (also :quit, Ctrl-D)"),
]


# command name + help, fed to the / autocomplete popup (tui.read_input)
_CHAT_COMMANDS = [(c.split()[0], d) for c, d in _SLASH_HELP]


def _print_help():
    print(ui.dim("  commands — type /cmd or :cmd:"))
    for c, d in _SLASH_HELP:
        print("  " + ui.key(c.ljust(15)) + "  " + ui.dim(d))


def _intent_str(it):
    """One-line human-readable summary of the RESOLVED design intent — shown with every build so
    intent-resolution drift is VISIBLE (the fidelity gate verifies we built the intent faithfully, not
    that the intent matched what you meant; this line is what lets you catch 'I said elongated, it
    heard aspect 1.2')."""
    it = it or {}
    k = it.get("kind")
    shape = it.get("shape") or it.get("glyph") or k
    parts = [str(shape)] if shape else []
    if k and str(k) != str(shape):
        parts.append(str(k))
    a = it.get("aspect")
    if a is not None and abs(float(a) - 1.0) > 1e-6:
        parts.append("aspect %.2g" % float(a))
    if it.get("radius"):
        parts.append("r%s" % it["radius"])
    return " · ".join(parts) or "?"


def _echo_intent(out, requested):
    """Print the resolved-intent line for a build (out=design result, requested=what the model asked)."""
    it = out.get("intent") or {k: requested.get(k) for k in ("kind", "shape", "aspect", "radius", "glyph")
                               if requested.get(k) is not None}
    print("  " + ui.dim("⟢ intent: ") + ui.key(_intent_str(it)) + ui.dim("  (say \"no, …\" to correct)"))


def _inject_scaffold(args, ctx):
    """Apply the session scaffold budget (from /set-scaffold) to a design request."""
    if ctx.get("scaffold_max"):
        args["scaffold_max"] = ctx["scaffold_max"]
    return args


def _echo_scaffold(out, ctx):
    """Surface the scaffold-budget reasoning: scaffold vs budget, and whether the router had to scale
    the design DOWN (a coarser resolution) to fit it."""
    sm = ctx.get("scaffold_max")
    if not (sm and out.get("ok")):
        return
    sn = out.get("scaffold_nt")
    fits = sn is not None and sn <= sm
    scaled = (out.get("n_attempts") or 1) > 1
    tail = (ui.dim(" · scaled to fit @ %s" % (out.get("params") or {})) if scaled else "")
    verdict = ui.paint("fits", ui.GREEN) if fits else ui.paint("OVER", ui.RED)
    print("  " + ui.dim("⟢ scaffold ") + ui.key("%s nt" % sn) + ui.dim(" / budget %d nt — " % sm) + verdict + tail)


def _report_design(d):
    """Build + open the single-design infographic for a chat design-result dict."""
    import sys
    import subprocess
    from . import report_single
    intent = d.get("intent") or {}
    score = d.get("score")
    fline = ("%.2f %s" % (score, d.get("fidelity", ""))).strip() if isinstance(score, (int, float)) \
        else d.get("fidelity")
    notes = None
    if d.get("integrity_passed") is False:
        notes = "⚠ physical integrity FAIL — " + "; ".join(d.get("integrity_reasons") or [])
    try:
        info = report_single.build_report(d["design_dir"], prompt=intent.get("prompt", "design"),
                                          shape=str(intent.get("shape", intent.get("kind", "design"))),
                                          fidelity=fline, notes=notes)
        html = info.get("html"); print("  report: %s" % html)
        if html and os.path.exists(html):
            subprocess.run(["open" if sys.platform == "darwin" else "xdg-open", html], capture_output=True)
    except Exception as e:
        print("  report failed: %s: %s" % (type(e).__name__, e))


def _slash(line, ctx):
    """Handle a /command or :command in ANY chat backend. Returns 'quit', 'handled', or None (not a
    command → the caller routes the line as a design prompt). Mutates ctx in place."""
    if not line or line[0] not in "/:":
        return None
    parts = line[1:].strip().split()
    if not parts:
        return None
    cmd = parts[0].lower()
    arg = parts[1] if len(parts) > 1 else None
    if cmd in ("quit", "exit", "q"):
        return "quit"
    if cmd in ("help", "h", "?"):
        _print_help(); return "handled"
    if cmd == "model":
        if arg:
            ctx["model"] = arg
            # persist the choice so it's the default next session (but don't let an Ollama model name
            # leak into the cloud-backend default — those are a different namespace).
            saved = "ollama" not in str(ctx.get("backend", "")).lower()
            if saved:
                from . import userconfig
                userconfig.set("model", arg)
            print("  " + ui.dim("model → ") + ui.key(arg)
                  + (ui.dim("  (saved as default)") if saved else ""))
        else:
            from . import userconfig
            src = " (session default)" if userconfig.get("model") == ctx["model"] else ""
            print("  " + ui.dim("model: ") + ui.key(ctx["model"]) + ui.dim(src)
                  + ui.dim("   switch: /model " + " | ".join(_MODEL_CHOICES) + " (or a full id)"))
        return "handled"
    if cmd in ("set-scaffold", "set_scaffold", "scaffold"):
        from . import router as _r
        if arg:
            v = _r.parse_scaffold(arg)
            if v:
                ctx["scaffold_max"] = v
                print("  " + ui.dim("scaffold budget → ") + ui.key("%d nt" % v)
                      + ui.dim("  — designs over this are scaled down to fit (reasoning shown per build)"))
            else:
                print("  " + ui.dim("unknown scaffold %r — try p8064 / p7560 / m13 / or a number" % arg))
        else:
            cur = ctx.get("scaffold_max")
            print("  " + ui.dim("scaffold budget: ")
                  + (ui.key("%d nt" % cur) if cur else ui.dim("none (unbounded)"))
                  + ui.dim("   presets: " + ", ".join(sorted(_r.SCAFFOLDS))))
        return "handled"
    if cmd in ("backends", "methods"):
        for m in ctx["catalog"]:
            print("  %s %-16s %s" % ("●" if m["available"] else "○", m["name"], m["geometry"]))
        return "handled"
    if cmd in ("clear", "reset", "new"):
        ctx["clear"](); print("  " + ui.dim("context cleared — fresh thread")); return "handled"
    if cmd == "cost":
        note = "" if ctx.get("metered", True) else ui.dim(" · (local model — not billed)")
        print("  " + ui.dim("session: ") + "$%.4f" % ctx.get("cost", 0.0)
              + ui.dim(" · %d turn(s)" % ctx.get("turns", 0)) + note)
        return "handled"
    if cmd == "status":
        d = ctx.get("last") or {}
        shp = (d.get("intent") or {}).get("shape") or (d.get("intent") or {}).get("kind")
        print("  " + ui.kv("model", ui.key(ctx["model"])))
        print("  " + ui.kv("backend", ctx.get("backend", "?")))
        print("  " + ui.kv("last", ("%s · %s nt · fidelity %s" % (shp, d.get("n_nt"), d.get("fidelity"))
                                     if d.get("ok") else "—")))
        print("  " + ui.kv("cost", "$%.4f" % ctx.get("cost", 0.0)))
        return "handled"
    if cmd == "last":
        print(json.dumps(ctx.get("last"), indent=2, default=str) if ctx.get("last")
              else "  (nothing built yet)")
        return "handled"
    if cmd == "report":
        d = ctx.get("last")
        _report_design(d) if (d and d.get("ok")) else print("  build something first")
        return "handled"
    if cmd == "relax":
        d = ctx.get("last")
        if d and d.get("ok"):
            from . import oxdna
            print("  relaxing %s …" % d.get("design_dir"))
            try:
                print("  " + json.dumps(oxdna.relax_remote(d["design_dir"]), default=str)[:300])
            except Exception as e:
                print("  relax unavailable: %s" % e)
        else:
            print("  build something first")
        return "handled"
    print("  " + ui.dim("unknown command /%s — try /help" % cmd))
    return "handled"


# ---------------------------------------------------------------- backend selection
def _ollama_up(url="http://localhost:11434/api/tags"):
    try:
        urllib.request.urlopen(url, timeout=1.0)
        return True
    except Exception:
        return False


def _pick_backend():
    # Prefer the Claude CLI: subscription auth, no API key, strongest reasoning — the default for a
    # machine that already has `claude` (e.g. this one). Override with CADNAGENTIC_CHAT_BACKEND.
    forced = os.environ.get("CADNAGENTIC_CHAT_BACKEND")
    if forced in ("claude_cli", "sdk", "ollama"):
        return forced
    if _claude_cli_available():
        return "claude_cli"
    if os.environ.get("ANTHROPIC_API_KEY"):
        try:
            import anthropic  # noqa: F401
            return "sdk"
        except ImportError:
            pass
    if _ollama_up():
        return "ollama"
    return None


# ---------------------------------------------------------------- Anthropic SDK chat
def _run_sdk(model=None, max_tokens=1500):
    import anthropic
    from .agent import resolve_model
    from .core import CostMeter
    model = model or _default_model()
    client = anthropic.Anthropic()
    _welcome("Anthropic API · %s" % model)
    messages = []
    ctx = {"model": model, "backend": "Anthropic API", "catalog": _list_methods(),
           "last": None, "cost": 0.0, "turns": 0, "metered": True, "clear": lambda: messages.clear()}
    while True:
        try:
            user = tui.read_input(_CHAT_COMMANDS, key="chat").strip()
        except (EOFError, KeyboardInterrupt):
            print(ui.dim("\nbye")); return 0
        if not user:
            continue
        sig = _slash(user, ctx)
        if sig == "quit":
            print(ui.dim("bye")); return 0
        if sig == "handled":
            continue
        messages.append({"role": "user", "content": user})
        ctx["turns"] += 1
        mid = resolve_model(ctx["model"])                    # alias (from /model) -> full id
        while True:
            resp = client.messages.create(model=mid, max_tokens=max_tokens, system=SYSTEM,
                                          tools=ANTHROPIC_TOOLS, messages=messages)
            try:
                m = CostMeter(mid); m.add(resp.usage); ctx["cost"] += m.to_dict().get("cost_usd", 0.0)
            except Exception:
                pass
            messages.append({"role": "assistant", "content": resp.content})
            for b in resp.content:
                if b.type == "text" and b.text.strip():
                    print(ui.cadnagentic_says(b.text.strip()))
            if resp.stop_reason != "tool_use":
                break
            results = []
            for b in resp.content:
                if b.type != "tool_use":
                    continue
                print("  " + ui.dim("· %s %s" % (b.name, json.dumps(b.input)[:48])))
                if b.name == "design_shape":
                    _inject_scaffold(b.input, ctx)
                out = _dispatch(b.name, b.input)
                if b.name == "design_shape":
                    _echo_intent(out, b.input); print(ui.design_line(out)); _echo_scaffold(out, ctx); ctx["last"] = out
                results.append({"type": "tool_result", "tool_use_id": b.id,
                                "content": json.dumps(out, default=str)})
            messages.append({"role": "user", "content": results})


# ---------------------------------------------------------------- local Ollama chat
def _ollama_call(messages, model, timeout=180):
    body = {"model": model, "messages": messages, "tools": OLLAMA_TOOLS, "stream": False}
    req = urllib.request.Request("http://localhost:11434/api/chat",
                                 data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())["message"]


def _ollama_models():
    try:
        with urllib.request.urlopen("http://localhost:11434/api/tags", timeout=2.0) as r:
            return [m["name"] for m in json.loads(r.read()).get("models", [])]
    except Exception:
        return []


def _run_ollama(model=None):
    # use the configured model, else auto-pick whatever the user has pulled (so it just works)
    avail = _ollama_models()
    model = model or os.environ.get("CADNAGENTIC_OLLAMA_MODEL") or (avail[0] if avail else "llama3.1")
    _welcome("Ollama · %s · on-device" % model)
    messages = [{"role": "system", "content": SYSTEM}]
    ctx = {"model": model, "backend": "Ollama (local, on-device)", "catalog": _list_methods(),
           "last": None, "cost": 0.0, "turns": 0, "metered": False,
           "clear": lambda: (messages.clear(), messages.append({"role": "system", "content": SYSTEM}))}
    while True:
        try:
            user = tui.read_input(_CHAT_COMMANDS, key="chat").strip()
        except (EOFError, KeyboardInterrupt):
            print(ui.dim("\nbye")); return 0
        if not user:
            continue
        sig = _slash(user, ctx)
        if sig == "quit":
            print(ui.dim("bye")); return 0
        if sig == "handled":
            continue
        messages.append({"role": "user", "content": user})
        ctx["turns"] += 1
        spoke = False; last = None
        for _ in range(8):                                   # bounded tool loop per user turn
            try:
                msg = _ollama_call(messages, ctx["model"])
            except Exception as e:
                print("  " + ui.paint("(ollama error: %s)" % e, ui.RED)); break
            messages.append(msg)
            if msg.get("content", "").strip():
                print(ui.cadnagentic_says(msg["content"].strip())); spoke = True
            tcs = msg.get("tool_calls") or []
            if not tcs:
                break
            for tc in tcs:
                fn = tc.get("function", {})
                name = fn.get("name"); args = fn.get("arguments") or {}
                if isinstance(args, str):
                    try: args = json.loads(args)
                    except Exception: args = {}
                print("  " + ui.dim("· %s %s" % (name, json.dumps(args)[:48])))
                if name == "design_shape":
                    _inject_scaffold(args, ctx)
                last = _dispatch(name, args)
                if name == "design_shape":
                    _echo_intent(last, args); print(ui.design_line(last)); _echo_scaffold(last, ctx)
                    if last.get("ok"):
                        ctx["last"] = last
                messages.append({"role": "tool", "content": json.dumps(last, default=str)})
        if not spoke and last is not None:                   # thinking-model fallback: don't leave silence
            if last.get("ok"):
                print(ui.cadnagentic_says("Built it via %s — %s nt, scaffold %s, fidelity %s."
                      % (last.get("method"), last.get("n_nt"), last.get("scaffold_nt"), last.get("fidelity"))))
            elif "reason" in last:
                print(ui.cadnagentic_says("Couldn't build that natively: %s" % last.get("reason")))


# ---------------------------------------------------------------- Claude CLI (subscription) chat
# The default backend when the Claude CLI is on PATH: no API key, billed to the subscription. `claude
# -p` can't run the SDK's native tool-call loop with our Python tools, so this drives it as a PLANNER —
# each turn it returns a schema-constrained ACTION (design / list_methods / talk) with a structured
# intent, and the SAME verified router builds it. Bounded plan->build->comment loop per user turn.
CLI_ACTION_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["reply", "action"],
    "properties": {
        "reply": {"type": "string", "description": "what to say to the user this turn"},
        "action": {"type": "string", "enum": ["design", "synth", "relax", "report", "list_methods", "talk"],
                   "description": "design=build a KNOWN class (sphere/polyhedron/letter/bundle) via the fast "
                                  "engine; synth=an ARBITRARY shape no script covers (a Mobius strip, a "
                                  "gyroid, a bent tapering tube) — the LLM writes its geometry, gated by the "
                                  "DNA guardrails (metered); relax=oxDNA-relax the last design; report=build+"
                                  "open the infographic; list_methods=show backends; talk=just reply"},
        "prompt": {"type": "string", "description": "human-readable label, e.g. 'a 40 nm sphere'"},
        "kind": {"type": "string", "enum": ["sor", "polyhedron", "wireframe2d", "lattice", "bundle"]},
        "shape": {"type": "string", "description": "sor: sphere|ellipsoid|capsule|cone|paraboloid|"
                  "cylinder ; polyhedron: tetrahedron|cube|octahedron|dodecahedron|icosahedron|cuboctahedron"},
        "aspect": {"type": "number", "description": "SoR elongation, 1.0 round..2.6 long"},
        "radius": {"type": "integer", "description": "SoR ring radius 8-22"},
        "glyph": {"type": "string", "description": "wireframe2d: one character A-Z/0-9"},
        "helices": {"type": "integer", "description": "bundle: number of helices (e.g. 6 for a 6-helix bundle)"},
        "length_bp": {"type": "integer", "description": "bundle: length in base pairs (e.g. 84)"},
    },
}

CLI_SYSTEM = SYSTEM + (
    "\n\nYou are called as a JSON PLANNER. Return ONLY the JSON object for the schema — never use tools "
    "or read/write files. To BUILD or EDIT a shape set action='design' and fill kind+shape (aspect for "
    "elongation, glyph for a letter). A '6-helix bundle of 84 bp' is kind='bundle', helices=6, "
    "length_bp=84. For an EDIT, copy the current design's intent (shown in STATE) and change only what "
    "the user asked — aspect is how you elongate; nm size is a weak knob on the native wireframe, so "
    "don't promise exact sizing.\n"
    "For a shape OUTSIDE the known classes — a Mobius strip, a gyroid, a torus knot, a bent tapering tube, "
    "anything with no sphere/polyhedron/letter/bundle mapping — use action='synth' (put the shape in "
    "`prompt`). It is metered and slower (the LLM writes the geometry, the DNA guardrails gate it), so use "
    "'design' for the known classes and 'synth' only when 'design' can't express the shape.\n"
    "COMPOUND requests — 'make X, run the oxDNA relaxation, then produce the report' — are a PIPELINE: "
    "execute ONE step per turn-step and DO NOT ask for confirmation. First action='design' (or a "
    "bundle), then on the following step action='relax', then action='report'. Each step's result comes "
    "back in the next STATE so you can chain the next one. Only stop when every requested step is done.\n"
    "Use action='list_methods' to show backends, action='talk' to just reply. After a build/relax/report "
    "you'll see the real result in the next turn's STATE — comment on the actual numbers, and if a build "
    "came back WRONG or failed, explain what was tried and suggest a concrete change."
)


def _claude_cli_available():
    import shutil
    from .paths import CLAUDE
    return bool(shutil.which(CLAUDE) or shutil.which("claude"))


def _claude_process_turn(user, ctx, sess):
    """One chat turn (planner -> build -> comment), printing output normally. In full-screen mode that
    stdout is routed into the transcript pane; inline it just prints. Kept as a standalone function so
    both the inline loop and the full-screen app drive the identical turn logic."""
    from .agent import run_agent
    import tempfile as _t
    ctx["turns"] += 1
    turn_cost = 0.0
    pending = "USER: " + user
    for _ in range(6):                                   # bounded plan -> build -> relax -> report -> comment
        if sess["id"] is None:                           # first turn of a (new) session: full framing
            avail = ", ".join("%s(%s)" % (m["name"], "on" if m["available"] else "off")
                              for m in ctx["catalog"])
            run = run_agent("BACKENDS: %s\n%s\nReturn the JSON action." % (avail, pending),
                            model=ctx["model"], schema=CLI_ACTION_SCHEMA, timeout=180,
                            append_system=CLI_SYSTEM, cwd=_t.gettempdir())
        else:                                            # resume: the model already holds the thread
            run = run_agent(pending + "\nReturn the JSON action.", model=ctx["model"],
                            schema=CLI_ACTION_SCHEMA, timeout=180, resume=sess["id"], cwd=_t.gettempdir())
        turn_cost += run.cost.get("cost_usd") or 0.0
        if run.session_id:
            sess["id"] = run.session_id
        act = run.structured if (run.ok and run.structured) else None
        if not act:
            print("  " + ui.paint("(planner error: %s)" % (run.error or "no action"), ui.RED))
            if not run.ok:
                sess["id"] = None                        # drop a broken session; next turn is fresh
            break
        reply = (act.get("reply") or "").strip()
        if reply:
            print(ui.cadnagentic_says(reply))
        action = act.get("action", "talk")
        if action == "design":
            args = {k: act.get(k) for k in
                    ("prompt", "kind", "shape", "aspect", "radius", "glyph", "helices", "length_bp")
                    if act.get(k) is not None}
            _inject_scaffold(args, ctx)
            out = _dispatch("design_shape", args)
            _echo_intent(out, args)
            print(ui.design_line(out))
            if out.get("integrity_passed") is False:
                print("  " + ui.kv("integrity", ui.paint("✗ FAIL — " + "; ".join(out.get("integrity_reasons") or [])[:160], ui.RED), mark="▸", markc=ui.RED))
            elif out.get("integrity_passed"):
                print("  " + ui.kv("integrity", ui.paint("✓ physically sound", ui.GREEN), mark="▸", markc=ui.GREEN))
            _echo_scaffold(out, ctx)
            ctx["last"] = out
            ig = "PASS" if out.get("integrity_passed") else ("FAIL: " + "; ".join(out.get("integrity_reasons") or []))
            pending = ("TOOL design_shape built -> " + json.dumps({k: out.get(k) for k in
                       ("ok", "method", "n_nt", "scaffold_nt", "fidelity")}, default=str)
                       + " . PHYSICAL INTEGRITY = " + ig + " . If integrity FAILED, tell the user PLAINLY "
                       "that this is not a sound/finished design and WHY (e.g. scaffold-only, no staples), "
                       "and do NOT present it as complete — a report may still be produced but must carry "
                       "that caveat. If the user asked for more steps (relax/report), continue; otherwise "
                       "comment on the actual numbers.")
            continue
        if action == "synth":
            import tempfile as _t2
            from . import synth_loop
            print("  " + ui.dim("✦ open geometry synthesis (the DNA guardrails decide, not a script) …"))
            sr = synth_loop.generate_synth(act.get("prompt") or user, out_dir=_t2.mkdtemp(prefix="cadsynth_"),
                                           models=(ctx.get("model", "sonnet"),), log=lambda *m: print("   " + ui.dim(" ".join(str(x) for x in m))))
            ctx["cost"] += (sr.get("cost") or {}).get("cost_usd", 0.0)
            out = {"ok": bool(sr.get("ok")), "method": "synth", "n_nt": None, "scaffold_nt": sr.get("scaffold_nt"),
                   "fidelity": "guardrail-gated" + ("" if sr.get("verified") else " (shape-unconfirmed)"),
                   "design_dir": sr.get("design_dir"), "intent": {"shape": sr.get("shape"), "prompt": act.get("prompt") or user},
                   "integrity_passed": bool(sr.get("guardrails") and all(sr["guardrails"].values()))}
            print(ui.design_line(out))
            if sr.get("ok"):
                print("  " + ui.kv("synth", ui.paint("'%s' · %s nt · guardrail-gated%s%s" % (
                    sr.get("shape"), sr.get("scaffold_nt"), "" if sr.get("verified") else " (shape-unconfirmed)",
                    " · codified" if sr.get("codified") else ""), ui.GREEN), mark="▸", markc=ui.GREEN))
            else:
                print("  " + ui.dim("  " + (sr.get("reason") or "synthesis failed")[:100]))
            ctx["last"] = out
            pending = ("TOOL synth -> " + json.dumps({k: sr.get(k) for k in ("ok", "shape", "scaffold_nt", "codified", "verified", "reason")}, default=str)
                       + " . An arbitrary shape was built by open geometry synthesis + DNA guardrails (or honestly failed as physics-bounded). Comment on the result; if it was 'shape-unconfirmed', say it's physically sound but a coarse approximation.")
            continue
        if action == "relax":
            d = ctx.get("last")
            if d and d.get("ok") and d.get("design_dir"):
                print("  " + ui.dim("⟳ oxDNA relaxation …"))
                conf, label = _relax_design(d["design_dir"])
                if conf:
                    d["relaxed"] = label
                    print("  " + ui.kv("relaxed", ui.paint(label, ui.GREEN), mark="▸", markc=ui.GREEN))
                    pending = "TOOL relax -> %s. Do the next requested step (e.g. report) or brief the user." % label
                else:
                    print("  " + ui.kv("relax", ui.paint(label, ui.RED), mark="▸", markc=ui.RED))
                    pending = "TOOL relax -> could NOT relax (%s). Tell the user honestly." % label
            else:
                print("  " + ui.dim("  build something first")); pending = "No design to relax yet."
            continue
        if action == "report":
            d = ctx.get("last")
            if d and d.get("ok"):
                _report_design(d)
                pending = "TOOL report -> built + opened the infographic (schematic · design · relaxed). Brief the user."
            else:
                print("  " + ui.dim("  build something first")); pending = "No design to report yet."
            continue
        if action == "list_methods":
            for m in _list_methods():
                print("  %s %-16s %s" % ("●" if m["available"] else "○", m["name"], m["geometry"]))
            pending = "TOOL list_methods -> shown to the user."
            continue
        break                                            # action == talk
    ctx["cost"] += turn_cost
    if turn_cost:
        print("  " + ui.dim("· $%.4f this turn · $%.4f session  (/cost, /model, /help)"
                            % (turn_cost, ctx["cost"])))


def _run_claude_cli(model=None):
    model = model or _default_model()
    # sess["id"] = the claude session_id: None => open a FRESH session; else resume it so the model
    # keeps the whole conversation server-side (coherent, cache-warm). /clear drops it (new thread).
    sess = {"id": None}
    ctx = {"model": model, "backend": "Claude subscription (claude -p, resumed session)",
           "catalog": _list_methods(), "last": None, "cost": 0.0, "turns": 0, "metered": True,
           "clear": lambda: sess.__setitem__("id", None)}

    def turn(user):
        """Drive one turn: a /command (via _slash) or the planner loop. Returns 'quit' to exit."""
        user = (user or "").strip()
        if not user:
            return None
        sig = _slash(user, ctx)
        if sig == "quit":
            return "quit"
        if sig == "handled":
            return None
        _claude_process_turn(user, ctx, sess)
        return None

    # full-screen chat (input box PINNED to the bottom, transcript scrolls above — like Claude Code)
    if tui.fullscreen_available():
        return tui.run_fullscreen_chat(turn, _CHAT_COMMANDS, model_label="Claude · %s · stateful" % model,
                                       intro=_welcome_body("Claude subscription · %s · stateful" % model))
    # inline fallback (piped / no prompt_toolkit / not a TTY)
    _welcome("Claude subscription · %s · stateful" % model)
    while True:
        try:
            user = tui.read_input(_CHAT_COMMANDS, key="chat")
        except (EOFError, KeyboardInterrupt):
            print(ui.dim("\nbye")); return 0
        if turn(user) == "quit":
            print(ui.dim("bye")); return 0


# ---------------------------------------------------------------- entry
def run(require_backend=False):
    """Launch the chat REPL. Prefers the Claude CLI (subscription, no key); then the Anthropic SDK, then
    local Ollama. Falls back to the deterministic command shell if no LLM backend is configured (unless
    require_backend, e.g. an explicit `cadnagentic chat`)."""
    try:
        from . import setup_backends
        h = setup_backends.status_hint()
        if h:
            print(ui.dim("  ⚑ " + h))
    except Exception:
        pass
    backend = _pick_backend()
    if backend == "claude_cli":
        return _run_claude_cli()
    if backend == "sdk":
        return _run_sdk()
    if backend == "ollama":
        return _run_ollama()
    msg = ("No chat LLM is configured. Enable one of:\n"
           "  • Claude CLI:  install the `claude` CLI and sign in (subscription, no API key) — preferred\n"
           "  • Anthropic:   pip install caddna-harness[sdk]  and set ANTHROPIC_API_KEY\n"
           "  • local:       run an Ollama model (`ollama serve`; set CADNAGENTIC_OLLAMA_MODEL)\n")
    if require_backend:
        print(msg); return 1
    print(msg + "\nDropping into the deterministic command shell (no LLM needed).\n")
    from . import repl
    return repl.run()
