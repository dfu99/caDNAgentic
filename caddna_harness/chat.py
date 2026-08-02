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


def _welcome(backend_label):
    from . import methods
    avail = [m for m in methods.catalog() if m["available"]]
    print("\n" + ui.banner())
    print()
    body = [
        "%s Describe a shape in plain language — I build it with the native engine, fidelity-gated."
        % ui.paint("✦", ui.TEAL),
        "  ask for a %s, a %s, or a %s · %s for commands · %s to quit"
        % (ui.key("sphere"), ui.key("polyhedron"), ui.key("letter"), ui.key("/help"), ui.key("/exit")),
        "",
        ui.kv("model", backend_label),
        ui.kv("methods", "%d native tools  %s" % (len(avail), ui.ready())),
        ui.kv("verifier", "shape fidelity  %s" % ui.paint("✓ armed", ui.GREEN)),
    ]
    print(ui.panel(body))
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


def _design_shape(prompt, params=None):
    """Build a shape and report ground-truth (nt / scaffold / fidelity). If the caller supplies
    STRUCTURED params (kind/shape/aspect/...), route them directly — so elongation ('aspect') and an
    exact shape/kind take effect. Otherwise fall back to keyword resolution of the prompt string. This
    is what lets 'make it more elongated' actually change the design: the keyword resolver pins SoR
    aspect at 1.0, so an edit MUST come through the structured path."""
    import tempfile
    from . import router
    params = params or {}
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
        return {"ok": True, "method": w.get("method"), "tool": w.get("tool"), "n_nt": w.get("n_nt"),
                "scaffold_nt": w.get("scaffold_nt"), "fidelity": fid.get("verdict"),
                "score": fid.get("iou", fid.get("egi_corr")), "design_dir": w.get("design_dir"),
                "intent": r.get("intent"), "params": w.get("params"), "n_attempts": r.get("n_attempts"),
                "scaffold_max": r.get("scaffold_max")}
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
    try:
        info = report_single.build_report(d["design_dir"], prompt=intent.get("prompt", "design"),
                                          shape=str(intent.get("shape", intent.get("kind", "design"))),
                                          fidelity=fline)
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
            print("  " + ui.dim("model → ") + ui.key(arg))
        else:
            print("  " + ui.dim("model: ") + ui.key(ctx["model"])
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
    model = model or os.environ.get("CADNAGENTIC_CHAT_MODEL", "sonnet")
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
        "action": {"type": "string", "enum": ["design", "list_methods", "talk"],
                   "description": "design=build/rebuild a shape (fill the fields); list_methods=show "
                                  "backends; talk=just reply (no build)"},
        "prompt": {"type": "string", "description": "human-readable label, e.g. 'a 40 nm sphere'"},
        "kind": {"type": "string", "enum": ["sor", "polyhedron", "wireframe2d", "lattice"]},
        "shape": {"type": "string", "description": "sor: sphere|ellipsoid|capsule|cone|paraboloid|"
                  "cylinder ; polyhedron: tetrahedron|cube|octahedron|dodecahedron|icosahedron|cuboctahedron"},
        "aspect": {"type": "number", "description": "SoR elongation, 1.0 round..2.6 long"},
        "radius": {"type": "integer", "description": "SoR ring radius 8-22"},
        "glyph": {"type": "string", "description": "wireframe2d: one character A-Z/0-9"},
    },
}

CLI_SYSTEM = SYSTEM + (
    "\n\nYou are called as a JSON PLANNER. Return ONLY the JSON object for the schema — never use tools "
    "or read/write files. To BUILD or EDIT a shape set action='design' and fill kind+shape (aspect for "
    "elongation, glyph for a letter). For an EDIT, copy the current design's intent (shown in STATE) and "
    "change only what the user asked — remember aspect is how you elongate; nm size is a weak knob on the "
    "native wireframe, so don't promise exact sizing. Use action='list_methods' to show backends, "
    "action='talk' to just reply. After a build you'll see the real nt/scaffold/fidelity in the next "
    "turn's STATE/history — comment on those actual numbers, and if a build came back WRONG or failed, "
    "explain what was tried and suggest a concrete change."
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
    for _ in range(4):                                   # bounded plan -> build -> comment loop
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
            args = {k: act.get(k) for k in ("prompt", "kind", "shape", "aspect", "radius", "glyph")
                    if act.get(k) is not None}
            _inject_scaffold(args, ctx)
            out = _dispatch("design_shape", args)
            _echo_intent(out, args)
            print(ui.design_line(out))
            _echo_scaffold(out, ctx)
            ctx["last"] = out
            pending = ("TOOL design_shape built -> " + json.dumps(out, default=str)[:320]
                       + " . Comment on the actual numbers for the user, or continue.")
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
    model = model or os.environ.get("CADNAGENTIC_CHAT_MODEL", "sonnet")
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
        return tui.run_fullscreen_chat(turn, _CHAT_COMMANDS, model_label="Claude · %s · stateful" % model)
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
