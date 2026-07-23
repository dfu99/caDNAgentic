#!/usr/bin/env python3
"""Fresh dashboard for the Autonomous MD-validation campaign. Tells the real story:
bulk validation is working (99.8% STABLE) but the completed set is dominated by
small auto_ polyhedra (smallest-first), which is WHY a curated heterogeneous batch
was launched. 4 panels: progress, verdicts, completed-size distribution, hetero batch.
"""
import os, sys, json, re, collections
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ITER = os.path.join(ROOT, "experiments", "chimera_v0", "iterations")
PROG = os.path.join(ROOT, "experiments", "chimera_v0", "md_notrun_progress.jsonl")
BACKLOG = 14204

meta = {}
for l in open(os.path.join(ROOT, "designs", "all_structures_manifest.jsonl")):
    l = l.strip()
    if not l:
        continue
    try:
        r = json.loads(l)
    except Exception:
        continue
    meta[r.get("name")] = r

done, ts = set(), []
for l in open(PROG):
    try:
        r = json.loads(l)
    except Exception:
        continue
    if r.get("status") in ("ok", "cached"):
        if r["name"] not in done:
            done.add(r["name"])
            if r.get("t"):
                ts.append(r["t"])
ts.sort()

verd = collections.Counter()
nts = []
for n in done:
    dj = os.path.join(ITER, n, "md_pi", "disassoc.json")
    if os.path.exists(dj):
        try:
            verd[json.load(open(dj)).get("verdict") or "?"] += 1
        except Exception:
            verd["?"] += 1
    nt = (meta.get(n) or {}).get("n_nt")
    if nt:
        nts.append(nt)

fig, ax = plt.subplots(2, 2, figsize=(13, 9))
fig.suptitle("Autonomous MD-validation campaign — %d / %d validated (%.1f%% of backlog)"
             % (len(done), BACKLOG, 100 * len(done) / BACKLOG),
             fontsize=15, fontweight="bold")

# 1) progress donut
a = ax[0, 0]
rem = BACKLOG - len(done)
a.pie([len(done), rem], labels=["done\n%d" % len(done), "remaining\n%d" % rem],
      colors=["#2e8b57", "#dfe6ee"], startangle=90,
      wedgeprops=dict(width=0.42, edgecolor="white"))
a.set_title("Backlog progress", fontweight="bold")

# 2) verdicts
a = ax[0, 1]
order = ["STABLE", "MARGINAL", "UNSTABLE", "?"]
cols = {"STABLE": "#2e8b57", "MARGINAL": "#e8a000", "UNSTABLE": "#c8321e", "?": "#888"}
ks = [k for k in order if verd.get(k)]
vs = [verd[k] for k in ks]
bars = a.bar(ks, vs, color=[cols[k] for k in ks])
tot = sum(vs) or 1
for b, v in zip(bars, vs):
    a.text(b.get_x() + b.get_width() / 2, v + max(vs) * 0.01,
           "%d  (%.1f%%)" % (v, 100 * v / tot),
           ha="center", va="bottom", fontsize=10)
a.set_title("MD verdicts — %.1f%% STABLE (real DNA2 shed)"
            % (100 * verd.get("STABLE", 0) / max(1, sum(verd.values()))),
            fontweight="bold", pad=12)
a.set_ylabel("designs")
a.set_ylim(0, max(vs) * 1.18)

# 3) completed-size distribution — the "small polyhedra" story
a = ax[1, 0]
a.hist(nts, bins=40, color="#5a7fb5", edgecolor="white")
a.axvline(sum(nts) / len(nts) if nts else 0, color="#c8321e", ls="--",
          label="mean %d nt" % (sum(nts) / len(nts) if nts else 0))
a.set_title("Completed-design size (smallest-first → mostly small)", fontweight="bold")
a.set_xlabel("n_nt"); a.set_ylabel("count"); a.legend()

# 4) verdicts by design class — single-shape backlog vs cross-technique splices
a = ax[1, 1]
import numpy as _np
cls = {"backlog\n(single-shape)": collections.Counter(),
       "cross-technique\nsplices": collections.Counter()}
for n in done:
    dj = os.path.join(ITER, n, "md_pi", "disassoc.json")
    if not os.path.exists(dj):
        continue
    try:
        vv = json.load(open(dj)).get("verdict")
    except Exception:
        continue
    k = "backlog\n(single-shape)" if n.startswith("auto_") else "cross-technique\nsplices"
    cls[k][vv] += 1
labels = list(cls.keys())
x = _np.arange(len(labels)); w = 0.25
for j, k in enumerate(["STABLE", "MARGINAL", "UNSTABLE"]):
    a.bar(x + (j - 1) * w, [cls[L].get(k, 0) for L in labels], w, color=cols[k], label=k)
a.set_xticks(x); a.set_xticklabels(labels, fontsize=9)
a.set_yscale("log"); a.set_ylabel("designs (log)")
a.set_title("Verdicts by design class — splices shed, backlog doesn't", fontweight="bold")
a.legend(fontsize=8)

plt.tight_layout(rect=[0, 0, 1, 0.96])
out = os.path.join(ROOT, "figures", "notrun_md_campaign_dashboard.png")
os.makedirs(os.path.dirname(out), exist_ok=True)
plt.savefig(out, dpi=110)
print("saved", out, "| done=%d verdicts=%s" % (len(done), dict(verd)))
