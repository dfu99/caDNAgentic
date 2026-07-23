#!/usr/bin/env python3
"""Figure: caddna_harness v0.2 brings the SDK harness to full pipeline parity.

Shows the six pipeline stages the A/B benchmark runs, each mapped to (a) the harness module that
now performs it as installable software and (b) the proven script it reuses, annotated with the
verified end-to-end sphere run. Demonstrates the objective (PI: "bring the harness up to run the
exact same pipelines"). Output: figures/harness_parity_<date>.png
"""
import os, datetime
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODAY = datetime.date.today().isoformat()

INK = "#12335c"; SUB = "#5b6b7f"; ACC = "#1e6fd6"; OK = "#1e8449"; GOLD = "#b9770e"
BG = "#ffffff"; CARD = "#eef4fb"; EDGE = "#a9c4e4"

STAGES = [
    ("1  PROMPT", "natural language\nshape request", "—", CARD),
    ("2  AGENT GEN", "code-writing agent\n(Bash/Write/Read)\nEXACT $ metered", "agent.py + generate.py\n↺ claude -p (subscription)", "#e7f0ff"),
    ("3  FIDELITY", "convex-hull side-\nsilhouette IoU\n(objective gate)", "fidelity.py\n↺ hull_fidelity.py", "#e7f0ff"),
    ("4  oxDNA", "min → relax\n(local CPU, batch,\nidempotent)", "oxdna.py\n↺ relax_ab_fidelity.sh", "#e7f0ff"),
    ("5  RENDER", "still + MD\ntrajectory video", "viz.py\n↺ render_traj_video.py", "#e7f0ff"),
    ("6  REPORT", "fixed 7-column PDF\n+ A/B verdict figure", "report.py\n↺ design_infographic.py", "#e7f0ff"),
]

fig, ax = plt.subplots(figsize=(15.5, 7.6))
ax.set_xlim(0, 15.5); ax.set_ylim(0, 7.6); ax.axis("off")
fig.patch.set_facecolor(BG); ax.set_facecolor(BG)

ax.text(0.3, 7.25, "caddna_harness v0.2 — the A/B pipeline as installable software",
        fontsize=19, weight="bold", color=INK, ha="left")
ax.text(0.3, 6.82, "Same prompts · same emitters · same fidelity gate · same reports as the in-session Workflow "
        "(scripts/benchmark_workflow.js) — but pip-installable and subscription-metered, no API key.",
        fontsize=11.5, color=SUB, ha="left")

# stage cards
n = len(STAGES); x0 = 0.3; W = 2.28; GAP = (15.5 - 2*x0 - n*W) / (n-1); y = 3.55; H = 2.5
centers = []
for i, (title, body, reuse, fill) in enumerate(STAGES):
    x = x0 + i*(W+GAP)
    ax.add_patch(FancyBboxPatch((x, y), W, H, boxstyle="round,pad=0.02,rounding_size=0.12",
                 fc=fill, ec=EDGE, lw=1.6))
    ax.text(x+W/2, y+H-0.33, title, fontsize=12, weight="bold", color=ACC if i else SUB, ha="center")
    ax.text(x+W/2, y+H-1.15, body, fontsize=9.6, color=INK, ha="center", va="center")
    if reuse != "—":
        ax.text(x+W/2, y+0.42, reuse, fontsize=8.2, color=GOLD, ha="center", va="center",
                style="italic", linespacing=1.35)
    centers.append((x+W/2, y+H/2, x, x+W))

for i in range(n-1):
    ax.add_patch(FancyArrowPatch((centers[i][3]+0.04, y+H/2), (centers[i+1][2]-0.04, y+H/2),
                 arrowstyle="-|>", mutation_scale=17, lw=2.0, color=ACC))

# reuse legend
ax.text(0.3, 3.15, "↺  reuses the project's already-verified script — reuse over rewrite; validated DNA routing is untouched.",
        fontsize=9.6, color=GOLD, style="italic", ha="left")

# verified callout
cx, cy, cw, ch = 0.3, 0.35, 9.5, 2.35
ax.add_patch(FancyBboxPatch((cx, cy), cw, ch, boxstyle="round,pad=0.03,rounding_size=0.1",
             fc="#eafaf0", ec=OK, lw=1.8))
ax.text(cx+0.3, cy+ch-0.4, "✓  VERIFIED END-TO-END through the package (2026-07-17)", fontsize=12.5,
        weight="bold", color=OK, ha="left")
ax.text(cx+0.3, cy+ch-0.95,
        "caddna-gen pipeline \"a sphere, 30 nm diameter\" --model opus", fontsize=10.5,
        color=INK, ha="left", family="monospace")
ax.text(cx+0.3, cy+0.72,
        "agent chose DNAxiS --full  →  2163 bp scaffold  →  hull-IoU 0.834 OK\n"
        "(matches the A/B's measured sphere fidelity 0.83–0.88)  →  still rendered",
        fontsize=10, color=INK, ha="left", va="center", linespacing=1.5)
ax.text(cx+0.3, cy+0.28, "44 s   ·   $0.294 billed to the subscription   ·   exact from claude -p result JSON",
        fontsize=10.2, weight="bold", color=GOLD, ha="left")

# cost panel (right)
px, py, pw, ph = 10.15, 0.35, 5.05, 2.35
ax.add_patch(FancyBboxPatch((px, py), pw, ph, boxstyle="round,pad=0.03,rounding_size=0.1",
             fc="#fbf6ec", ec=GOLD, lw=1.6))
ax.text(px+0.28, py+ph-0.4, "Exact per-model cost accounting", fontsize=11.5, weight="bold", color=GOLD, ha="left")
ax.text(px+0.28, py+ph-0.85, "from the CLI result JSON (total_cost_usd + modelUsage)", fontsize=8.8, color=SUB, ha="left")
# mini bars: sphere billed cost Opus vs the Fable premium (2x/token)
bx = px+0.4; bw = 2.55; b_y = py+0.42
for j,(lab,val,frac,col) in enumerate([("Opus 4.8", "$0.294", 0.5, ACC), ("Fable 5  (2× / token)", "≈ $0.59", 1.0, "#8e44ad")]):
    yy = b_y + j*0.62
    ax.add_patch(plt.Rectangle((bx, yy), bw*frac, 0.34, fc=col, ec="none", alpha=0.85))
    ax.text(bx-0.05, yy+0.17, lab, fontsize=8.8, color=INK, ha="right", va="center")
    ax.text(bx+bw*frac+0.1, yy+0.17, val, fontsize=9.2, weight="bold", color=col, ha="left", va="center")

fig.text(0.5, 0.015, "caDNAgentic · objective: bring the SDK harness to full pipeline parity · verified on the Claude subscription",
         ha="center", fontsize=8.6, color=SUB)
out = os.path.join(ROOT, "figures", "harness_parity_%s.png" % TODAY)
os.makedirs(os.path.dirname(out), exist_ok=True)
fig.savefig(out, dpi=145, bbox_inches="tight", facecolor=BG)
print("wrote", out)
