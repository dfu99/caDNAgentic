#!/usr/bin/env python3
"""Line-by-line Fable-vs-Opus comparison for every A/B shape.

Reads experiments/ab_test/ab_scores.json (scored from the actual oxDNA files by
ab_score.py) and emits, one row per shape:
  1) a dumbbell "comparison graphic" (structural /100 + craft-combined /120 panels),
  2) a color-coded table PNG (winner highlighted per row),
  3) a thorough CSV with every sub-score.

Sorted by craft-combined delta (Opus-Fable): Fable's shapes at top, Opus's at bottom,
ties in the middle -> the curved-specialist / scale-generalist split reads straight off
the page. Reproducible: python scripts/ab_per_shape_compare.py
"""
import json, csv, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "experiments", "ab_test", "ab_scores.json")
if not os.path.exists(SRC):   # committed snapshot fallback (WD_BLACK symlink may be offline)
    SRC = os.path.join(ROOT, "data", "ab_test", "ab_scores.json")
FIGDIR = os.path.join(ROOT, "figures"); os.makedirs(FIGDIR, exist_ok=True)

FAB = "#E69F00"   # Fable  — orange (Okabe-Ito, colorblind-safe)
OPU = "#0072B2"   # Opus   — blue
WINF = "#fdebd0"; WINO = "#d6eaf8"; TIE = "#f2f2f2"   # row tints

D = json.load(open(SRC))
scores = D["scores"]
by = {}
for s in scores:
    by.setdefault(s["shape_id"], {})[s["model"]] = s

def fam(sid):
    s = sid.lower()
    for k in ("torus","tube","helix_bundle","bundle","hemispher","sphere","ellipsoid",
              "cone","paraboloid","capsule","vase","tetra","octa","icosa","cube","dodeca",
              "prism","block","sheet","rect","box","cross","heart","bunny","star","gear",
              "chimera","dome","cylinder","pyramid"):
        if k in s: return k
    return "other"

rows = []
for sid, mv in by.items():
    f, o = mv.get("fable"), mv.get("opus")
    r = {
        "shape": sid, "family": fam(sid),
        "n_nt": (f or o).get("n_nt"),
        "f_struct": (f or {}).get("total"), "o_struct": (o or {}).get("total"),
        "f_craft": (f or {}).get("combined"), "o_craft": (o or {}).get("combined"),
        "f_xk": (f or {}).get("xover_per_knt"), "o_xk": (o or {}).get("xover_per_knt"),
    }
    r["d_struct"] = (r["o_struct"] or 0) - (r["f_struct"] or 0)
    r["d_craft"] = (r["o_craft"] or 0) - (r["f_craft"] or 0)
    def win(df):
        return "Opus" if df > 0 else ("Fable" if df < 0 else "tie")
    r["win_struct"] = win(r["d_struct"]); r["win_craft"] = win(r["d_craft"])
    rows.append(r)

rows.sort(key=lambda r: (r["d_craft"], r["d_struct"], r["shape"]))
n = len(rows)

# ---- summary ----
def mean(k):
    v = [r[k] for r in rows if r[k] is not None]; return sum(v)/len(v) if v else 0
ms_f, ms_o = mean("f_struct"), mean("o_struct")
mc_f, mc_o = mean("f_craft"), mean("o_craft")
h2h_s = {"Fable":0,"Opus":0,"tie":0}; h2h_c = {"Fable":0,"Opus":0,"tie":0}
for r in rows: h2h_s[r["win_struct"]] += 1; h2h_c[r["win_craft"]] += 1

# ============ 1) DUMBBELL COMPARISON GRAPHIC ============
fig, axes = plt.subplots(1, 2, figsize=(13, max(9, n*0.19)), sharey=True)
y = np.arange(n)
for ax, (fk, ok, title, xmax) in zip(axes, [
        ("f_struct","o_struct","Structural score  (/100)",100),
        ("f_craft","o_craft","Craft-combined score  (/120)",120)]):
    for i, r in enumerate(rows):
        fx, ox = r[fk], r[ok]
        if fx is None or ox is None: continue
        ax.plot([fx,ox],[i,i], color="#c9c9c9", lw=1.4, zorder=1)
        ax.scatter(fx,i,color=FAB,s=26,zorder=3,edgecolor="white",linewidth=0.4)
        ax.scatter(ox,i,color=OPU,s=26,zorder=3,edgecolor="white",linewidth=0.4)
    ax.set_title(title, fontsize=11, weight="bold")
    ax.set_xlim(-4, xmax+4); ax.grid(axis="x", color="#eee", lw=0.6)
    ax.set_axisbelow(True); ax.tick_params(labelsize=7)
    for sp in ("top","right","left"): ax.spines[sp].set_visible(False)
axes[0].set_yticks(y); axes[0].set_yticklabels([r["shape"] for r in rows], fontsize=6)
axes[0].set_ylim(-1, n); axes[0].invert_yaxis()
fig.suptitle("Fable-5 vs Opus-4.8 — per-shape DNA-origami design comparison (all %d shapes)" % n,
             fontsize=13, weight="bold", y=0.997)
