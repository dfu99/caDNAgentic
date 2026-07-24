"""Local-Ollama generation backend — the SAME benchmark task, driven by a local model.

The frontier A/B (caddna_harness.agent) drives `claude -p` full agents. This backend drives a
LOCAL Ollama model (e.g. qwen3:4b) through a minimal, hard-capped tool loop so the benchmark can
answer: *what does a small local model do with the identical design contract?* It is deliberately
tiny — two tools (run_bash, write_file), a turn cap, a wall-clock cap, and a destructive-command
guard — because a 4B model on CPU is slow and unpredictable and we do NOT want to hang the box.

  run_ollama_agent(prompt, model="qwen3:4b", out_dir=...) -> dict row

It is NOT a parity claim against the frontier harness (no big cached context, no subscription
metering). It is a capability probe: does design.oxdna + design.top appear on disk, and how far
did the model get. Cost is "free" (local compute) — we record wall-clock + turns instead of $.
"""
import os, json, time, subprocess, urllib.request, urllib.error

REPO = os.environ.get("CADDNA_REPO") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OLLAMA_URL = "http://localhost:11434/api/chat"

# Obvious foot-guns a small, unsupervised model must never run against the real repo.
_DENY = ("rm -rf /", "rm -rf ~", "rm -rf .", ":(){", "mkfs", "dd if=", "> /dev/sd",
         "git push", "git reset --hard", "shutdown", "reboot", "chmod -R 000", "curl", "wget")

_TOOLS = [
    {"type": "function", "function": {
        "name": "run_bash",
        "description": "Run a bash command from the caDNAgentic repo root and return combined stdout/stderr (truncated). Use for `conda activate cn24-agentic && python ...`, ls, cat, running emit_*.py generators, etc.",
        "parameters": {"type": "object", "properties": {"cmd": {"type": "string", "description": "the shell command"}}, "required": ["cmd"]}}},
    {"type": "function", "function": {
        "name": "write_file",
        "description": "Write text to a file (parent dirs auto-created). Use for scripts or small design files.",
        "parameters": {"type": "object", "properties": {
            "path": {"type": "string"}, "content": {"type": "string"}}, "required": ["path", "content"]}}},
]

_SYSTEM = ("You are a DNA-origami design agent with two tools: run_bash and write_file. "
           "ACT ONLY THROUGH TOOL CALLS. Do NOT write prose, plans, or explanations — every response "
           "until the files exist MUST be a tool call. Your FIRST move is a run_bash call listing the "
           "relevant tools (e.g. `ls experiments/chimera_v0 scripts`). Then invoke a generator, then "
           "rename its output to design.oxdna + design.top in the target dir. Only when design.oxdna "
           "and design.top both exist do you reply with one short sentence.")


def _ollama_chat(messages, model, timeout=120, num_ctx=8192):
    body = {"model": model, "messages": messages, "tools": _TOOLS, "stream": False,
            "think": False, "options": {"num_ctx": num_ctx, "temperature": 0.4, "num_predict": 1024}}
    req = urllib.request.Request(OLLAMA_URL, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def _run_bash(cmd, bash_timeout=90):
    low = cmd.lower()
    if any(d in low for d in _DENY):
        return "BLOCKED: command matched the destructive-command guard and was not run."
    try:
        p = subprocess.run(cmd, shell=True, cwd=REPO, capture_output=True, text=True, timeout=bash_timeout)
        out = (p.stdout or "") + (("\n[stderr]\n" + p.stderr) if p.stderr else "")
    except subprocess.TimeoutExpired:
        return "TIMEOUT: command exceeded %ss and was killed." % bash_timeout
    except Exception as e:
        return "ERROR: %s" % (str(e)[:200])
    return out[:3000] if out.strip() else "(no output)"


def _write_file(path, content):
    ap = path if os.path.isabs(path) else os.path.join(REPO, path)
    try:
        os.makedirs(os.path.dirname(ap), exist_ok=True)
        with open(ap, "w") as f:
            f.write(content)
        return "wrote %d bytes to %s" % (len(content), path)
    except Exception as e:
        return "ERROR writing %s: %s" % (path, str(e)[:200])


def run_ollama_agent(prompt, model="qwen3:4b", out_dir=None, max_turns=10, wall_s=300,
                     bash_timeout=90, req_timeout=120, log=lambda *a: None):
    """Drive a local Ollama model through a bounded tool loop on the benchmark task.

    Returns a row dict: {model, ok, design_ok, turns, tool_calls, wall_s, timed_out, final_text, error}.
    Hard caps everywhere: max_turns tool rounds, wall_s total, bash_timeout per command.
    """
    t0 = time.time()
    messages = [{"role": "system", "content": _SYSTEM}, {"role": "user", "content": prompt}]
    tool_calls = 0
    final_text = ""
    error = ""
    timed_out = False
    for turn in range(max_turns):
        if time.time() - t0 > wall_s:
            timed_out = True
            break
        try:
            resp = _ollama_chat(messages, model, timeout=req_timeout)
        except (urllib.error.URLError, TimeoutError, Exception) as e:
            error = "ollama chat failed: %s" % (str(e)[:200])
            break
        msg = resp.get("message", {}) or {}
        messages.append({"role": "assistant", "content": msg.get("content", ""),
                         **({"tool_calls": msg["tool_calls"]} if msg.get("tool_calls") else {})})
        tcs = msg.get("tool_calls") or []
        if not tcs:
            final_text = (msg.get("content") or "").strip()
            # If it declared "done" but produced nothing, nudge once, then accept.
            if out_dir and not _design_ok(out_dir) and turn < max_turns - 1 and "NUDGED" not in error:
                error = "NUDGED"
                messages.append({"role": "user", "content":
                    "design.oxdna and design.top do NOT exist yet. Actually create them with run_bash/write_file now."})
                continue
            break
        for tc in tcs:
            fn = (tc.get("function") or {})
            name = fn.get("name", "")
            args = fn.get("arguments", {})
            if isinstance(args, str):
                try: args = json.loads(args)
                except Exception: args = {}
            tool_calls += 1
            if name == "run_bash":
                result = _run_bash(args.get("cmd", ""), bash_timeout)
            elif name == "write_file":
                result = _write_file(args.get("path", ""), args.get("content", ""))
            else:
                result = "unknown tool: %s" % name
            log("  turn %d %s -> %s" % (turn, name, result[:80].replace("\n", " ")))
            messages.append({"role": "tool", "tool_name": name, "content": result[:3000]})
    if error == "NUDGED":
        error = ""
    return {
        "model": model, "ok": not error, "design_ok": _design_ok(out_dir) if out_dir else None,
        "turns": turn + 1, "tool_calls": tool_calls, "wall_s": round(time.time() - t0, 1),
        "timed_out": timed_out, "final_text": final_text[:240], "error": error[:200],
    }


def _design_ok(out_dir):
    if not out_dir:
        return False
    top = os.path.join(out_dir, "design.top")
    conf = os.path.join(out_dir, "design.oxdna")
    return os.path.exists(top) and os.path.exists(conf) and os.path.getsize(top) > 0
