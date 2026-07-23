#!/usr/bin/env python3
"""Render a .ply mesh as a clean 'blueprint' (stage 1 of the 3-stage collage):
the shape the DNA design is supposed to be. Shaded faces + dark edges, blueprint
tint, same view as the bunny molecular renders so the 3 stages line up.
"""
import sys, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

CELL = 320


def read_ply(path):
    with open(path) as f:
        lines = f.read().splitlines()
    i = 0
    nv = nf = 0
    while i < len(lines):
        t = lines[i].split()
        if t[:2] == ["element", "vertex"]:
            nv = int(t[2])
        elif t[:2] == ["element", "face"]:
            nf = int(t[2])
        if lines[i].strip() == "end_header":
            i += 1
            break
        i += 1
    verts = []
    for j in range(nv):
        p = lines[i + j].split()
        verts.append([float(p[0]), float(p[1]), float(p[2])])
    faces = []
    for j in range(nf):
        p = lines[i + nv + j].split()
        k = int(p[0])
        faces.append([int(x) for x in p[1:1 + k]])
    return np.array(verts), faces


def render(ply, out, big=False):
    verts, faces = read_ply(ply)
    sz = (CELL * 2 if big else CELL) / 100
    fig = plt.figure(figsize=(sz, sz), dpi=100)
    ax = fig.add_subplot(111, projection="3d")
    polys = [[verts[idx] for idx in f] for f in faces]
    pc = Poly3DCollection(polys, alpha=0.55, facecolor="#7fb3ff",
                          edgecolor="#13315c", linewidths=0.5)
    ax.add_collection3d(pc)
    ctr = verts.mean(0)
    r = (verts.max(0) - verts.min(0)).max() / 2 or 1
    for lo, hi, setter in ((ctr[0] - r, ctr[0] + r, ax.set_xlim),
                           (ctr[1] - r, ctr[1] + r, ax.set_ylim),
                           (ctr[2] - r, ctr[2] + r, ax.set_zlim)):
        setter(lo, hi)
    ax.set_axis_off()
    ax.view_init(elev=18, azim=35)
    try:
        ax.set_box_aspect((1, 1, 1))
    except Exception:
        pass
    fig.subplots_adjust(0, 0, 1, 1)
    fig.savefig(out, dpi=100, facecolor="white")
    plt.close(fig)
    return os.path.exists(out)


if __name__ == "__main__":
    render(sys.argv[1], sys.argv[2], big="--big" in sys.argv)
    print("rendered", sys.argv[2])
