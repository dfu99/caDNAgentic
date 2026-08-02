"""Code-writing-agent generation backend — the shippable path that needs NO API key.

This is the parity backend. The real A/B (scripts/benchmark_workflow.js) generates each
design with a FULL agent (Bash/Write/Read tools) that writes, runs, and debugs emitter
code until a valid design is on disk — not a thin parameter-picking tool call. That is the
regime whose token cost the PI wants measured. This module reproduces it as installable
software by driving a headless `claude -p` agent instead of the in-session Workflow tool.

  run_agent(prompt, model="opus")  ->  AgentRun

`claude -p ... --output-format json` runs on the Claude subscription (no ANTHROPIC_API_KEY)
and returns a result JSON with EXACT accounting: total_cost_usd (what the tokens would bill
on the API) and a per-model `modelUsage` breakdown. That is strictly better than the
path-based token attribution the workflow post-processing had to reconstruct (lesson #252).
"""
import os, json, subprocess, shutil
from dataclasses import dataclass, field
from typing import Optional

from .paths import REPO, CLAUDE

# Short aliases used by the A/B workflow (model: 'fable' | 'opus') -> full CLI model ids.
MODEL_ALIASES = {
    "fable": "claude-fable-5",
    "opus": "claude-opus-4-8",
    "sonnet": "claude-sonnet-5",
    "haiku": "claude-haiku-4-5-20251001",
}

def resolve_model(model: str) -> str:
    return MODEL_ALIASES.get(model, model)


@dataclass
class AgentRun:
    """One headless agent invocation, with exact subscription cost accounting."""
    ok: bool
    model: str                       # full model id actually driven
    result_text: str = ""            # the agent's final message
    structured: Optional[dict] = None  # parsed JSON if a --json-schema was requested
    cost: dict = field(default_factory=dict)   # {cost_usd, *_tokens, total_tokens, num_turns, models}
    num_turns: int = 0
    duration_ms: int = 0
    session_id: str = ""
    is_error: bool = False
    error: str = ""
    raw: dict = field(default_factory=dict)     # the full result JSON (minus bulky fields)


def _cost_from_result(rj: dict) -> dict:
    """Build a CostMeter-compatible cost dict from a `claude -p` result JSON.

    Uses `modelUsage` (cumulative per-model token counts) for tokens and the top-level
    `total_cost_usd` (Anthropic's own price of those tokens, cache multipliers included)
    for dollars — authoritative, not re-derived from a list-price table.
    """
    mu = rj.get("modelUsage", {}) or {}
    tin = tout = tcr = tcc = 0
    models = {}
    for name, u in mu.items():
        i = u.get("inputTokens", 0) or 0
        o = u.get("outputTokens", 0) or 0
        cr = u.get("cacheReadInputTokens", 0) or 0
        cc = u.get("cacheCreationInputTokens", 0) or 0
        tin += i; tout += o; tcr += cr; tcc += cc
        models[name] = {"input_tokens": i, "output_tokens": o, "cache_read_input_tokens": cr,
                        "cache_creation_input_tokens": cc, "cost_usd": round(u.get("costUSD", 0.0), 6)}
    return {
        "cost_usd": round(rj.get("total_cost_usd", 0.0), 6),   # authoritative (billed)
        "input_tokens": tin, "output_tokens": tout,
        "cache_read_input_tokens": tcr, "cache_creation_input_tokens": tcc,
        "total_tokens": tin + tout + tcr + tcc,
        "num_turns": rj.get("num_turns", 0),
        "billed": True, "models": models,
    }


def run_agent(prompt, model="opus", cwd=REPO, schema=None, allowed_tools=None,
              add_dirs=None, timeout=1800, append_system=None, capture_dir=None, resume=None):
    """Run one headless `claude -p` agent and return an AgentRun with exact token cost.

    prompt        the full task prompt (the agent has Bash/Write/Read and writes files itself)
    model         short alias ('fable'/'opus') or a full model id
    schema        optional JSON Schema -> forces structured final output (parsed into .structured)
    allowed_tools optional list to restrict tools (default: all, code-writing agent)
    timeout       seconds; a design agent budgets ~5-8 min, default 30 min ceiling
    capture_dir   if set, write raw stdout there as agent_result.json (audit trail)
    resume        a session_id to CONTINUE (`--resume <id>`) so the model keeps full conversation
                  state server-side across turns (cache-warm, coherent) — pass the .session_id from a
                  prior run. Isolated by explicit id (never `-c`, which could grab another live session).
    """
    full_model = resolve_model(model)
    cmd = [CLAUDE, "-p", str(prompt), "--model", full_model,
           "--output-format", "json", "--dangerously-skip-permissions"]
    if resume:
        cmd += ["--resume", str(resume)]
    if schema is not None:
        cmd += ["--json-schema", json.dumps(schema)]
    if allowed_tools:
        cmd += ["--allowed-tools", *allowed_tools]
    for d in (add_dirs or []):
        cmd += ["--add-dir", d]
    if append_system:
        cmd += ["--append-system-prompt", append_system]

    try:
        # stdin=DEVNULL is load-bearing: `claude -p` APPENDS inherited stdin to the prompt, so
        # without this the nested agent's prompt is non-hermetic — any stdin the caller has (e.g. a
        # `python - <<'PY'` driver heredoc) leaks in and the agent may act on it (verified: a leaked
        # driver made a nested agent recursively re-run generate_agent in the background and defer).
        proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout,
                              stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        # The agent was killed mid-run, so `claude -p` never emitted its result JSON and the
        # token cost is UNRECOVERABLE on this path (see agent.py note: stream-json can salvage
        # partial usage — the documented enhancement). Fail honestly: flag cost as unmetered
        # rather than returning a silent $0/null that would corrupt an A/B cost comparison. Any
        # design the agent wrote to disk before the kill is still read back by the caller.
        return AgentRun(ok=False, model=full_model, is_error=True,
                        error="timeout after %ss (cost NOT captured; raise timeout or reduce CPU contention)" % timeout,
                        cost={"cost_usd": None, "billed": False, "timed_out": True})

    out = proc.stdout.strip()
    if capture_dir:
        os.makedirs(capture_dir, exist_ok=True)
        with open(os.path.join(capture_dir, "agent_result.json"), "w") as f:
            f.write(proc.stdout)
    try:
        rj = json.loads(out)
    except Exception:
        return AgentRun(ok=False, model=full_model, is_error=True,
                        error="non-JSON result: " + (proc.stderr or out or "")[-400:])

    result_text = rj.get("result", "") or ""
    structured = None
    if schema is not None:
        try:
            structured = json.loads(result_text) if isinstance(result_text, str) else result_text
        except Exception:
            structured = None
    is_err = bool(rj.get("is_error")) or rj.get("subtype") not in (None, "success")
    slim = {k: rj.get(k) for k in ("subtype", "stop_reason", "api_error_status", "terminal_reason")}
    return AgentRun(
        ok=not is_err, model=full_model, result_text=result_text, structured=structured,
        cost=_cost_from_result(rj), num_turns=rj.get("num_turns", 0),
        duration_ms=rj.get("duration_ms", 0), session_id=rj.get("session_id", ""),
        is_error=is_err, error=(rj.get("api_error_status") or "") if is_err else "", raw=slim,
    )
