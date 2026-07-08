#!/usr/bin/env python3
"""Geometry check (PI 2026-07-08): are the generated 'shapes' actually the requested shapes?

Parses the oxDNA coordinates of the study structures and plots the radial profile r(z)
along the surface-of-revolution axis. Result: the emitter's 'sphere' is a real (coarse)
sphere (symmetric bulge), but its 'paraboloid' comes out as the SAME symmetric bulge — NOT
a one-sided bowl — so sphere and paraboloid are geometrically conflated. The 'capsule' is a
true cylinder (constant radius). Confirms the PI's observation.

Usage: python scripts/geometry_check.py   (reads /tmp/study_gen/<shape>_repeat_0/)
"""
import numpy as np, os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEN = "/tmp/study_gen"

def profile(name, nb=20):
    P = []
    for l in open(os.path.join(GEN, name, "chimera.oxdna")).read().splitlines()[3:]:
        p = l.split()
        if len(p) >= 3:
            try: P.append([float(p[0]), float(p[1]), float(p[2])])
            except Exception: pass
    P = np.array(P); Q = P - P.mean(0)
    ax = int(np.argmax(Q.max(0) - Q.min(0)))
    z = Q[:, ax]; r = np.sqrt((Q**2).sum(1) - z**2)
    bins = np.linspace(z.min(), z.max(), nb + 1); zc, rc = [], []
    for i in range(nb):
        m = (z >= bins[i]) & (z < bins[i + 1])
        if m.sum() > 3: zc.append((bins[i]+bins[i+1])/2); rc.append(r[m].mean())
    zc = np.array(zc); rc = np.array(rc)
    return (zc - zc.min()) / (zc.max() - zc.min()), rc

fig, (a, b) = plt.subplots(1, 2, figsize=(13, 5))
for name, lab, c in [("sphere_30_repeat_0","sphere 30nm (R10)","#0072B2"), ("sphere_45_repeat_0","sphere 45nm (R15)","#3a9fd6"),
                     ("paraboloid_40_repeat_0","paraboloid 40nm","#E69F00"), ("capsule_40_repeat_0","capsule 40nm","#2ca02c")]:
    if os.path.exists(os.path.join(GEN, name)):
        zc, rc = profile(name); a.plot(zc, rc, "o-", color=c, label=lab, ms=4)
a.set_xlabel("position along axis (pole → pole, normalized)"); a.set_ylabel("ring radius (DNAxiS units)")
a.set_title("Actual radial profile of the GENERATED structures"); a.legend(fontsize=8); a.grid(alpha=.3)
a.annotate("sphere & paraboloid:\nsame symmetric bulge\n(emitter conflates them)", (0.5, 9), fontsize=8, ha="center", color="#b8860b")
a.annotate("capsule: flat = cylinder", (0.5, 11.4), fontsize=8, ha="center", color="#2ca02c")
zz = np.linspace(-1, 1, 50)
b.plot(zz, np.sqrt(1 - zz**2), color="#0072B2", label="ideal sphere  r=√(1−z²)")
b.plot(np.linspace(0, 1, 50), np.sqrt(np.linspace(0, 1, 50)), color="#E69F00", label="ideal paraboloid dish  r=√z (a bowl)")
b.set_title("What the shapes SHOULD look like (ideal profiles)"); b.set_xlabel("axis"); b.set_ylabel("radius"); b.legend(fontsize=8); b.grid(alpha=.3)
b.annotate("a real paraboloid is a one-sided BOWL,\nnot a symmetric bulge", (0.3, 0.2), fontsize=8, color="#b8860b")
fig.suptitle("Geometry check — actual generated profiles vs ideal (sphere≈paraboloid; capsule=cylinder)", fontsize=12, weight="bold")
fig.tight_layout()
out = os.path.join(ROOT, "figures", "geometry_check_2026-07-08.png")
fig.savefig(out, dpi=145, bbox_inches="tight"); print("wrote", out)
