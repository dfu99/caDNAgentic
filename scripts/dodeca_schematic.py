#!/usr/bin/env python3
"""Schematic of the TARGET wireframe dodecahedron (~40 nm across) from its PLY.

Draws a 3D wireframe (20 vertices, 30 edges, 12 pentagon faces) and the axis-view
silhouette (a round 12-gon, looking down a 3-fold vertex axis), annotated with the spec.
Pure target geometry -- no DNA here; the "what we asked for" panel of the trial.

Usage: dodeca_schematic.py <mesh.ply> <out.png> [across_nm]
"""
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.spatial import ConvexHull


def load_ply(path):
    verts, faces = [], []
    with open(path) as f:
        lines = f.read().splitlines()
    i = 0
    nv = nf = 0
    while i < len(lines):
        l = lines[i]
        if l.startswith("element vertex"):
            nv = int(l.split()[-1])
        elif l.startswith("element face"):
            nf = int(l.split()[-1])
        elif l.strip() == "end_header":
            i += 1
            break
        i += 1
    for _ in range(nv):
        verts.append([float(x) for x in lines[i].split()[:3]])
        i += 1
    for _ in range(nf):
        parts = [int(x) for x in lines[i].split()]
        faces.append(parts[1:1 + parts[0]])
        i += 1
    return np.array(verts), faces


def edges_from_faces(faces):
    E = set()
    for fc in faces:
        for a, b in zip(fc, fc[1:] + fc[:1]):
            E.add(tuple(sorted((a, b))))
    return sorted(E)


def main():
    ply = sys.argv[1]
    out = sys.argv[2]
    across = float(sys.argv[3]) if len(sys.argv) > 3 else 40.0

    V, faces = load_ply(ply)
    E = edges_from_faces(faces)
    # canonical dodecahedron ply: v0 (top) and v19 (bottom) are antipodal on z,
    # so the z-span == circumdiameter (vertex-to-opposite-vertex across). Scale
    # that span to `across` nm.
    span = V[:, 2].max() - V[:, 2].min()
    V = V * (across / span)
    edge_len = np.linalg.norm(V[E[0][0]] - V[E[0][1]])
    ratio = across / edge_len  # ~2.803 for a regular dodecahedron (circumdiam = edge * sqrt(3)(1+sqrt5)/2)

    fig = plt.figure(figsize=(11, 5.2))
    fig.suptitle("TARGET  —  wireframe dodecahedron, ~%g nm across" % across,
                 fontsize=15, fontweight="bold", y=0.98)

    # ---- 3D wireframe ----
    ax = fig.add_subplot(1, 2, 1, projection="3d")
    for a, b in E:
        ax.plot(*zip(V[a], V[b]), color="#1f5fbf", lw=2.0, zorder=2)
    ax.scatter(V[:, 0], V[:, 1], V[:, 2], color="#d1462f", s=55,
               depthshade=False, zorder=3)
    lim = across / 2 * 1.1
    ax.set_xlim(-lim, lim); ax.set_ylim(-lim, lim); ax.set_zlim(-lim, lim)
    ax.set_box_aspect((1, 1, 1))
    ax.view_init(elev=18, azim=32)
    ax.set_xlabel("x (nm)"); ax.set_ylabel("y (nm)"); ax.set_zlabel("z (nm)")
    ax.set_title("3D wireframe: 20 vertices, 30 edges, 12 pentagon faces", fontsize=11)

    # ---- axis-view silhouette (round 12-gon, looking down the 3-fold vertex z axis) ----
    ax2 = fig.add_subplot(1, 2, 2)
    P2 = V[:, :2]
    h = ConvexHull(P2)
    poly = P2[h.vertices]
    ax2.fill(poly[:, 0], poly[:, 1], color="#1f5fbf", alpha=0.18)
    ax2.plot(np.r_[poly[:, 0], poly[0, 0]], np.r_[poly[:, 1], poly[0, 1]],
             color="#1f5fbf", lw=2.6)
    ax2.scatter(P2[:, 0], P2[:, 1], color="#d1462f", s=45, zorder=3)
    ax2.set_aspect("equal")
    ax2.set_title("Silhouette down a 3-fold vertex axis (round 12-gon)", fontsize=11)
    ax2.set_xlabel("nm"); ax2.set_ylabel("nm")
    ax2.grid(alpha=0.25)

    txt = ("spec: dodecahedron, size=%g nm, genus 0, faceted\n"
           "edge length = %.1f nm  (across = edge×%.3f = %.1f nm)\n"
           "strategy: mesh_daedalus (scaffold-route the 30 edges)") % (
        across, edge_len, ratio, edge_len * ratio)
    fig.text(0.5, 0.02, txt, ha="center", fontsize=9.5, family="monospace",
             bbox=dict(boxstyle="round", fc="#f4f4f4", ec="#bbb"))

    fig.subplots_adjust(left=0.02, right=0.98, top=0.9, bottom=0.16, wspace=0.12)
    fig.savefig(out, dpi=140)
    print("SCHEMATIC_OK %s  edge=%.1fnm across=%.1fnm" % (out, edge_len, edge_len * ratio))


if __name__ == "__main__":
    main()
