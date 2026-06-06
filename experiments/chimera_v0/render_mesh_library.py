#!/usr/bin/env python3
"""render_mesh_library.py — show the shape breadth already in reach via pyDAEDALUS.

PI 2026-06-05: "there's no way we've explored every possible shape ... stars, letters,
bacteriophage, bigger polyhedra, tubes." The pyDAEDALUS PLY library (.repos/pyDAEDALUS/
PLY_Files, 53 meshes) already contains most of these. This renders a representative montage
so the breadth is concrete: SoR (current search) is one of three planned grammar families;
the mesh family unlocks all of these once the pyDAEDALUS env (py2-era, networkx 1.11) is wired.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from mpl_toolkits.mplot3d.art3d import Poly3DCollection  # noqa: E402

PLY = Path(__file__).resolve().parents[2] / ".repos/pyDAEDALUS/PLY_Files"
SHOW = [
    ("01_tetrahedron.ply", "tetrahedron"), ("02_cube.ply", "cube"),
    ("03_octahedron.ply", "octahedron"), ("04_dodecahedron.ply", "dodecahedron"),
    ("05_icosahedron.ply", "icosahedron"), ("13_truncated_icosahedron.ply", "trunc. icosahedron"),
    ("06_cuboctahedron.ply", "cuboctahedron"), ("09_snub_cube.ply", "snub cube"),
    ("44_torus.ply", "torus (genus-1)"), ("45_double_torus.ply", "double torus (genus-2)"),
    ("50_rod.ply", "rod / tube"), ("51_stickman.ply", "stickman (arbitrary)"),
]


def read_ply(p):
    lines = Path(p).read_text().splitlines()
    nv = nf = 0
    i = 0
    while i < len(lines):
        t = lines[i].split()
        if len(t) >= 3 and t[0] == "element" and t[1] == "vertex":
            nv = int(t[2])
        elif len(t) >= 3 and t[0] == "element" and t[1] == "face":
            nf = int(t[2])
        if lines[i].strip() == "end_header":
            i += 1
            break
        i += 1
    verts = np.array([[float(x) for x in lines[i + k].split()[:3]] for k in range(nv)])
    faces = []
    for k in range(nf):
        v = lines[i + nv + k].split()
        c = int(v[0])
        faces.append([int(x) for x in v[1:1 + c]])
    return verts, faces


fig = plt.figure(figsize=(15, 9))
fig.suptitle("Shape breadth already in reach — pyDAEDALUS mesh library (53 meshes on disk)\n"
             "the current search (surfaces-of-revolution) is ONE of three planned grammar families; "
             "this family unlocks polyhedra, tori, tubes & arbitrary shapes",
             fontsize=13, fontweight="bold")
for idx, (fn, title) in enumerate(SHOW):
    ax = fig.add_subplot(3, 4, idx + 1, projection="3d")
    try:
        verts, faces = read_ply(PLY / fn)
        polys = [[verts[i] for i in f] for f in faces]
        pc = Poly3DCollection(polys, alpha=0.55, facecolor="#4c9be8", edgecolor="#1b3a5b", linewidths=0.4)
        ax.add_collection3d(pc)
        c = verts.mean(0)
        r = np.abs(verts - c).max() * 0.62
        ax.set_xlim(c[0] - r, c[0] + r); ax.set_ylim(c[1] - r, c[1] + r); ax.set_zlim(c[2] - r, c[2] + r)
        ax.set_title(title, fontsize=9)
    except Exception as e:
        ax.set_title(f"{title}\n(parse err)", fontsize=8)
        ax.text2D(0.1, 0.5, str(e)[:40], transform=ax.transAxes, fontsize=6)
    ax.set_xticks([]); ax.set_yticks([]); ax.set_zticks([])
    ax.set_box_aspect((1, 1, 1))

plt.tight_layout(rect=(0, 0, 1, 0.92))
out = Path(__file__).resolve().parents[2] / "figures" / "mesh_library_in_reach.png"
out.parent.mkdir(parents=True, exist_ok=True)
plt.savefig(out, dpi=125)
print(f"wrote {out}")
