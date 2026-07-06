#!/usr/bin/env python3
"""Status figure for the 2026-07-06 campaign forensics/recovery objective.
Timeline of the two background campaigns' outages + the pod-utilization recovery."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(ROOT, "figures"); os.makedirs(FIG, exist_ok=True)

ALIVE="#2e8b57"; DEAD="#c0392b"; PAUSED="#e67e22"; FIX="#2c3e50"
fig, (axT, axB) = plt.subplots(2, 1, figsize=(11, 6.2), gridspec_kw={"height_ratios":[2.0,1.0]})

# ---- timeline (days, June 20 = 0 ... July 6 = 16) ----
# generative daemon: alive ... to Jun22(=2) then DEAD to Jul06(=16), then PAUSED
# validator:        alive ... to Jul04(=14) then DEAD to Jul06(=16), then RESTARTED(alive)
def bar(ax, y, segs):
    for x0,x1,c in segs: ax.barh(y,(x1-x0),left=x0,height=0.5,color=c,edgecolor="white")
bar(axT, 1, [(0,2,ALIVE),(2,16,DEAD)])       # generative daemon
bar(axT, 0, [(0,14,ALIVE),(14,16,DEAD)])     # validator
# markers
axT.scatter([2],[1],marker="v",s=90,color=FIX,zorder=5)
axT.text(2,1.42,"counter-crash\n(silent, 2 wks)",ha="center",fontsize=7.5,color=FIX)
axT.scatter([14],[0],marker="v",s=90,color=FIX,zorder=5)
axT.text(14,0.42,"session cycle\n(2 days)",ha="center",fontsize=7.5,color=FIX)
axT.scatter([16],[1],marker="s",s=70,color=PAUSED,zorder=5)
axT.text(16.2,1,"PAUSED\n(gen. bug flagged)",va="center",fontsize=7.5,color=PAUSED)
axT.scatter([16],[0],marker=">",s=90,color=ALIVE,zorder=5)
axT.text(16.2,0,"RESTARTED\n(verified)",va="center",fontsize=7.5,color=ALIVE)
axT.set_yticks([0,1]); axT.set_yticklabels(["Backlog validator\n(md_notrun)","Generative daemon\n(“never stops”)"],fontsize=9)
axT.set_xlim(0,19.5); axT.set_xticks([0,2,6,10,14,16]); axT.set_xticklabels(["Jun20","Jun22","Jun26","Jun30","Jul04","Jul06"],fontsize=8)
axT.set_title("Both background campaigns were down — found & addressed 2026-07-06",fontsize=12,weight="bold")
for sp in ("top","right","left"): axT.spines[sp].set_visible(False)
axT.legend(handles=[Patch(color=ALIVE,label="running"),Patch(color=DEAD,label="dead"),Patch(color=PAUSED,label="paused (flagged)")],
           loc="upper left",fontsize=8,ncol=3,frameon=False,bbox_to_anchor=(0,-0.02))

# ---- pod GPU utilization before/after ----
axB.bar(["pod GPU\n(session start)","pod GPU\n(after restart)"],[0,65],
        color=[DEAD,ALIVE],width=0.5,edgecolor="white")
axB.set_ylim(0,100); axB.set_ylabel("GPU util (%)",fontsize=9)
for i,v in enumerate([0,65]): axB.text(i,v+3,"%d%%"%v,ha="center",fontsize=10,weight="bold")
axB.text(1.35,55,"validator draining\n9,379 NOT_RUN\n(10 oxDNA jobs)",fontsize=8,color="#333",va="center")
axB.set_title("Pod went from idle to busy again",fontsize=10,weight="bold")
for sp in ("top","right"): axB.spines[sp].set_visible(False)
axB.tick_params(labelsize=8)

fig.tight_layout()
out=os.path.join(FIG,"campaign_recovery_2026-07-06.png")
fig.savefig(out,dpi=140,bbox_inches="tight"); print("wrote",out)
