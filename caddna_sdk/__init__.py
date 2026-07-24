"""caddna_sdk — the caDNAgentic design pipeline as a standalone Claude Agent SDK program.

Reproduces the Claude-Code-Workflow-driven pipeline (A/B generation, token metering,
shape-fidelity, oxDNA relaxation, visualization, reports) as an owned, teardown-proof
program driven by `claude_agent_sdk.query()`. Unlike the in-session Workflow, a detached
run of this survives Claude Code session teardown (it is a plain OS process).

Modules:
  generate  — SDK-driven design generation (per shape x model), first-class token cost.
  pipeline  — orchestrates generate -> fidelity -> oxDNA -> render -> report (wraps the
              existing verified scripts; same on-disk contract as the Workflow pipeline).
"""
__all__ = ["generate", "pipeline"]
