#!/usr/bin/env python3
"""Compact capability-probe card: a LOCAL model (qwen3:4b) driven by the benchmark harness.

Reads experiments/ab_test_fidelity/ollama_results.jsonl. Shows the frontier-vs-local gap on the
SAME 3 easy shapes: frontier arms produce a design; the local 4B model produces none because it
narrates instead of calling tools — even though it CAN tool-call on a trivial control task.
Writes figures/ollama_qwen3_probe_<date>.png.
"""
import os, json, datetime
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TODAY = datetime.date.today().isoformat()
OK, BAD, INK, MUTE = "#16a34a", "#dc2626", "#1f2937", "#6b7280"

rows = [json.loads(l) for l in open(os.path.join(ROOT, "experiments", "ab_test_fidelity", "ollama_results.jsonl")) if l.strip()]
rows = {r["shape_id"]: r for r in rows}          # last-wins
order = ["rect_20x30", "sphere_50nm", "cuboid_20x20x20"]
rows = [rows[k] for k in order if k in rows]

fig = plt.figure(figsize=(11.5, 5.8), dpi=140, facecolor="white")
ax = fig.add_axes([0.04, 0.06, 0.92, 0.74]); ax.axis("off")
fig.suptitle("Local-model probe  —  qwen3:4b (4B, CPU) on the caDNAgentic benchmark harness",
             fontsize=14.5, fontweight="bold", x=0.5, y=0.96, color=INK)
fig.text(0.5, 0.87, "Same design contract as the frontier A/B, driven through a bounded local tool loop "
         "(caddna_harness.ollama_agent). 3 EASY shapes only — deliberately small.",
         ha="center", fontsize=10, color=MUTE)

# table
cols = ["shape", "frontier arms\n(Opus/Fable/Sonnet)", "qwen3:4b\ndesign?", "tool calls", "wall", "what it did"]
xs = [0.02, 0.20, 0.40, 0.545, 0.66, 0.75]
yh = 0.90
ax.text(0, yh, "", transform=ax.transAxes)
for x, c in zip(xs, cols):
    ax.text(x, 0.95, c, fontsize=9.5, fontweight="bold", color=INK, transform=ax.transAxes, va="top")
y = 0.72
for r in rows:
    ax.text(xs[0], y, r["shape_id"], fontsize=10, family="monospace", color=INK, transform=ax.transAxes, va="center")
    ax.text(xs[1], y, "✓ design", fontsize=10, color=OK, transform=ax.transAxes, va="center")
    ax.text(xs[2], y, "✗ none", fontsize=10, fontweight="bold", color=BAD, transform=ax.transAxes, va="center")
    ax.text(xs[3], y, str(r["tool_calls"]), fontsize=10, color=BAD, transform=ax.transAxes, va="center")
    ax.text(xs[4], y, "%.0fs" % r["wall_s"], fontsize=10, color=MUTE, transform=ax.transAxes, va="center")
    ax.text(xs[5], y, "narrated a plan, never acted", fontsize=9, style="italic", color=MUTE, transform=ax.transAxes, va="center")
    y -= 0.16

# verdict band
ax.axhline(0.14, xmin=0.02, xmax=0.98, color="#e5e7eb")
ax.text(0.02, 0.05,
        "VERDICT  qwen3:4b: 0 / 3 designs, 0 tool calls.  It emits reasoning prose ('Okay, let's see...') instead of invoking run_bash/write_file.\n"
        "CONTROL  On a trivial task (add 15+27) qwen3:4b DOES emit a correct tool call — so tool-calling works; the gap is TASK COMPLEXITY, not the harness.\n"
        "SAFETY   Ran on CPU, ~135 s/shape, hard turn+wall caps + a destructive-command guard. No GPU hang. Frontier-vs-local gap is decisive.",
        fontsize=9.2, color=INK, transform=ax.transAxes, va="top", linespacing=1.6, family="monospace")

out = os.path.join(ROOT, "figures", "ollama_qwen3_probe_%s.png" % TODAY)
fig.savefig(out, dpi=140, facecolor="white", bbox_inches="tight")
print("wrote", out)
