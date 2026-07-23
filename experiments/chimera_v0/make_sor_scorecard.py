#!/usr/bin/env python3
"""make_sor_scorecard.py — montage of the 10 single-tool SoR ChimeraX renders.

All 10 surface-of-revolution shapes came back MD-STABLE at 0% staple shedding
(vs chimera splices: 1/79 STABLE). Extract a representative frame from each
ChimeraX trajectory video and tile them into one labelled scorecard.
"""
import subprocess
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.image as mpimg

FIG = Path(__file__).resolve().parent.parent.parent / "figures"
DATE = "2026-06-02"

# (label shown, video stem) — grouped by family
SHAPES = [
    ("sphere R12", "sor_sphere_R12"),
    ("ellipsoid prolate R10 a2.0", "sor_ellipsoid_prolate_R10_a2"),
    ("ellipsoid prolate R12 a1.4", "sor_ellipsoid_prolate_R12_a1p4"),
    ("ellipsoid prolate R14 a1.6", "sor_ellipsoid_prolate_R14_a1p6"),
    ("paraboloid R12", "sor_paraboloid_R12_a1p5"),
    ("capsule R10", "sor_capsule_R10"),
    ("capsule R14", "sor_capsule_R14_a1p3"),
    ("capsule R16", "sor_capsule_R16_a1p5"),
    ("cone R12", "sor_cone_R12_a1p5"),
    ("superquadric R12 n4", "sor_superquadric_R12_n4"),
]

tmp = Path("/tmp/sor_scorecard_frames")
tmp.mkdir(exist_ok=True)

fig, axes = plt.subplots(2, 5, figsize=(18, 8))
for ax, (label, stem) in zip(axes.flat, SHAPES):
    mp4 = FIG / f"{stem}_{DATE}.mp4"
    frame = tmp / f"{stem}.png"
    # grab frame 12 (mid-trajectory)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(mp4),
                    "-vf", "select=eq(n\\,12)", "-vframes", "1", str(frame)],
                   capture_output=True)
    if frame.exists():
        ax.imshow(mpimg.imread(frame))
    ax.set_title(f"{label}\nSTABLE · 0% shed", fontsize=11, color="#1a7a1a")
    ax.axis("off")

fig.suptitle(
    "Single-tool DNAxiS surface-of-revolution shapes — 10/10 MD-STABLE, 0% staples shed\n"
    "(3e6-step oxDNA, ChimeraX render)   vs   chimera splices: 1/79 STABLE, best 9.6% shed",
    fontsize=15, y=0.99)
fig.tight_layout(rect=[0, 0, 1, 0.94])
out = FIG / f"sor_scorecard_{DATE}.png"
fig.savefig(out, dpi=110)
print(f"wrote {out}")
