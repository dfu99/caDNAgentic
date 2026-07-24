#!/usr/bin/env python3
"""Schematic of the TARGET wireframe cuboctahedron (~40 nm across) from its PLY.

Draws the 3D wireframe (12 vertices, 24 edges, 8 triangles + 6 squares) and the
axis-view convex-hull silhouette (a regular hexagon down a 3-fold axis), annotated
with the design spec. Pure target geometry -- the "what we asked for" panel.

Usage: cuboct_schematic.py <mesh.ply> <out.png> [across_nm]
"""
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.spatial import ConvexHull


def load_ply(path):
    verts, faces = [], []
    lines = open(path).read().splitlines()
    i = nv = nf = 0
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
        verts.append([float(x) for x in lines[i].split()[:3]]); i += 1
    for _ in range(nf):
        p = [int(x) for x in lines[i].split()]; faces.append(p[1:1 + p[0]]); i += 1
    return np.array(verts), faces


def edges_from_faces(faces):
    E = set()
    for fc in faces:
        for a, b in zip(fc, fc[1:] + fc[:1]):
            E.add(tuple(sorted((a, b))))
    return sorted(E)


def main():
    ply, out = sys.argv[1], sys.argv[2]
    across = float(sys.argv[3]) if len(sys.argv) > 3 else 40.0
    V, faces = load_ply(ply)
    E = edges_from_faces(faces)
    ntri = sum(1 for f in faces if len(f) == 3)
    nquad = sum(1 for f in faces if len(f) == 4)
    # scale so max vertex-to-vertex diameter == across nm
    from scipy.spatial.distance import pdist
    diam = pdist(V).max()
    V = V * (across / diam)
    edge_len = np.linalg.norm(V[E[0][0]] - V[E[0][1]])

    fig = plt.figure(figsize=(11, 5.2))
    fig.suptitle("TARGET  —  wireframe cuboctahedron, ~%g nm across" % across,
                 fontsize=15, fontweight="bold", y=0.98)

    ax = fig.add_subplot(1, 2, 1, projection="3d")
    for a, b in E:
        ax.plot(*zip(V[a], V[b]), color="#1f5fbf", lw=2.4, zorder=2)
    ax.scatter(V[:, 0], V[:, 1], V[:, 2], color="#d1462f", s=60, depthshade=False, zorder=3)
    lim = across / 2 * 1.05
    ax.set_xlim(-lim, lim); ax.set_ylim(-lim, lim); ax.set_zlim(-lim, lim)
    ax.set_box_aspect((1, 1, 1)); ax.view_init(elev=20, azim=30)
    ax.set_xlabel("x (nm)"); ax.set_ylabel("y (nm)"); ax.set_zlabel("z (nm)")
    ax.set_title("3D wireframe: 12 vertices, 24 edges,\n%d triangles + %d squares"
                 % (ntri, nquad), fontsize=11)

    ax2 = fig.add_subplot(1, 2, 2)
    # look down a 3-fold axis -> regular hexagon silhouette.
    # build an orthonormal basis with w = a body-diagonal (a triangular face normal ~ (1,1,1))
    w = np.array([1., 1., 1.]); w /= np.linalg.norm(w)
    u = np.cross(w, [0, 0, 1.]); u /= np.linalg.norm(u)
    v = np.cross(w, u)
    P2 = np.column_stack([V @ u, V @ v])
    h = ConvexHull(P2); poly = P2[h.vertices]
    ax2.fill(poly[:, 0], poly[:, 1], color="#1f5fbf", alpha=0.18)
    ax2.plot(np.r_[poly[:, 0], poly[0, 0]], np.r_[poly[:, 1], poly[0, 1]],
             color="#1f5fbf", lw=2.6)
    ax2.scatter(P2[:, 0], P2[:, 1], color="#d1462f", s=45, zorder=3)
    ax2.set_aspect("equal"); ax2.grid(alpha=0.25)
    ax2.set_title("Silhouette down a 3-fold axis (hexagon)", fontsize=11)
    ax2.set_xlabel("nm"); ax2.set_ylabel("nm")

    txt = ("spec: cuboctahedron, size=%g nm, genus 0, faceted\n"
           "edge length = %.1f nm  (across = 2×edge = %.1f nm)\n"
           "strategy: mesh_daedalus (scaffold-route the 24 edges)") % (across, edge_len, 2 * edge_len)
    fig.text(0.5, 0.02, txt, ha="center", fontsize=9.5, family="monospace",
             bbox=dict(boxstyle="round", fc="#f4f4f4", ec="#bbb"))
    fig.subplots_adjust(left=0.02, right=0.98, top=0.88, bottom=0.16, wspace=0.12)
    fig.savefig(out, dpi=140)
    print("SCHEMATIC_OK %s edge=%.1fnm across=%.1fnm tri=%d quad=%d"
          % (out, edge_len, 2 * edge_len, ntri, nquad))


if __name__ == "__main__":
    main()
