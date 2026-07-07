#!/usr/bin/env python3
"""Overview figure for the token-cost generation harness (caddna_harness).
Panel A: pipeline. Panel B: real cost-per-structure (from the CostMeter). Panel C: study cost projection."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import numpy as np
from caddna_harness import CostMeter, Usage

FIG = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "figures")
os.makedirs(FIG, exist_ok=True)

def cost_of(model, total, in_frac=0.75):
    m = CostMeter(model)
    m.add(Usage(input_tokens=int(total*in_frac), output_tokens=int(total*(1-in_frac))))
    return m.cost_usd

fig = plt.figure(figsize=(15, 6.6))
gs = fig.add_gridspec(1, 3, width_ratios=[1.35, 1.1, 1.0], wspace=0.28)
fig.suptitle("caddna_harness — measure the token cost of generating each DNA structure  ·  ship as installable software (prompt → design → oxDNA/PDB)",
             fontsize=12.5, weight="bold", y=0.99)

# ---- Panel A: pipeline ----
axA = fig.add_subplot(gs[0, 0]); axA.axis("off"); axA.set_xlim(0, 10); axA.set_ylim(0, 10)
axA.set_title("A · Pipeline (token cost metered end-to-end)", fontsize=10.5, weight="bold")
def box(x, y, w, h, t, c):
    axA.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.1", fc=c, ec="#333", lw=1.2))
    axA.text(x+w/2, y+h/2, t, ha="center", va="center", fontsize=8.2, weight="bold")
def arr(x1,y1,x2,y2):
    axA.add_patch(FancyArrowPatch((x1,y1),(x2,y2), arrowstyle="-|>", mutation_scale=13, color="#444", lw=1.3))
box(0.3, 8.2, 9.4, 1.3, "natural-language prompt   e.g. \"Make a sphere, 40 nm diameter\"", "#eef3fb")
box(1.4, 5.9, 7.2, 1.5, "AGENT (Anthropic tool-use loop)\nCostMeter accumulates every response.usage", "#fde8cf")
box(0.3, 3.6, 4.4, 1.3, "emitters (verified)\nDNAxiS · pyDAEDALUS · bend", "#e7f4e9")
box(5.3, 3.6, 4.4, 1.3, "measured:\nscaffold-nt · tokens · $", "#f6e6f4")
box(0.3, 1.2, 9.4, 1.3, "design (oxDNA .top/.oxdna)  →  export: oxDNA · PDB · [cadnano n/a for curved]", "#e7f4e9")
for (x1,y1,x2,y2) in [(5,8.2,5,7.4),(4,5.9,2.5,4.9),(6,5.9,7.5,4.9),(2.5,3.6,3,2.5),(7.5,3.6,7,2.5)]:
    arr(x1,y1,x2,y2)
axA.text(5, 0.5, "backend='local' (no-LLM) mirrors this for testing at $0", ha="center", fontsize=7.3, style="italic", color="#666")

# ---- Panel B: cost per structure ----
axB = fig.add_subplot(gs[0, 1])
models = ["claude-haiku-4-5", "claude-sonnet-5", "claude-opus-4-8", "claude-fable-5"]
labels = ["Haiku 4.5", "Sonnet 5", "Opus 4.8", "Fable 5"]
regimes = [("param-pick\n~2k tok", 2000), ("mid\n~20k tok", 20000), ("code-agent\n~80k tok", 80000)]
data = np.array([[cost_of(m, tok) for _, tok in regimes] for m in models])
im = axB.imshow(data, cmap="YlOrRd", aspect="auto")
axB.set_xticks(range(len(regimes))); axB.set_xticklabels([r[0] for r in regimes], fontsize=8)
axB.set_yticks(range(len(models))); axB.set_yticklabels(labels, fontsize=9)
for i in range(len(models)):
    for j in range(len(regimes)):
        axB.text(j, i, "$%.3f" % data[i, j], ha="center", va="center", fontsize=8.5,
                 color="black" if data[i, j] < data.max()*0.6 else "white", weight="bold")
axB.set_title("B · Cost per structure (real CostMeter)\n75% input / 25% output", fontsize=10.5, weight="bold")

# ---- Panel C: study projection ----
axC = fig.add_subplot(gs[0, 2])
axC.set_title("C · Study cost: 10–20 shapes ×\n(5 repeat + 5 permute) ≈ 150 gens", fontsize=10.5, weight="bold")
gens = 150
regime_names = ["param-pick\nharness", "full code\nagent"]
tok_each = [2000, 80000]
opus = [cost_of("claude-opus-4-8", t)*gens for t in tok_each]
fable = [cost_of("claude-fable-5", t)*gens for t in tok_each]
x = np.arange(2); w = 0.36
axC.bar(x-w/2, opus, w, label="Opus 4.8", color="#0072B2")
axC.bar(x+w/2, fable, w, label="Fable 5", color="#E69F00")
for i,(o,f) in enumerate(zip(opus,fable)):
    axC.text(i-w/2, o, "$%.0f"%o if o>=1 else "$%.1f"%o, ha="center", va="bottom", fontsize=8.5, weight="bold")
    axC.text(i+w/2, f, "$%.0f"%f if f>=1 else "$%.1f"%f, ha="center", va="bottom", fontsize=8.5, weight="bold")
axC.set_xticks(x); axC.set_xticklabels(regime_names, fontsize=8.5)
axC.set_ylabel("study cost (USD, API tokens)", fontsize=9)
axC.legend(fontsize=8, frameon=False); axC.set_ylim(0, max(fable)*1.18)
for sp in ("top","right"): axC.spines[sp].set_visible(False)
axC.text(0.5, -0.22, "small $ — the real cost is agent wall-time.\nNeeds an API key (or a metered workflow) + go.",
         transform=axC.transAxes, ha="center", fontsize=7.6, style="italic", color="#666")

fig.tight_layout(rect=[0, 0.02, 1, 0.96])
out = os.path.join(FIG, "harness_overview_2026-07-07.png")
fig.savefig(out, dpi=145, bbox_inches="tight"); print("wrote", out)
