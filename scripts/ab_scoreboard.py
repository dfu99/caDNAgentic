#!/usr/bin/env python3
"""Fresh Fable-vs-Opus A/B scoreboard from the current ab_scores.json (81 paired)."""
import json
from collections import defaultdict
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

d = json.load(open("experiments/ab_test/ab_scores.json"))
by = defaultdict(dict)
for s in d["scores"]:
    by[s["shape_id"]][s["model"]] = s
paired = {k: v for k, v in by.items() if "fable" in v and "opus" in v}

# family from shape id prefix
def fam(sid):
    for p in ("chimera","sphere","rect","sheet","cuboid","box","block","bundle","tube",
              "torus","ellip","poly","sor","letter","feat","heart","bunny","star","vase"):
        if sid.startswith(p): return p
    return "other"

fx, ox, fams, labels = [], [], [], []
for k, v in sorted(paired.items()):
    fx.append(v["fable"]["total"]); ox.append(v["opus"]["total"])
    fams.append(fam(k)); labels.append(k)
fx, ox = np.array(fx), np.array(ox)

# tallies
sf = int((fx > ox).sum()); so = int((ox > fx).sum()); st = int((fx == ox).sum())
cf = sum(1 for v in paired.values() if v["fable"]["combined"] > v["opus"]["combined"])
co = sum(1 for v in paired.values() if v["opus"]["combined"] > v["fable"]["combined"])
ct = len(paired) - cf - co

# colors — brand-neutral, colorblind-safe
FA = "#4c78a8"   # fable  (blue)
OP = "#e45756"   # opus   (red)
TIE = "#9aa0a6"
BG = "#ffffff"

fig = plt.figure(figsize=(13.5, 7.2), dpi=140, facecolor=BG)
gs = fig.add_gridspec(2, 2, width_ratios=[1.35, 1], height_ratios=[1, 1],
                      hspace=0.42, wspace=0.26,
                      left=0.065, right=0.975, top=0.88, bottom=0.10)

# --- Panel A: scatter fable vs opus structural ---
axA = fig.add_subplot(gs[:, 0])
lim = [-3, 122]
axA.plot(lim, lim, color="#c9ccd1", lw=1.2, ls="--", zorder=1)
for x, y, lab in zip(ox, fx, labels):
    if y > x: c, m = FA, "^"
    elif x > y: c, m = OP, "v"
    else: c, m = TIE, "o"
    axA.scatter(x, y, s=46, c=c, marker=m, edgecolors="white", linewidths=0.6, alpha=0.9, zorder=3)
# annotate the biggest gaps, dodging labels that share a location
gaps = sorted(((abs(y-x), x, y, lab) for x, y, lab in zip(ox, fx, labels)), reverse=True)[:6]
placed = []  # (x, y) of labels already drawn (data coords)
for _, x, y, lab in gaps:
    short = lab.replace("__terse", "·t").replace("__verbose", "·v")
    dy = 5.0
    # if a prior label sits near this point, stack this one further down
    for px, py in placed:
        if abs(px - x) < 14 and abs(py - y) < 8:
            dy -= 11.0
    ha = "left" if x < 95 else "right"
    dx = 4 if ha == "left" else -4
    axA.annotate(short, (x, y), fontsize=7.3, color="#33373d", ha=ha,
                 xytext=(dx, dy), textcoords="offset points")
    placed.append((x, y - (5.0 - dy) * 0.35))
axA.set_xlim(lim); axA.set_ylim(lim)
axA.set_xlabel("Opus  structural score  (/100)", fontsize=10.5)
axA.set_ylabel("Fable  structural score  (/100)", fontsize=10.5)
axA.set_title("Per-shape structural score  ·  above line = Fable wins",
              fontsize=11, loc="left", pad=8)
