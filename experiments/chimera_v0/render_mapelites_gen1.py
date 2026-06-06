#!/usr/bin/env python3
"""render_mapelites_gen1.py — gen-1 summary: fitness ridge + coverage plateau.

Two panels that tell the gen-1 story:
  A) archive coverage map (filled vs empty behavior cells) — coverage stayed 43% because
     the exploit-only mutate() refines filled cells, it does not reach empty ones.
  B) fitness vs size for all 27 evaluated shapes, coloured by family, seed vs gen-1 marked —
     the gen-1 large prolate ellipsoids form the high-fitness ridge (they hold their design best).
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

EXP = Path(__file__).resolve().parent
REPO = EXP.parent.parent
FID = json.loads((EXP / "sor_fidelity.json").read_text())
ARC = json.loads((EXP / "mapelites_archive.json").read_text())

# the 16 seed shapes evaluated before this campaign; everything else is from today's gens
SEED16 = {"capsule_R10", "capsule_R14_a1p3", "capsule_R16_a1p5", "cone_R12_a1p5", "cone_R16_a2",
          "ellipsoid_prolate_R10_a2", "ellipsoid_prolate_R12_a1p4", "ellipsoid_prolate_R12_a3",
          "ellipsoid_prolate_R14_a1p6", "ellipsoid_prolate_R20_a1p5", "paraboloid_R12_a1p5",
          "paraboloid_R18_a1p5", "sphere_R12", "sphere_R18", "superquadric_R12_n4", "superquadric_R12_n8"}

RG_EDGES = [8, 9.5, 11, 12.5, 14, 15.5, 18]
K2_EDGES = [0.0, 0.04, 0.08, 0.12, 0.16, 0.25]

FAM_COLOR = {"ellipsoid_prolate": "#d7191c", "sphere": "#2c7fb8", "capsule": "#fdae61",
             "cone": "#7b3294", "paraboloid": "#1a9641", "superquadric": "#404040"}


def family(label):
    for f in FAM_COLOR:
        if label.startswith(f):
            return f
    return "other"


fig, (axA, axB) = plt.subplots(1, 2, figsize=(15, 6.2))
fig.suptitle("MAP-Elites gen-1: deterministic loop ran 10 MD jobs autonomously (0 LLM in the inner loop)\n"
             "+10 shapes, all STABLE 0% shed — archive coverage grew 43% → 57% (13 → 17 cells) in one generation",
             fontsize=12.5, fontweight="bold")

# --- Panel A: coverage map ---
nx, ny = len(RG_EDGES) - 1, len(K2_EDGES) - 1
grid = np.full((ny, nx), np.nan)
for e in ARC.values():
    cx, cy = e["cell"]
    grid[cy, cx] = e["fitness"]
im = axA.imshow(grid, origin="lower", aspect="auto", cmap="viridis", vmin=0.15, vmax=0.7)
for e in ARC.values():
    cx, cy = e["cell"]
    axA.text(cx, cy, e["label"].replace("ellipsoid_prolate", "ellip").replace("superquadric", "sq"),
             ha="center", va="center", fontsize=6.2, color="white")
for yy in range(ny):
    for xx in range(nx):
        if np.isnan(grid[yy, xx]):
            axA.text(xx, yy, "·", ha="center", va="center", fontsize=14, color="#cccccc")
axA.set_xticks(range(nx)); axA.set_xticklabels([f"{RG_EDGES[i]:.0f}-{RG_EDGES[i+1]:.0f}" for i in range(nx)])
axA.set_yticks(range(ny)); axA.set_yticklabels([f"{K2_EDGES[i]:.2f}-{K2_EDGES[i+1]:.2f}" for i in range(ny)])
axA.set_xlabel("size  Rg₀ (nm)"); axA.set_ylabel("shape anisotropy  κ²₀")
axA.set_title(f"A. Archive coverage: {len(ARC)}/{nx*ny} cells ({100*len(ARC)/(nx*ny):.0f}%, was 43%)\n"
              "empty cells (·) = the remaining diversity frontier for gen-2", fontsize=10)
fig.colorbar(im, ax=axA, label="fitness = 1 − RMSD/Rg₀")

# --- Panel B: fitness vs size, by family ---
for fam, col in FAM_COLOR.items():
    xs_s, ys_s, xs_g, ys_g = [], [], [], []
    for lab, v in FID.items():
        if family(lab) != fam:
            continue
        fit = 1.0 - v["rmsd_final_frac"]
        if lab in SEED16:
            xs_s.append(v["rg0"]); ys_s.append(fit)
        else:
            xs_g.append(v["rg0"]); ys_g.append(fit)
    if xs_s:
        axB.scatter(xs_s, ys_s, c=col, marker="o", s=55, edgecolors="k", linewidths=0.4, label=f"{fam} (seed)")
    if xs_g:
        axB.scatter(xs_g, ys_g, c=col, marker="*", s=160, edgecolors="k", linewidths=0.5, label=f"{fam} (gen-1)")
axB.set_xlabel("size  Rg₀ (nm)"); axB.set_ylabel("fitness = 1 − RMSD/Rg₀  (higher = holds design)")
axB.set_title("B. Fitness vs size — gen-1 large prolate ellipsoids (★)\nform the high-fitness ridge", fontsize=10)
axB.grid(alpha=0.3)
axB.legend(fontsize=6.5, ncol=2, loc="lower right")

plt.tight_layout(rect=(0, 0, 1, 0.93))
out = REPO / "figures" / "mapelites_gen1_summary.png"
out.parent.mkdir(parents=True, exist_ok=True)
plt.savefig(out, dpi=130)
print(f"wrote {out}  ({len(FID)} shapes, archive {len(ARC)} cells)")
