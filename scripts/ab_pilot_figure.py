#!/usr/bin/env python3
"""Compose the pilot A/B trifecta comparison figure (Fable vs Opus, 4 shapes)."""
import os, json, glob
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.image as mpimg

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
AB = os.path.join(ROOT, "experiments", "ab_test")
sc = json.load(open(os.path.join(AB, "ab_scores.json")))
S = {(r["model"], r["shape_id"]): r for r in sc["scores"]}
SHAPES = ["rect_30x40", "poly_octahedron", "sor_cone", "sphere_400bp"]
NICE = {"rect_30x40": "30×40 nm rectangle", "poly_octahedron": "octahedron ~40 nm",
        "sor_cone": "cone ~50 nm tall", "sphere_400bp": "sphere ~400 bp"}

def img(model, shp, kind):
    d = os.path.join(AB, model, shp)
    if kind == "sch":
        for c in ["schematic.png"] + sorted(glob.glob(os.path.join(d, "schematic*.png"))):
            p = c if os.path.isabs(c) else os.path.join(d, c)
            if os.path.exists(p): return p
    else:
        p = os.path.join(d, "_relaxed_render.png")
        if os.path.exists(p): return p
    return None

fig, axes = plt.subplots(4, 4, figsize=(15, 15))
cols = [("fable", "sch"), ("fable", "md"), ("opus", "sch"), ("opus", "md")]
colhdr = ["FABLE 5\nschematic", "FABLE 5\nrelaxed (MD)", "OPUS 4.8\nschematic", "OPUS 4.8\nrelaxed (MD)"]
for j, (m, k) in enumerate(cols):
    axes[0, j].set_title(colhdr[j], fontsize=13, fontweight="bold",
                         color=("#1f77b4" if m == "fable" else "#d62728"))
for i, shp in enumerate(SHAPES):
    for j, (m, k) in enumerate(cols):
        ax = axes[i, j]; ax.axis("off")
        p = img(m, shp, k)
        if p:
            try: ax.imshow(mpimg.imread(p))
            except Exception: ax.text(0.5, 0.5, "render err", ha="center")
        else:
            ax.text(0.5, 0.5, "—", ha="center", va="center", fontsize=20, color="grey")
    r = S.get(("fable", shp), {}); o = S.get(("opus", shp), {})
    axes[i, 0].text(-0.08, 0.5, NICE[shp], transform=axes[i, 0].transAxes, rotation=90,
                    ha="center", va="center", fontsize=12, fontweight="bold")
    # score strip under each model's pair
    axes[i, 0].text(1.02, -0.06, f"Fable  {r.get('total','?')}/100  (sch {r.get('schematic','?')} · des {r.get('design','?')} · md {r.get('md','?')})",
                    transform=axes[i, 0].transAxes, ha="center", va="top", fontsize=9, color="#1f77b4")
    axes[i, 2].text(1.02, -0.06, f"Opus  {o.get('total','?')}/100  (sch {o.get('schematic','?')} · des {o.get('design','?')} · md {o.get('md','?')})",
                    transform=axes[i, 2].transAxes, ha="center", va="top", fontsize=9, color="#d62728")

fig.suptitle(f"Fable 5  vs  Opus 4.8 — DNA-origami trifecta A/B (pilot, 4 shapes)\n"
             f"mean score:  Fable {sc['mean_fable']:.1f}   ·   Opus {sc['mean_opus']:.1f}   (of 100)   —  both produce valid designs; a dead heat",
             fontsize=15, fontweight="bold", y=0.98)
plt.tight_layout(rect=[0.02, 0.0, 1, 0.95])
out = os.path.join(ROOT, "figures", "ab_pilot_fable_vs_opus.png")
os.makedirs(os.path.dirname(out), exist_ok=True)
plt.savefig(out, dpi=110, bbox_inches="tight")
print("saved", out)
