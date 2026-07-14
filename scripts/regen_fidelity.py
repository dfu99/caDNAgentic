#!/usr/bin/env python3
"""Regenerate a clean reference set of DNA-origami shapes and characterize their ACTUAL
geometry (fidelity pass, PI 2026-07-10). Generates via the verified emit_hemisphere_dnaxis
SoR emitter, solid-renders each (revolved r(z) from the oxDNA coords), and measures the
radial profile so the report can state, per shape, what the pipeline actually builds."""
import os, sys, subprocess, numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EMIT = os.path.join(ROOT, "experiments", "chimera_v0")
CONDA = "/home/dan/anaconda3/envs/cn24-agentic/bin/python"
OUT = "/tmp/fidelity_full"; os.makedirs(OUT, exist_ok=True)

# (shape, radius, aspect, label) — CORRECTED full-object build (--full): whole shapes, not half-domes.
# Radii kept modest so DNAxiS routing stays tractable (tall prolate shapes route very slowly).
REF = [("sphere",12,1.0,"sphere (R12, full)"), ("ellipsoid",10,1.8,"ellipsoid (R10, a1.8, full)"),
       ("capsule",10,2.0,"capsule (R10, a2, full)"), ("cylinder",10,3.0,"cylinder/tube (R10, a3)"),
       ("cone",10,1.8,"cone (R10, a1.8, full)")]

def gen(shape, R, a):
    d = os.path.join(OUT, shape); os.makedirs(d, exist_ok=True)
    if os.path.exists(os.path.join(d, "chimera.top")) and os.path.getsize(os.path.join(d, "chimera.top")) > 100:
        return d, "cached"
    r = subprocess.run([CONDA, "emit_hemisphere_dnaxis.py", "--shape", shape, "--radius", str(R),
                        "--aspect", str(a), "--full", "--out", d, "--scaf", "p8064"], cwd=EMIT,
                       capture_output=True, text=True, timeout=600)
    for e in ("top", "oxdna"):
        s = os.path.join(d, "hemisphere.%s" % e); t = os.path.join(d, "chimera.%s" % e)
        if os.path.exists(s) and not os.path.exists(t): __import__("shutil").copy(s, t)
    ok = os.path.exists(os.path.join(d, "chimera.top"))
    return d, ("ok" if ok else "FAIL:" + (r.stderr or "")[-150:])

def rz(d, nb=26):
    P = []
    for l in open(os.path.join(d, "chimera.oxdna")).read().splitlines()[3:]:
        p = l.split()
        if len(p) >= 3:
            try: P.append([float(x) for x in p[:3]])
            except Exception: pass
    P = np.array(P); Q = P - P.mean(0)
    ax = int(np.argmax(Q.max(0) - Q.min(0))); z = Q[:, ax]; r = np.sqrt((Q**2).sum(1) - z**2)
    bins = np.linspace(z.min(), z.max(), nb + 1); zc, rc = [], []
    for i in range(nb):
        m = (z >= bins[i]) & (z < bins[i+1])
        if m.sum() > 3: zc.append((bins[i]+bins[i+1])/2); rc.append(r[m].mean())
    return np.array(zc), np.array(rc), len(P)

def solid(ax, zc, rc, color):
    th = np.linspace(0, 2*np.pi, 60); Z, T = np.meshgrid(zc, th); R = np.tile(rc, (len(th), 1))
    ax.plot_surface(R*np.cos(T), R*np.sin(T), Z, color=color, alpha=0.9, linewidth=0, shade=True)
    m = max(np.abs(zc).max(), rc.max())
    ax.set_xlim(-m, m); ax.set_ylim(-m, m); ax.set_zlim(zc.min(), zc.max())
    ax.set_box_aspect((1, 1, (zc.max()-zc.min())/(2*m)+0.01)); ax.axis("off"); ax.view_init(elev=12, azim=35)

COL = ["#0072B2","#3a9fd6","#8e44ad","#16a085","#2ca02c"]
fig = plt.figure(figsize=(16, 4.2))
print("generating reference set...")
for i,(shape,R,a,lab) in enumerate(REF):
    d, st = gen(shape, R, a); print("  %-9s %s" % (shape, st))
    ax = fig.add_subplot(1, len(REF), i+1, projection="3d")
    if os.path.exists(os.path.join(d, "chimera.top")):
        zc, rc, n = rz(d); solid(ax, zc, rc, COL[i]); lab += "\n%d nt" % n
    ax.set_title(lab, fontsize=9, weight="bold", color=COL[i])
fig.suptitle("Regenerated reference set — SOLID renders of what the SoR pipeline actually builds (fidelity pass 2026-07-10)",
             fontsize=12, weight="bold", y=1.02)
fig.tight_layout()
out = os.path.join(ROOT, "figures", "fidelity_regen_2026-07-10.png")
fig.savefig(out, dpi=140, bbox_inches="tight"); print("wrote", out)
