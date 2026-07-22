#!/usr/bin/env python3
"""Reproducibility contract figure: one clone -> the same pipeline runs for any user, with the
CPU / local-GPU / remote-GPU build choice. Documents the distribution work (setup.sh + smoke test).
Writes figures/repro_flow_<date>.png."""
import os, datetime
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TODAY = datetime.date.today().isoformat()
INK, MUTE, BLUE, GREEN, VIO = "#1f2937", "#6b7280", "#2563eb", "#16a34a", "#7c3aed"

fig = plt.figure(figsize=(13.5, 6.6), dpi=140, facecolor="white")
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 100); ax.set_ylim(0, 100); ax.axis("off")

fig.text(0.5, 0.94, "caDNAgentic — one clone, the same pipeline runs for anyone",
         ha="center", fontsize=17, fontweight="bold", color=INK)
fig.text(0.5, 0.885, "Reproducibility is of the PIPELINE, not the coordinates (LLM + emitter tolerance make structures vary — that's expected).",
         ha="center", fontsize=10.5, color=MUTE)

def box(x, y, w, h, title, lines, color):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.6,rounding_size=2",
                                fc="white", ec=color, lw=2.2))
    ax.text(x + w/2, y + h - 5, title, ha="center", va="top", fontsize=11.5, fontweight="bold", color=color)
    ax.text(x + w/2, y + h - 13, "\n".join(lines), ha="center", va="top", fontsize=8.8, color=INK, linespacing=1.5)

def arrow(x0, x1, y):
    ax.add_patch(FancyArrowPatch((x0, y), (x1, y), arrowstyle="-|>", mutation_scale=20, lw=2, color=MUTE))

Y = 46
box(2, Y, 15, 30, "git clone", ["", "the repo", "(code + benchmark", "+ setup.sh)"], MUTE)
arrow(17.5, 21, Y + 15)
box(21, Y, 30, 30, "bash setup.sh", [
    "1  clone 8 pinned tools",
    "2  BUILD oxDNA (cpu/gpu)",
    "3  conda env + pip install",
    "4  wire Claude + Ollama",
    "5  run smoke test"], BLUE)
arrow(51.5, 55, Y + 15)
box(55, Y, 22, 30, "smoke_test.sh", [
    "resolve -> emitter ->",
    "oxDNA design -> loader",
    "-> compiled binary",
    "-> routing tools", "", "5 / 5  PASS"], GREEN)
arrow(77.5, 81, Y + 15)
box(81, Y, 17, 30, "run a design", ["", "caddna-gen", "pipeline \"...\"", "", "same pipeline,", "valid structure"], INK)

# GPU-mode strip
gy = 12
ax.text(50, gy + 22, "GPU selection  (CADDNA_GPU= / --gpu):  local GPU is a build choice, remote GPU is a run target",
        ha="center", fontsize=10.5, fontweight="bold", color=VIO)
modes = [("cpu  (default)", "CPU-only oxDNA — portable", MUTE),
         ("local | cuda", "CUDA build vs local NVIDIA GPU\n(auto-arch; verified on RTX 3060)", GREEN),
         ("remote", "CPU local + heavy MD on a\nRunPod GPU pod", BLUE)]
for i, (m, d, c) in enumerate(modes):
    x = 8 + i * 30
    ax.add_patch(FancyBboxPatch((x, gy), 26, 15, boxstyle="round,pad=0.5,rounding_size=1.5",
                                fc="white", ec=c, lw=1.6))
    ax.text(x + 13, gy + 11.5, m, ha="center", fontsize=10, fontweight="bold", color=c)
    ax.text(x + 13, gy + 6.5, d, ha="center", va="center", fontsize=8.2, color=INK, linespacing=1.4)

out = os.path.join(ROOT, "figures", "repro_flow_%s.png" % TODAY)
os.makedirs(os.path.dirname(out), exist_ok=True)
fig.savefig(out, dpi=140, facecolor="white", bbox_inches="tight")
print("wrote", out)