leg = [Patch(color=FAB,label="Fable-5   struct %.1f · craft %.1f   (H2H craft: %d)" % (ms_f,mc_f,h2h_c["Fable"])),
       Patch(color=OPU,label="Opus-4.8  struct %.1f · craft %.1f   (H2H craft: %d)" % (ms_o,mc_o,h2h_c["Opus"]))]
fig.legend(handles=leg, loc="lower center", ncol=2, fontsize=9, frameon=False, bbox_to_anchor=(0.5,-0.004))
fig.text(0.5,0.978,"sorted by craft margin: Fable-favored shapes on top → Opus-favored below  (ties: %d)"%h2h_c["tie"],
         ha="center",fontsize=8,color="#555")
fig.tight_layout(rect=[0,0.012,1,0.972])
p1 = os.path.join(FIGDIR,"ab_per_shape_dumbbell_2026-07-06.png")
fig.savefig(p1, dpi=145, bbox_inches="tight"); plt.close(fig)
print("wrote", p1)

# ============ 2) COLOR-CODED TABLE PNG ============
cols = ["shape","nt","F str","O str","win","F craft","O craft","win","Δcraft"]
cw   = [0.30,0.09,0.075,0.075,0.075,0.085,0.085,0.075,0.085]
figt, axt = plt.subplots(figsize=(11.5, max(9, n*0.235)+1.1)); axt.axis("off")
tbl = axt.table(cellText=[[
        r["shape"], r["n_nt"],
        r["f_struct"], r["o_struct"], r["win_struct"][0] if r["win_struct"]!="tie" else "=",
        r["f_craft"], r["o_craft"], r["win_craft"][0] if r["win_craft"]!="tie" else "=",
        ("+%d"%r["d_craft"] if r["d_craft"]>0 else str(r["d_craft"]))
    ] for r in rows], colLabels=cols, colWidths=cw, cellLoc="center", bbox=[0,0,1,1])
tbl.auto_set_font_size(False); tbl.set_fontsize(6.5)
for (ri,ci),cell in tbl._cells.items():
    cell.set_edgecolor("#dddddd"); cell.set_linewidth(0.4)
    if ri==0:
        cell.set_facecolor("#34495e"); cell.get_text().set_color("white"); cell.get_text().set_weight("bold"); continue
    r = rows[ri-1]
    tint = WINO if r["win_craft"]=="Opus" else (WINF if r["win_craft"]=="Fable" else TIE)
    cell.set_facecolor(tint)
    if ci==0: cell.get_text().set_ha("left"); cell.get_text().set_fontsize(6)
    if ci in (4,7):  # winner columns
        w = r["win_struct"] if ci==4 else r["win_craft"]
        cell.get_text().set_color(OPU if w=="Opus" else (FAB if w=="Fable" else "#888"))
        cell.get_text().set_weight("bold")
figt.suptitle("Fable-5 vs Opus-4.8 — thorough per-shape table (%d shapes)\n"
              "structural /100 · craft-combined /120   ·   means: Fable %.1f/%.1f · Opus %.1f/%.1f   "
              "·   craft head-to-head: Fable %d – %d Opus (%d ties)   ·   rows sorted by craft margin (Δ = Opus − Fable)"
              % (n, ms_f,mc_f, ms_o,mc_o, h2h_c["Fable"],h2h_c["Opus"],h2h_c["tie"]),
              fontsize=9.5, weight="bold")
figt.subplots_adjust(left=0.008, right=0.992, top=0.945, bottom=0.006)
p2 = os.path.join(FIGDIR,"ab_per_shape_table_2026-07-06.png")
figt.savefig(p2, dpi=150); plt.close(figt)
print("wrote", p2)

# ============ 3) THOROUGH CSV ============
p3 = os.path.join(ROOT,"experiments","ab_test","ab_per_shape_compare.csv")
with open(p3,"w",newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["shape","family","n_nt","fable_structural_100","opus_structural_100","structural_winner",
                "fable_craft_120","opus_craft_120","craft_winner","craft_delta_opus_minus_fable",
                "fable_xover_per_knt","opus_xover_per_knt"])
    for r in rows:
        w.writerow([r["shape"],r["family"],r["n_nt"],r["f_struct"],r["o_struct"],r["win_struct"],
                    r["f_craft"],r["o_craft"],r["win_craft"],r["d_craft"],r["f_xk"],r["o_xk"]])
print("wrote", p3)
print("\nSUMMARY: n=%d | structural mean F %.1f / O %.1f | craft mean F %.1f / O %.1f" % (n,ms_f,ms_o,mc_f,mc_o))
print("H2H structural: Fable %d / Opus %d / tie %d" % (h2h_s["Fable"],h2h_s["Opus"],h2h_s["tie"]))
print("H2H craft:      Fable %d / Opus %d / tie %d" % (h2h_c["Fable"],h2h_c["Opus"],h2h_c["tie"]))
