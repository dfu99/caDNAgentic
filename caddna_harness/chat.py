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


def _welcome(backend_label):
    from . import methods
    avail = [m for m in methods.catalog() if m["available"]]
    print("\n" + ui.banner())
    print()
    body = [
        "%s Describe a shape in plain language — I build it with the native engine, fidelity-gated."
        % ui.paint("✦", ui.TEAL),
        "  ask for a %s, a %s, or a %s · %s to quit"
        % (ui.key("sphere"), ui.key("polyhedron"), ui.key("letter"), ui.key(":quit")),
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
     "description": "Design a DNA-origami structure from a natural-language shape description "
                    "(sphere/ellipsoid/tube/capsule/cone, a wireframe polyhedron like octahedron or "
                    "dodecahedron, or a letter/glyph). Returns ok, method, nt count, scaffold length, "
                    "fidelity verdict, and the output directory — or ok=false with the reason.",
     "input_schema": {"type": "object", "additionalProperties": False,
                      "properties": {"prompt": {"type": "string",
                                     "description": "the shape to build, e.g. \"a 40 nm sphere\" or \"letter 'A'\""}},
                      "required": ["prompt"]}},
    {"name": "list_methods",
     "description": "List the design backends in the ledger and which are usable in this install.",
     "input_schema": {"type": "object", "additionalProperties": False, "properties": {}}},
]

OLLAMA_TOOLS = [{"type": "function", "function": {k: v for k, v in t.items() if k != "input_schema"} |
                 {"parameters": t["input_schema"]}} for t in ANTHROPIC_TOOLS]


# ---------------------------------------------------------------- tool implementations (shared)
def _design_shape(prompt):
    import tempfile
    from . import router
    r = router.route(str(prompt), out_dir=tempfile.mkdtemp(prefix="cadchat_"), log=lambda *a: None)
    if r.get("ok"):
        w = r["winner"]; fid = w.get("fidelity") or {}
        return {"ok": True, "method": w.get("method"), "tool": w.get("tool"), "n_nt": w.get("n_nt"),
                "scaffold_nt": w.get("scaffold_nt"), "fidelity": fid.get("verdict"),
                "score": fid.get("iou"), "design_dir": w.get("design_dir")}
    return {"ok": False, "reason": r.get("reason", "no fidelity-passing build"),
            "methods_tried": r.get("methods_tried")}


def _list_methods():
    from . import methods
    return [{"name": m["name"], "geometry": m["geometry"], "available": m["available"]}
            for m in methods.catalog()]


def _dispatch(name, args):
    args = args or {}
    if name == "design_shape":
        return _design_shape(args.get("prompt", ""))
    if name == "list_methods":
        return _list_methods()
    return {"error": "unknown tool %r" % name}


# ---------------------------------------------------------------- backend selection
def _ollama_up(url="http://localhost:11434/api/tags"):
    try:
        urllib.request.urlopen(url, timeout=1.0)
        return True
    except Exception:
        return False


def _pick_backend():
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
    model = model or os.environ.get("CADNAGENTIC_CHAT_MODEL", "claude-sonnet-5")
    client = anthropic.Anthropic()
    _welcome("Anthropic · %s" % model)
    messages = []
    while True:
        try:
            user = input(ui.prompt("you › ")).strip()
        except (EOFError, KeyboardInterrupt):
            print(ui.dim("\nbye")); return 0
        if not user:
            continue
        if user.lower().lstrip(":") in ("quit", "exit", "q"):
            print(ui.dim("bye")); return 0
        messages.append({"role": "user", "content": user})
        while True:
            resp = client.messages.create(model=model, max_tokens=max_tokens, system=SYSTEM,
                                          tools=ANTHROPIC_TOOLS, messages=messages)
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
                out = _dispatch(b.name, b.input)
                if b.name == "design_shape":
                    print(ui.design_line(out))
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
    while True:
        try:
            user = input(ui.prompt("you › ")).strip()
        except (EOFError, KeyboardInterrupt):
            print(ui.dim("\nbye")); return 0
        if not user:
            continue
        if user.lower().lstrip(":") in ("quit", "exit", "q"):
            print(ui.dim("bye")); return 0
        messages.append({"role": "user", "content": user})
        spoke = False; last = None
        for _ in range(8):                                   # bounded tool loop per user turn
            try:
                msg = _ollama_call(messages, model)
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
                last = _dispatch(name, args)
                if name == "design_shape":
                    print(ui.design_line(last))
                messages.append({"role": "tool", "content": json.dumps(last, default=str)})
        if not spoke and last is not None:                   # thinking-model fallback: don't leave silence
            if last.get("ok"):
                print(ui.cadnagentic_says("Built it via %s — %s nt, scaffold %s, fidelity %s."
                      % (last.get("method"), last.get("n_nt"), last.get("scaffold_nt"), last.get("fidelity"))))
            elif "reason" in last:
                print(ui.cadnagentic_says("Couldn't build that natively: %s" % last.get("reason")))


# ---------------------------------------------------------------- entry
def run(require_backend=False):
    """Launch the chat REPL. Falls back to the deterministic command shell if no LLM backend is
    configured (unless require_backend, e.g. an explicit `cadnagentic chat`)."""
    backend = _pick_backend()
    if backend == "sdk":
        return _run_sdk()
    if backend == "ollama":
        return _run_ollama()
    msg = ("No chat LLM is configured. Enable one of:\n"
           "  • Anthropic:  pip install caddna-harness[sdk]  and set ANTHROPIC_API_KEY\n"
           "  • local:      run an Ollama model (`ollama serve`; set CADNAGENTIC_OLLAMA_MODEL)\n")
    if require_backend:
        print(msg); return 1
    print(msg + "\nDropping into the deterministic command shell (no LLM needed).\n")
    from . import repl
    return repl.run()