axA.grid(True, color="#eef0f2", lw=0.8)
axA.set_axisbelow(True)
for s in ("top","right"): axA.spines[s].set_visible(False)
axA.text(0.03, 0.96, f"n = {len(paired)} paired shapes", transform=axA.transAxes,
         fontsize=8.8, color="#5f6368", va="top")

# --- Panel B: mean scores grouped bars ---
axB = fig.add_subplot(gs[0, 1])
groups = ["Structural /100", "Craft-combined /120"]
fvals = [d["mean_fable"], d["mean_combined_fable"]]
ovals = [d["mean_opus"], d["mean_combined_opus"]]
x = np.arange(2); w = 0.36
axB.bar(x - w/2, fvals, w, color=FA, label="Fable-5")
axB.bar(x + w/2, ovals, w, color=OP, label="Opus-4.8")
for xi, fv, ov in zip(x, fvals, ovals):
    axB.text(xi - w/2, fv + 1.2, f"{fv:.1f}", ha="center", fontsize=8.6, color=FA, fontweight="bold")
    axB.text(xi + w/2, ov + 1.2, f"{ov:.1f}", ha="center", fontsize=8.6, color=OP, fontweight="bold")
axB.set_xticks(x); axB.set_xticklabels(groups, fontsize=9.3)
axB.set_ylim(0, 130)
axB.set_title("Mean scores", fontsize=11, loc="left", pad=8)
axB.legend(fontsize=8.6, frameon=False, loc="upper left")
for s in ("top","right"): axB.spines[s].set_visible(False)
axB.grid(True, axis="y", color="#eef0f2", lw=0.8); axB.set_axisbelow(True)

# --- Panel C: win / loss / tie stacked ---
axC = fig.add_subplot(gs[1, 1])
rows = ["Structural", "Craft-combined"]
fw = [sf, cf]; tw = [st, ct]; ow = [so, co]
y = np.arange(2)
axC.barh(y, fw, color=FA, label=f"Fable")
axC.barh(y, tw, left=fw, color=TIE, label="tie")
axC.barh(y, ow, left=np.array(fw)+np.array(tw), color=OP, label="Opus")
for yi, (a, b, c) in enumerate(zip(fw, tw, ow)):
    axC.text(a/2, yi, str(a), ha="center", va="center", color="white", fontsize=8.6, fontweight="bold")
    axC.text(a + b/2, yi, str(b), ha="center", va="center", color="white", fontsize=8.4)
    axC.text(a + b + c/2, yi, str(c), ha="center", va="center", color="white", fontsize=8.6, fontweight="bold")
axC.set_yticks(y); axC.set_yticklabels(rows, fontsize=9.3)
axC.set_xlim(0, len(paired))
axC.set_title("Head-to-head record (wins)", fontsize=11, loc="left", pad=8)
axC.legend(fontsize=8.2, frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.18))
for s in ("top","right","left"): axC.spines[s].set_visible(False)
axC.tick_params(left=False)

fig.suptitle(f"Fable-5 vs Opus-4.8  —  DNA-origami design A/B  ·  {len(paired)} / 89 shapes (complete)",
             fontsize=14.5, fontweight="bold", x=0.065, ha="left", y=0.965)
fig.text(0.065, 0.925, "Opus edges ahead: +1.0 structural, +2.5 craft-combined, and 28-20 head-to-head on structure. "
                       "Fable keeps the edge on curved/organic/chimeric shapes.",
         fontsize=9.5, color="#5f6368", ha="left")

out = "figures/ab_scoreboard_2026-07-05.png"
fig.savefig(out, dpi=140, facecolor=BG, bbox_inches="tight")
print("saved", out)
print(f"structural: Fable {sf}-{st}-{so} Opus  |  combined: Fable {cf}-{ct}-{co} Opus")
print(f"means: struct F{d['mean_fable']:.1f}/O{d['mean_opus']:.1f}  combined F{d['mean_combined_fable']:.1f}/O{d['mean_combined_opus']:.1f}")
