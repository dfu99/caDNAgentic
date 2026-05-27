#!/usr/bin/env python3
"""render_explore_status.py — status snapshot of the autonomous chimera explorer.

Two panels:
  (left)  the R_eff "ladder" of registered components and which (lower, upper)
          splice pairs fall inside the matching window, colour-coded by whether
          the widened threshold newly enables them or they were already in range.
  (right) the flagship MD-validation verdict (R12_cube) read live from its
          disassoc.json, plus the two fixes applied this session.

Component radii are the measured inner-ring R_eff (nm) from
`explore_runpod_cron.py --pick-only` on 2026-05-27.
"""
import json
from itertools import combinations
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch

EXP = Path(__file__).resolve().parent
REPO = EXP.parent.parent
FIG = REPO / "figures" / "explore_status_2026-05-27.png"

# measured inner-ring R_eff (nm), 2026-05-27 --pick-only
COMPS = {
    "j34_cap": 4.76,
    "hemi_R15": 11.92,
    "hemi_R18": 14.78,
    "hemi": 16.65,
    "hemi_R22": 17.60,
    "hemi_R25": 20.43,
}
OLD_THRESH, NEW_THRESH = 2.0, 3.0

# flagship verdict (live)
flag = json.load(open(EXP / "iterations/chimera_R12_cube_v12_v16_v17/md_pi/disassoc.json"))
f_off, f_of = flag["final"]["disassociated"], flag["final"]["of"]
f_frac, f_verdict = flag["final"]["frac"], flag.get("verdict", "MARGINAL")
f_t = flag["final"]["t"]

fig, (axL, axR) = plt.subplots(1, 2, figsize=(13, 6.2), gridspec_kw={"width_ratios": [1.35, 1]})

# ---- LEFT: R_eff ladder + matched pairs ----
names = sorted(COMPS, key=lambda k: COMPS[k])
ys = {n: COMPS[n] for n in names}
xN = 0.0
for n in names:
    c = "#b0b0b0" if n == "j34_cap" else "#1f4e79"
    axL.scatter([xN], [ys[n]], s=90, color=c, zorder=5)
    axL.text(xN + 0.04, ys[n], f"  {n}  ({ys[n]:.1f} nm)", va="center", fontsize=10,
             color=c, fontweight="bold" if n != "j34_cap" else "normal")

# pair arcs, offset to the left of the points
legend_seen = set()
for a, b in combinations(names, 2):
    dr = abs(ys[a] - ys[b])
    if dr > NEW_THRESH:
        continue
    if "j34" in (a + b):  # J34 never matches a hemisphere
        continue
    newly = dr > OLD_THRESH
    col = "#2e8b57" if not newly else "#1f77b4"
    lbl = ("already in window (<=2.0 nm)" if not newly
           else "newly enabled (2.0-3.0 nm)")
    mid = (ys[a] + ys[b]) / 2
    rad = 0.45 + 0.05 * dr
    arr = FancyArrowPatch((xN, ys[a]), (xN, ys[b]),
                          connectionstyle=f"arc3,rad=-{rad}",
                          arrowstyle="-", color=col, lw=2.2,
                          label=lbl if lbl not in legend_seen else None)
    axL.add_patch(arr)
    legend_seen.add(lbl)
    axL.text(xN - rad * 2.0 - 0.15, mid, f"{dr:.1f}", color=col, fontsize=9,
             ha="center", va="center", fontweight="bold")

axL.axhspan(0, 0, color="none")
axL.set_xlim(-2.6, 3.2)
axL.set_ylim(2, 23)
axL.set_ylabel("effective inner-ring radius  R_eff (nm)", fontsize=11)
axL.set_xticks([])
axL.set_title("Explorer search space: 5 hemispheres + 1 cap\n"
              "matched splice pairs after widening 2.0 -> 3.0 nm",
              fontsize=12, fontweight="bold")
axL.legend(loc="lower right", fontsize=9, frameon=True)
axL.text(-2.55, 5.2, "J34 cap (4.8 nm) is far below every hemisphere\n"
                     "-> equator splice geometrically rejected",
         fontsize=8.5, color="#777777", style="italic")
axL.grid(axis="y", alpha=0.25)

# ---- RIGHT: flagship verdict + fixes ----
axR.barh([0], [f_of], color="#e6e6e6", height=0.5, label="intact")
axR.barh([0], [f_off], color="#c0392b", height=0.5, label="disassociated")
axR.set_xlim(0, f_of)
axR.set_ylim(-1.4, 1.2)
axR.set_yticks([])
axR.set_xlabel("staples (of %d)" % f_of, fontsize=11)
axR.set_title("Flagship MD verdict: R12_cube_v12_v16_v17", fontsize=12, fontweight="bold")
axR.text(f_of / 2, 0, f"{f_off}/{f_of} shed = {f_frac:.0%}",
         ha="center", va="center", fontsize=12, fontweight="bold", color="#7b1010")
axR.text(f_of / 2, 0.62, f"{f_verdict}  (DNA2 MD @300K, t={f_t/1000:.0f}k)",
         ha="center", fontsize=11, color="#c0392b", fontweight="bold")
axR.legend(loc="lower center", ncol=2, fontsize=9, frameon=False, bbox_to_anchor=(0.5, -0.16))

fixes = ("Fixes applied this session:\n"
         "1. max_io = 100. added to RunPod input_min/input_relax\n"
         "   -> removes the oxDNA 1 GB I/O abort that killed\n"
         "      every exploration MD for ~2 days.\n"
         "2. Explorer error capture: full launcher log saved +\n"
         "   last 20 lines logged (was a single blind line).\n"
         "3. Match window 2.0 -> 3.0 nm, state cleared:\n"
         "   2 stuck pairs -> 5 untried pairs for the hourly cron.")
axR.text(0.0, -1.28, fixes, fontsize=8.6, va="bottom", family="monospace",
         bbox=dict(boxstyle="round", fc="#f3f7ff", ec="#1f4e79", alpha=0.9))

fig.suptitle("caDNAgentic chimera explorer — status 2026-05-27", fontsize=13, fontweight="bold")
fig.tight_layout(rect=(0, 0, 1, 0.96))
FIG.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(FIG, dpi=140)
print(f"wrote {FIG}")
