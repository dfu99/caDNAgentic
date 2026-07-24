#!/usr/bin/env python3
"""Fidelity check for the D25/L40 hollow tube, using the PI method in hull_fidelity.py
(side_silhouette + convex hull). Projects design.oxdna coords to a 2D meridian view,
takes the hull, and compares to the TARGET cylinder outline (a rectangle) fitted to the
design's own measured aspect. A correct tube -> the hull is a rectangle -> high IoU.

Also reports achieved dimensions in nm (1 oxDNA unit = 0.8518 nm).
"""
import os, sys, numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hull_fidelity as hf                     # reuse the PI's exact primitives

NM_PER_UNIT = 0.8518
DESIGN = sys.argv[1] if len(sys.argv) > 1 else \
    "/home/dan/Documents/code/caDNAgentic/experiments/ab_test_fidelity/fable/tube_d25_l40/design.oxdna"
OUT = os.path.dirname(DESIGN)
TARGET_D, TARGET_L = 25.0, 40.0

# --- load + project (PI method) ---
P = hf.load(DESIGN)
dS = hf.side_silhouette(P)                     # meridian (radial, axial) in oxDNA units
d = hf.design_norm(dS)                         # radius normalized to 1, bbox-centered

# achieved dims in nm from the raw silhouette extents
radial_extent = (dS[:, 0].max() - dS[:, 0].min()) * NM_PER_UNIT   # = diameter
axial_extent = (dS[:, 1].max() - dS[:, 1].min()) * NM_PER_UNIT    # = length
ach_diam, ach_len = radial_extent, axial_extent

# proportion-fair target: a rectangle of the design's OWN height/radius ratio
aspect = (d[:, 1].max() - d[:, 1].min()) / (np.abs(d[:, 0]).max() or 1.0)
t = hf.target_unit("cylinder", aspect)
dP = hf.hull_poly(d)
tP = hf.hull_poly(t)
iou, sym = hf.iou_sym(dP, tP)

# how rectangular is the design hull itself? (rectangularity = hull area / bbox area)
def poly_area(poly):
    x, y = poly[:, 0], poly[:, 1]
    return 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))
bbox_area = (dP[:, 0].max() - dP[:, 0].min()) * (dP[:, 1].max() - dP[:, 1].min())
rectangularity = poly_area(dP) / (bbox_area or 1.0)

MATCH = bool(iou > 0.72)
print("=== D25/L40 hollow-tube fidelity (PI hull method) ===")
print(f"nucleotides                : {len(P)}")
print(f"achieved diameter (nm)     : {ach_diam:.1f}   (target {TARGET_D})")
print(f"achieved length   (nm)     : {ach_len:.1f}   (target {TARGET_L})")
print(f"design aspect (H/2R)       : {aspect/2:.2f}")
print(f"shape-IoU vs rectangle     : {iou:.3f}   (verdict {'OK' if MATCH else 'WRONG'} @ >0.72)")
print(f"top/bottom symmetry        : {sym:.3f}   (a tube is symmetric)")
print(f"hull rectangularity        : {rectangularity:.3f}   (1.0 = perfect rectangle)")
print(f"silhouette_matches_target  : {MATCH}")

# --- overlay figure ---
fig, ax = plt.subplots(1, 2, figsize=(8.2, 5.4))
for a, poly, ttl, c in [(ax[0], dP, "DESIGN side-silhouette hull", "#1e8449" if MATCH else "#c0392b"),
                        (ax[1], tP, "TARGET outline (cylinder = rectangle)", "#12335c")]:
    pc = np.vstack([poly, poly[:1]])
    a.fill(pc[:, 0], pc[:, 1], color=c, alpha=0.25); a.plot(pc[:, 0], pc[:, 1], color=c, lw=2.0)
    a.set_aspect("equal"); a.set_title(ttl, fontsize=10, weight="bold", color=c)
    a.set_xticks([]); a.set_yticks([])
ax[0].set_xlabel(f"IoU {iou:.2f} · sym {sym:.2f} · rect {rectangularity:.2f}", fontsize=9)
fig.suptitle(f"Hollow tube D25/L40 fidelity — achieved {ach_diam:.0f} nm dia x {ach_len:.0f} nm long\n"
             f"silhouette_matches_target = {MATCH}  (shape-IoU {iou:.2f} > 0.72)",
             fontsize=11, weight="bold")
fig.tight_layout(rect=[0, 0, 1, 0.93])
outp = os.path.join(OUT, "fidelity.png")
fig.savefig(outp, dpi=140)
print("wrote", outp)
