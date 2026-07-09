#!/usr/bin/env python3
"""Fidelity pass (PI 2026-07-09): render the generated shapes as SOLID surfaces (not bare
backbone traces), and show them beside the CORRECTED/ideal profiles they should have.

Left column  = what the current emitter actually produced (revolved from the study oxDNA
coordinates) — sphere & paraboloid are the same symmetric bulge because the DNAxiS pipeline
mirrors a truncated half-dome, symmetrizing every wide-base taper.
Right column = the corrected, genuinely-distinct target profiles (a real paraboloid is an
open bowl; a cone is a funnel; a sphere is a full sphere) — the spec for the emitter fix.
"""
import numpy as np, os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEN = "/tmp/study_gen"

def rz_from_oxdna(name, nb=24):
    P = []
    for l in open(os.path.join(GEN, name, "chimera.oxdna")).read().splitlines()[3:]:
        p = l.split()
        if len(p) >= 3:
            try: P.append([float(p[0]), float(p[1]), float(p[2])])
            except Exception: pass
    P = np.array(P); Q = P - P.mean(0)
    ax = int(np.argmax(Q.max(0) - Q.min(0))); z = Q[:, ax]; r = np.sqrt((Q**2).sum(1) - z**2)
    bins = np.linspace(z.min(), z.max(), nb + 1); zc, rc = [], []
    for i in range(nb):
        m = (z >= bins[i]) & (z < bins[i + 1])
        if m.sum() > 3: zc.append((bins[i]+bins[i+1])/2); rc.append(r[m].mean())
    return np.array(zc), np.array(rc)

def solid(ax, zc, rc, color):
    th = np.linspace(0, 2*np.pi, 60)
    Z, T = np.meshgrid(zc, th)
    R = np.tile(rc, (len(th), 1))
    X = R*np.cos(T); Y = R*np.sin(T)
    ax.plot_surface(X, Y, Z, color=color, alpha=0.9, linewidth=0, antialiased=True, shade=True)
    m = max(np.abs(zc).max(), rc.max())
    ax.set_xlim(-m, m); ax.set_ylim(-m, m); ax.set_zlim(zc.min(), zc.max())
    ax.set_box_aspect((1,1, (zc.max()-zc.min())/(2*m) + 0.01)); ax.axis("off"); ax.view_init(elev=12, azim=35)

# ideal / corrected profiles (R=10)
R = 10.0
IDEAL = {
 "sphere":     (np.linspace(-R, R, 40), lambda z: np.sqrt(np.maximum(R*R - z*z, 0))),
 "paraboloid": (np.linspace(0, 2*R, 40), lambda z: R*np.sqrt(np.maximum(z/(2*R), 0))),   # OPEN BOWL: r=0 base -> R rim
 "cone":       (np.linspace(0, 2*R, 40), lambda z: R*np.maximum(1 - z/(2*R), 0)),         # funnel: R base -> point
 "capsule":    (np.linspace(-1.5*R, 1.5*R, 60), lambda z: np.where(np.abs(z) < R, R, np.sqrt(np.maximum(R*R-(np.abs(z)-R)**2,0)))),
}
ROWS = [("sphere_30_repeat_0","sphere","#0072B2"), ("paraboloid_40_repeat_0","paraboloid","#E69F00"),
        ("cone_40_repeat_0","cone","#2ca02c"), ("capsule_40_repeat_0","capsule","#8e44ad")]

fig = plt.figure(figsize=(9, 15))
for i,(gen,ideal_key,c) in enumerate(ROWS):
    axL = fig.add_subplot(len(ROWS), 2, 2*i+1, projection="3d")
    if os.path.exists(os.path.join(GEN, gen)):
        zc, rc = rz_from_oxdna(gen); solid(axL, zc, rc, c)
    axL.set_title("%s — AS GENERATED\n(revolved from oxDNA)" % ideal_key, fontsize=9, weight="bold", color=c)
    axR = fig.add_subplot(len(ROWS), 2, 2*i+2, projection="3d")
    zz, f = IDEAL[ideal_key]; solid(axR, zz, f(zz), c)
    axR.set_title("%s — CORRECTED target\n(true profile)" % ideal_key, fontsize=9, weight="bold", color=c)
fig.suptitle("Fidelity pass — SOLID renders: what the emitter produced (left) vs the corrected shape it should be (right)\n"
             "current pipeline mirrors a half-dome → sphere & paraboloid are the same bulge; corrected paraboloid is an open bowl, cone a funnel",
             fontsize=11, weight="bold", y=0.995)
fig.tight_layout(rect=[0,0,1,0.97])
out = os.path.join(ROOT, "figures", "fidelity_solid_2026-07-09.png")
fig.savefig(out, dpi=140, bbox_inches="tight"); print("wrote", out)
