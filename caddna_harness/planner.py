"""LLM planner on LangGraph — the autonomous multi-step layer over the Session state machine.

This is the ONE place LangGraph earns its keep (see the architecture discussion): turning a natural-
language GOAL ("import this design, widen the cavity to 50 nm, then verify it's still valid") into a
sequence of Session ops, with branching and a bounded loop. Everything below LangGraph — the Design,
the ops, the 3D Structure — is deterministic Python; LangGraph only orchestrates the plan/act loop.

Graph:  plan --> act --> (route: plan again | END)
  plan : the LLM sees the goal + current 3D structural state + the ops legal for this design, and picks
         the SINGLE next op (or 'done'). It never invents ops — ops() bounds its moves.
  act  : execute that op on the Session (mutating ops snapshot -> undo-able; analyze/verify/export read).
  route: stop on done / error / step budget, else plan the next step.

Optional dependency: `pip install caddna-harness[planner]` (langgraph). The LLM call reuses the package's
own headless `claude -p` agent (subscription, no ANTHROPIC_API_KEY) — no langchain LLM wrappers.
"""
import json

from .session import Session, REGISTRY

_ACTION_SCHEMA = {
    "type": "object",
    "properties": {
        "reasoning": {"type": "string", "description": "one sentence: why this op advances the goal"},
        "op": {"type": "string", "description": "an available op name, or 'analyze'/'verify'/'export'/'done'"},
        "params": {"type": "object", "description": "params for the op (e.g. {\"target_width_nm\": 50})"},
    },
    "required": ["op", "reasoning"],
}


def _ops_catalog(session):
    """The ops legal for the current design + the read/export/done meta-ops — the LLM's move set."""
    lines = []
    for o in session.ops():
        if o["name"] in ("analyze", "verify"):
            continue
        lines.append("  %-16s %s  params=%s" % (o["name"], o["help"], json.dumps(o["params"])))
    lines.append("  %-16s %s" % ("analyze", "3D structural report (helices, cavity, crossovers)"))
    lines.append("  %-16s %s" % ("verify", "cadnano structural validity check"))
    lines.append("  %-16s %s" % ("export", 'params={"fmt":"oxdna|pdb|cadnano","path":"..."}'))
    lines.append("  %-16s %s" % ("done", "the goal is achieved — stop"))
    return "\n".join(lines)


def _plan_prompt(state):
    session = state["session"]
    st = session.state()
    hist = "\n".join("  step %d: %s(%s) -> %s" % (i + 1, h["op"], json.dumps(h.get("params", {})),
                                                  json.dumps(h.get("result", ""))[:120])
                     for i, h in enumerate(state["history"])) or "  (none yet)"
    return (
        "You are planning DNA-origami design edits. Achieve the GOAL by choosing ONE next op each step.\n\n"
        "GOAL: %s\n\n"
        "CURRENT DESIGN: %s\n\n"
        "AVAILABLE OPS (you may ONLY use these):\n%s\n\n"
        "STEPS SO FAR:\n%s\n\n"
        "Pick the SINGLE next op that advances the goal. Use 'analyze' to inspect the 3D structure if you "
        "need to check a result (e.g. the cavity width). Choose op='done' ONLY when the goal is fully met. "
        "Return {op, params, reasoning}." % (
            state["goal"], json.dumps(st["current"]), _ops_catalog(session), hist))


def _node_plan(state):
    from .agent import run_agent
    run = run_agent(_plan_prompt(state), model=state["model"], schema=_ACTION_SCHEMA)
    action = run.structured or {"op": "done", "reasoning": "planner returned no action"}
    return {"next_action": action, "steps": state["steps"] + 1}


def _node_act(state):
    session = state["session"]
    a = state["next_action"]
    op = a.get("op"); params = a.get("params") or {}
    rec = {"op": op, "params": params, "reasoning": a.get("reasoning", "")}
    try:
        if op == "done":
            return {"done": True, "history": state["history"] + [{**rec, "result": "done"}]}
        if op == "analyze":
            rec["result"] = session.analyze()
        elif op == "verify":
            rec["result"] = session.verify()
        elif op == "export":
            rec["result"] = {"exported": session.export(params.get("fmt", "oxdna"), params["path"])}
        elif op in REGISTRY:
            d = session.apply(op, **params)
            rec["result"] = {"applied": op, "design": d.id, "valid": session.verify().get("cadnano_valid")}
        else:
            rec["result"] = {"error": "unknown op %r" % op}
            return {"error": "unknown op %r" % op, "history": state["history"] + [rec]}
    except Exception as e:
        rec["result"] = {"error": str(e)[:160]}
        return {"error": str(e)[:160], "history": state["history"] + [rec]}
    return {"history": state["history"] + [rec]}


def _route(state):
    if state.get("done") or state.get("error"):
        return "END"
    if state["steps"] >= state["max_steps"]:
        return "END"
    return "plan"


def build_graph():
    """Compile the LangGraph plan/act loop. Raises ImportError if langgraph isn't installed."""
    from langgraph.graph import StateGraph, END
    try:
        from typing import TypedDict, Any
        class PlanState(TypedDict, total=False):
            goal: str; session: Any; model: str; history: list
            next_action: dict; done: bool; error: str; steps: int; max_steps: int
        schema = PlanState
    except Exception:
        schema = dict
    g = StateGraph(schema)
    g.add_node("plan", _node_plan)
    g.add_node("act", _node_act)
    g.set_entry_point("plan")
    g.add_edge("plan", "act")
    g.add_conditional_edges("act", _route, {"plan": "plan", "END": END})
    return g.compile()


def plan_and_run(goal, session=None, model="sonnet", max_steps=8):
    """Drive the Session to achieve `goal` autonomously. Returns {ok, steps, history, final_state}.

    Bounded: at most max_steps ops. The LLM is confined to the ops legal for the current design
    (session.ops()), so it cannot invent unsafe operations — the graph is the guardrail."""
    session = session or Session()
    app = build_graph()
    init = {"goal": goal, "session": session, "model": model, "history": [],
            "steps": 0, "max_steps": max_steps, "done": False, "error": ""}
    final = app.invoke(init, config={"recursion_limit": max_steps * 3 + 5})
    return {
        "ok": bool(final.get("done")) and not final.get("error"),
        "steps": final.get("steps"), "error": final.get("error", ""),
        "history": [{"op": h["op"], "params": h.get("params"), "reasoning": h.get("reasoning", ""),
                     "result": h.get("result")} for h in final.get("history", [])],
        "final_state": session.state(),
    }
