#!/usr/bin/env python3
"""Visualize the benchmark: shape CLASS x design STRATEGY matrix (primary vs alternative), plus the
No-Design fixes. Shows that a shape can be built several ways (e.g. an ellipsoid as a polyhedral mesh).
"""
import json, os, datetime
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODAY = datetime.date.today().isoformat()
corpus = json.load(open(os.path.join(ROOT, "benchmark", "corpus.json")))["shapes"]
STRAT = ["sor_dnaxis", "mesh_daedalus", "raster_oxdna", "chimera_splice"]
SLAB = ["SoR\n(DNAxiS)", "Mesh\n(DAEDALUS)", "Raster\n(oxDNA)", "Chimera\n(splice)"]

# collapse to class-level: for each class, which strategies are primary / alt across its shapes
classes = []
prim = {}; alt = {}
for c in corpus:
    cl = c["category"]
    if cl not in prim:
        classes.append(cl); prim[cl] = set(); alt[cl] = set()
    prim[cl].add(c["primary_strategy"])
    for a in c.get("alt_strategies", []):
        alt[cl].add(a)
# order classes: curved first, then flat/solid, then faceted, then composite
order = ["sphere", "ellipsoid", "tube", "curved_shell", "torus", "rectangle", "multilayer_sheet",
         "block", "cuboid", "helix_bundle", "featured", "polyhedron", "box", "letter", "organic", "chimera"]
classes = [c for c in order if c in prim] + [c for c in classes if c not in order]

fig, ax = plt.subplots(figsize=(8.2, 9.2))
nR, nC = len(classes), len(STRAT)
for i, cl in enumerate(classes):
    for j, s in enumerate(STRAT):
        y = nR - 1 - i
        if s in prim[cl]:
            ax.add_patch(Rectangle((j, y), 1, 1, facecolor="#2563eb", edgecolor="white", lw=2))
            ax.text(j + 0.5, y + 0.5, "primary", ha="center", va="center", color="white", fontsize=7.5, fontweight="bold")
        elif s in alt[cl]:
            ax.add_patch(Rectangle((j, y), 1, 1, facecolor="#bfdbfe", edgecolor="white", lw=2, hatch="///"))
            ax.text(j + 0.5, y + 0.5, "alt", ha="center", va="center", color="#1e3a8a", fontsize=7.5, style="italic")
        else:
            ax.add_patch(Rectangle((j, y), 1, 1, facecolor="#f1f5f9", edgecolor="white", lw=2))
ax.set_xlim(0, nC); ax.set_ylim(0, nR)
ax.set_xticks(np.arange(nC) + 0.5); ax.set_xticklabels(SLAB, fontsize=9)
ax.set_yticks(np.arange(nR) + 0.5); ax.set_yticklabels(classes[::-1], fontsize=9)
ax.xaxis.tick_top(); ax.tick_params(length=0)
for spine in ax.spines.values(): spine.set_visible(False)
ax.set_title("caDNAgentic benchmark — shape CLASS x design STRATEGY\n"
             "filled = primary, hatched = promptable alternative (e.g. ellipsoid as a polyhedral mesh)",
             fontsize=11, fontweight="bold", pad=28)
# annotate the No-Design fixes
fixes = [c["id"] for c in corpus if "fix" in c]
ax.text(0, -0.7, "No-Design fixes (switch to the alt strategy): " + ", ".join(fixes) +
        "\n89 shapes / 16 classes / 4 strategies  ·  " + TODAY,
        fontsize=8, color="#334155", transform=ax.transData)
fig.tight_layout()
out = os.path.join(ROOT, "figures", "benchmark_strategy_matrix_%s.png" % TODAY)
fig.savefig(out, dpi=140, bbox_inches="tight")
print("wrote", out)
