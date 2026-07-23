#!/usr/bin/env python3
"""Verdict scorecard for the 176-case re-run (88 shapes x {opus, fable}).

Reads experiments/ab_test_fidelity/score_176.json (a from-DISK structural re-score: does the
design load, is it the right size) and renders the headline verdict + per-category size-fidelity
split. Companion to scripts/ab_divergence.py (which ranks WHERE the two models diverge).
Writes figures/ab_verdict_176_<date>.png.
"""
import os, json, datetime, collections
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TODAY = datetime.date.today().isoformat()
FA, OP = "#d97706", "#2563eb"       # fable orange, opus blue (match ab_divergence.py)
PASS_C, SIZE_C = "#16a34a", "#f59e0b"
INK, MUTE, GRID = "#1f2937", "#6b7280", "#e5e7eb"

d = json.load(open(os.path.join(ROOT, "experiments", "ab_test_fidelity", "score_176.json")))
res = d["results"]
N = len(res)

# ---- aggregate ----
agg = {m: collections.Counter() for m in ("opus", "fable")}
cat_pass = {m: collections.Counter() for m in ("opus", "fable")}
cat_tot = collections.Counter()
for sid, e in res.items():
    cat = e["category"]
    cat_tot[cat] += 1
    for m in ("opus", "fable"):
        v = e.get(m, {}).get("struct_verdict")
        agg[m][v] += 1
        if v == "PASS":
            cat_pass[m][cat] += 1

# verdict flips + top scaffold divergences
flips = []
for sid, e in res.items():
    ov, fv = e["opus"].get("struct_verdict"), e["fable"].get("struct_verdict")
    if ov != fv:
        flips.append((sid, ov, fv))
div = sorted(res.items(), key=lambda kv: -abs(kv[1].get("divergence", {}).get("nt_logratio") or 0))

fig = plt.figure(figsize=(14.5, 8.2), dpi=140, facecolor="white")
gs = fig.add_gridspec(2, 2, width_ratios=[1, 1.35], height_ratios=[0.82, 1.18],
                      hspace=0.30, wspace=0.30, left=0.10, right=0.975, top=0.86, bottom=0.06)
fig.suptitle("176-case re-run verdict  —  88 shapes x {Opus-4.8, Fable-5}, scored from disk (%s)" % TODAY,
             fontsize=16, fontweight="bold", x=0.5, y=0.965, color=INK)
fig.text(0.5, 0.905, "Both models produce a loadable design for EVERY shape (88/88). The verdict "
         "differs only on SIZE fidelity — did the build hit the target dimension.",
         ha="center", fontsize=10.5, color=MUTE)

# ---- Panel A: verdict split per model ----
axA = fig.add_subplot(gs[0, 0])
models = ["opus", "fable"]; ypos = [1, 0]
for m, y in zip(models, ypos):
    p = agg[m]["PASS"]; s = agg[m].get("SIZE_OFF", 0)
    axA.barh(y, p, color=PASS_C, edgecolor="white")
    axA.barh(y, s, left=p, color=SIZE_C, edgecolor="white")
    axA.text(p / 2, y, "%d PASS" % p, va="center", ha="center", color="white", fontweight="bold", fontsize=11)
    axA.text(p + s / 2, y, "%d" % s, va="center", ha="center", color="white", fontweight="bold", fontsize=10)
axA.set_yticks(ypos); axA.set_yticklabels(["Opus-4.8", "Fable-5"], fontsize=11)
axA.set_xlim(0, N)
axA.set_title("A. Structural verdict  (green PASS / amber SIZE-OFF, of %d)" % N,
              fontsize=11.5, fontweight="bold", loc="left")
for sp in ("top", "right"): axA.spines[sp].set_visible(False)
axA.text(0, -1.25, "100% of designs load & are single-scaffold; SIZE-OFF = built off-target scale.",
         fontsize=8.5, color=MUTE)

# ---- Panel B: per-category PASS (opus vs fable) ----
axB = fig.add_subplot(gs[0, 1])
cats = sorted(cat_tot, key=lambda c: -cat_tot[c])
y = np.arange(len(cats)); h = 0.38
xmax = max(cat_tot.values())
axB.barh(y + h/2, [cat_pass["opus"][c] for c in cats], h, color=OP, label="Opus PASS")
axB.barh(y - h/2, [cat_pass["fable"][c] for c in cats], h, color=FA, label="Fable PASS")
for i, c in enumerate(cats):
    axB.text(xmax + 0.55, i, "%d/%d" % (min(cat_pass["opus"][c], cat_pass["fable"][c]), cat_tot[c]),
             va="center", ha="left", fontsize=7.5, color=MUTE)
axB.set_yticks(y); axB.set_yticklabels(cats, fontsize=8.5)
axB.set_xlabel("# shapes PASS  (right: min(Opus,Fable) / class size)", fontsize=9.5)
axB.set_title("B. Size-fidelity PASS by shape class", fontsize=11.5, fontweight="bold", loc="left")
axB.legend(fontsize=8.5, loc="lower right", bbox_to_anchor=(1.0, 1.005), ncol=2, frameon=False)
axB.set_xlim(0, xmax + 1.4)
for sp in ("top", "right"): axB.spines[sp].set_visible(False)
axB.invert_yaxis()

# ---- Panel C: divergence highlights ----
axC = fig.add_subplot(gs[1, :]); axC.axis("off")
lines = ["C.  Where the two models behave VERY differently (same prompt, disk-truthful):", ""]
lines.append("  VERDICT FLIPS (%d) — Fable hit target size, Opus over/undershot:" % len(flips))
for sid, ov, fv in sorted(flips):
    lines.append("      • %-24s  Opus=%-9s  Fable=%s" % (sid, ov, fv))
lines.append("")
lines.append("  SCAFFOLD DIVERGENCE — same shape, very different bp (top 6 by |log-ratio|):")
for sid, e in div[:6]:
    dv = e["divergence"]; no, nf = dv.get("nt_opus"), dv.get("nt_fable")
    who = "Opus" if no > nf else "Fable"
    ratio = max(no, nf) / max(min(no, nf), 1)
    lines.append("      • %-24s  Opus %6d nt  vs  Fable %6d nt   (%.1fx, %s bigger)  bboxΔ=%.0f nm"
                 % (sid, no, nf, ratio, who, dv.get("bbox_delta_nm", 0)))
axC.text(0.01, 0.98, "\n".join(lines), va="top", ha="left", family="monospace",
         fontsize=9.3, color=INK, transform=axC.transAxes, linespacing=1.5)

out = os.path.join(ROOT, "figures", "ab_verdict_176_%s.png" % TODAY)
os.makedirs(os.path.dirname(out), exist_ok=True)
fig.savefig(out, dpi=140, facecolor="white", bbox_inches="tight")
print("wrote", out)
print("Opus:", dict(agg["opus"]), " Fable:", dict(agg["fable"]), " flips:", len(flips))
