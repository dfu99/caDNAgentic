#!/usr/bin/env python3
"""Three-way scorecard: Opus vs Fable vs Sonnet on the 88-shape benchmark (from disk).

Reads experiments/ab_test_fidelity/score_3way.json (identical from-disk verdict logic as the 2-way
score_176.json, produced by AB_MODELS=opus,fable,sonnet scripts/score_176.py). Shows the genuine
three-way tradeoff (robustness vs size-discipline vs shape fidelity) and where all three diverge.
Writes figures/ab_3way_scorecard_<date>.png.
"""
import os, json, datetime, collections
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TODAY = datetime.date.today().isoformat()
COL = {"opus": "#2563eb", "fable": "#d97706", "sonnet": "#0d9488"}
LBL = {"opus": "Opus-4.8", "fable": "Fable-5", "sonnet": "Sonnet-5"}
PASS_C, SIZE_C, NB_C = "#16a34a", "#f59e0b", "#d1d5db"
INK, MUTE = "#1f2937", "#6b7280"

d = json.load(open(os.path.join(ROOT, "experiments", "ab_test_fidelity", "score_3way.json")))
res = d["results"]; models = d["models"]; N = len(res)

agg, miou, nbuilt = {}, {}, {}
for m in models:
    v = collections.Counter(res[s][m].get("struct_verdict") for s in res if res[s].get(m, {}).get("exists"))
    agg[m] = v
    nbuilt[m] = sum(1 for s in res if res[s].get(m, {}).get("exists"))
    ious = [res[s][m].get("iou") for s in res if res[s].get(m, {}).get("iou") is not None]
    miou[m] = (sum(ious) / len(ious), len(ious)) if ious else (0, 0)
nonbuild = {m: [s for s in res if not res[s].get(m, {}).get("exists")] for m in models}

# 3-way scaffold spread
spread = []
for s, e in res.items():
    nts = {m: e[m].get("n_nt") for m in models if e.get(m, {}).get("n_nt")}
    if len(nts) == len(models):
        spread.append((max(nts.values()) / max(min(nts.values()), 1), s, e["category"], nts))
spread.sort(reverse=True)
top = spread[:7]

fig = plt.figure(figsize=(14.5, 8.6), dpi=140, facecolor="white")
gs = fig.add_gridspec(2, 2, width_ratios=[1.25, 1], height_ratios=[1, 1.15],
                      hspace=0.42, wspace=0.26, left=0.10, right=0.975, top=0.85, bottom=0.075)
fig.suptitle("Three-way scorecard  —  Opus vs Fable vs Sonnet  (88 shapes, scored from disk, %s)" % TODAY,
             fontsize=15.5, fontweight="bold", x=0.5, y=0.96, color=INK)
fig.text(0.5, 0.90, "A genuine tradeoff, no single winner: Opus builds everything but is least size-accurate; "
         "Sonnet is the most size-disciplined but misses 4 hard curved/chimera shapes; Fable sits between.",
         ha="center", fontsize=10, color=MUTE)

# ---- Panel A: verdict split per model (PASS / SIZE_OFF / not-built) of N ----
axA = fig.add_subplot(gs[0, 0])
yy = list(range(len(models)))[::-1]
for m, y in zip(models, yy):
    p = agg[m].get("PASS", 0); s_ = agg[m].get("SIZE_OFF", 0); nb = N - nbuilt[m]
    axA.barh(y, p, color=PASS_C, edgecolor="white")
    axA.barh(y, s_, left=p, color=SIZE_C, edgecolor="white")
    if nb:
        axA.barh(y, nb, left=p + s_, color=NB_C, edgecolor="white")
    axA.text(p / 2, y, "%d" % p, va="center", ha="center", color="white", fontweight="bold", fontsize=11)
    if s_: axA.text(p + s_ / 2, y, "%d" % s_, va="center", ha="center", color="white", fontsize=9.5)
    if nb: axA.text(p + s_ + nb / 2, y, "%d" % nb, va="center", ha="center", color=MUTE, fontsize=9)
axA.set_yticks(yy); axA.set_yticklabels([LBL[m] for m in models], fontsize=11)
axA.set_xlim(0, N); axA.set_title("A. Verdict of %d  —  green size-PASS / amber SIZE-OFF / grey not-built" % N,
                                   fontsize=11, fontweight="bold", loc="left")
for sp in ("top", "right"): axA.spines[sp].set_visible(False)
axA.text(0, -1.35, "Builds-a-design: Opus 88, Fable 88, Sonnet 84.   Size-accurate: Fable & Sonnet tie 81, Opus 78.",
         fontsize=8.6, color=MUTE)

# ---- Panel B: mean SoR shape fidelity ----
axB = fig.add_subplot(gs[0, 1])
xs = np.arange(len(models))
axB.bar(xs, [miou[m][0] for m in models], color=[COL[m] for m in models], width=0.6)
for x, m in zip(xs, models):
    axB.text(x, miou[m][0] + 0.01, "%.3f" % miou[m][0], ha="center", fontsize=10, fontweight="bold", color=INK)
axB.axhline(0.72, color="#16a34a", ls="--", lw=1, alpha=0.7)
axB.text(len(models) - 0.5, 0.73, "hull gate 0.72", fontsize=8, color="#16a34a", ha="right")
axB.set_xticks(xs); axB.set_xticklabels([LBL[m] for m in models], fontsize=10)
axB.set_ylim(0, 0.9); axB.set_ylabel("mean hull-IoU", fontsize=9.5)
axB.set_title("B. Curved-shape fidelity (SoR, n≈22-25)", fontsize=11, fontweight="bold", loc="left")
for sp in ("top", "right"): axB.spines[sp].set_visible(False)

# ---- Panel C: 3-way scaffold divergence ----
axC = fig.add_subplot(gs[1, :])
labels = [s for _, s, _, _ in top]
y = np.arange(len(labels)); h = 0.26
for i, m in enumerate(models):
    axC.barh(y + (1 - i) * h, [nd[m] for _, _, _, nd in top], h, color=COL[m], label=LBL[m])
for j, (r, s, c, nd) in enumerate(top):
    rr = "%.0f×" % r if r >= 10 else "%.1f×" % r
    axC.text(max(nd.values()) * 1.01, y[j], "  %s spread" % rr, va="center", fontsize=8.5, color=INK)
axC.set_yticks(y); axC.set_yticklabels(labels, fontsize=9)
axC.invert_yaxis()
axC.set_xlabel("scaffold length (nt) — same prompt, three very different builds", fontsize=9.5)
axC.set_title("C. Where all three diverge most (top by max/min scaffold ratio)", fontsize=11, fontweight="bold", loc="left")
axC.legend(fontsize=9, loc="lower right", frameon=False)
axC.set_xlim(0, max(max(nd.values()) for _, _, _, nd in top) * 1.16)
for sp in ("top", "right"): axC.spines[sp].set_visible(False)
axC.text(0.0, -0.22, "Sonnet's 4 non-builds (hard curved/chimera routing): " + ", ".join(nonbuild["sonnet"]),
         transform=axC.transAxes, fontsize=8.4, color=MUTE)

out = os.path.join(ROOT, "figures", "ab_3way_scorecard_%s.png" % TODAY)
os.makedirs(os.path.dirname(out), exist_ok=True)
fig.savefig(out, dpi=140, facecolor="white", bbox_inches="tight")
print("wrote", out)
for m in models:
    print(f"  {m}: built {nbuilt[m]}/{N}, PASS {agg[m].get('PASS',0)}, SIZE_OFF {agg[m].get('SIZE_OFF',0)}, meanIoU {miou[m][0]:.3f}")
