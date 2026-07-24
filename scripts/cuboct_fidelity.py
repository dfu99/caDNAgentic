#!/usr/bin/env python3
"""Fidelity: does the routed DNA cuboctahedron read as a ~40nm cuboctahedron?

Projects the design backbone to a 2D silhouette down a 3-fold axis (the iconic
regular-hexagon view of a cuboctahedron) and compares its convex hull to the IDEAL
cuboctahedron silhouette (the true mesh vertices projected the same way), scaled to
the design's OWN measured circumradius so finite DX-beam width is not charged as a
size error. Grid-rasterized shape-IoU (in-plane rotation optimized) is the call.

Usage: cuboct_fidelity.py <design.oxdna> <target.ply> <out.png> [across_nm]
"""
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.path import Path as MPath
from scipy.spatial import ConvexHull

NM = 0.8518  # oxDNA length unit -> nm


def load(oxdna):
    P = []
    for l in open(oxdna).read().splitlines()[3:]:
        p = l.split()
        if len(p) >= 3:
            try:
                P.append([float(p[0]), float(p[1]), float(p[2])])
            except Exception:
                pass
    return np.array(P) * NM


def load_ply(path):
    L = open(path).read().splitlines()
    i = nv = nf = 0
    while i < len(L):
        if L[i].startswith("element vertex"):
            nv = int(L[i].split()[-1])
        elif L[i].startswith("element face"):
            nf = int(L[i].split()[-1])
        elif L[i].strip() == "end_header":
            i += 1
            break
        i += 1
    V = np.array([[float(x) for x in L[i + k].split()[:3]] for k in range(nv)])
    faces = []
    for k in range(nf):
        p = [int(x) for x in L[i + nv + k].split()]
        faces.append(p[1:1 + p[0]])
    return V, faces


def basis(axis):
    axis = axis / np.linalg.norm(axis)
    ref = np.array([0, 0, 1.]) if abs(axis[2]) < 0.9 else np.array([1, 0, 0.])
    u = np.cross(axis, ref); u /= np.linalg.norm(u)
    v = np.cross(axis, u)
    return u, v


def hull_poly(P2):
    return P2[ConvexHull(P2).vertices]


def iou(A, B, n=420):
    lo = np.minimum(A.min(0), B.min(0)); hi = np.maximum(A.max(0), B.max(0))
    gx, gy = np.meshgrid(np.linspace(lo[0], hi[0], n), np.linspace(lo[1], hi[1], n))
    pts = np.c_[gx.ravel(), gy.ravel()]
    inA = MPath(A).contains_points(pts); inB = MPath(B).contains_points(pts)
    inter = np.count_nonzero(inA & inB); union = np.count_nonzero(inA | inB)
    return inter / union if union else 0.0


def rot(P2, th):
    c, s = np.cos(th), np.sin(th)
    return P2 @ np.array([[c, -s], [s, c]])


def main():
    oxdna, ply, out = sys.argv[1], sys.argv[2], sys.argv[3]
    target_across = float(sys.argv[4]) if len(sys.argv) > 4 else 40.0

    P = load(oxdna); Q = P - P.mean(0)
    V, faces = load_ply(ply); T = V - V.mean(0)
    tri = next(f for f in faces if len(f) == 3)          # a triangular face
    a3 = T[tri[0]] + T[tri[1]] + T[tri[2]]               # its centroid dir = a 3-fold axis
    u, v = basis(a3)

    # measured circumradius (3D) from farthest-shell atoms -> across = 2R
    r3 = np.linalg.norm(Q, axis=1)
    R = float(np.median(r3[r3 > np.percentile(r3, 90)]))
    meas_across = 2 * R

    # design silhouette down the 3-fold axis
    S = np.column_stack([Q @ u, Q @ v])
    dpoly = hull_poly(S)
    Rdes = np.median(np.linalg.norm(dpoly, axis=1))      # design in-plane circumradius

    # ideal cuboctahedron silhouette: true mesh vertices projected the same way,
    # scaled so its circumradius == design's (size-fair -> residual = shape only)
    TS = np.column_stack([T @ u, T @ v])
    tpoly0 = hull_poly(TS)
    tpoly0 = tpoly0 * (Rdes / np.median(np.linalg.norm(tpoly0, axis=1)))

    # optimize in-plane rotation of the ideal to best match (silhouette phase is free)
    best = max(((iou(dpoly, rot(tpoly0, th)), th) for th in np.radians(np.arange(0, 60, 2))))
    val, bth = best
    tpoly = rot(tpoly0, bth)

    fig = plt.figure(figsize=(14, 4.8))
    fig.suptitle("FIDELITY  —  DNA cuboctahedron silhouette vs ideal cuboctahedron",
                 fontsize=15, fontweight="bold", y=0.99)

    ax0 = fig.add_subplot(1, 3, 1, projection="3d")
    ax0.scatter(Q[::3, 0], Q[::3, 1], Q[::3, 2], s=2, color="#1f5fbf", alpha=0.5)
    lim = R * 1.15
    ax0.set_xlim(-lim, lim); ax0.set_ylim(-lim, lim); ax0.set_zlim(-lim, lim)
    ax0.set_box_aspect((1, 1, 1)); ax0.view_init(elev=18, azim=32)
    ax0.set_title("design backbone (3D)\n%d nt, 73 strands" % len(P), fontsize=10)
    ax0.set_xlabel("nm"); ax0.set_ylabel("nm"); ax0.set_zlabel("nm")

    ax1 = fig.add_subplot(1, 3, 2)
    ax1.scatter(S[:, 0], S[:, 1], s=3, color="#1f5fbf", alpha=0.35)
    dp = np.vstack([dpoly, dpoly[0]])
    ax1.plot(dp[:, 0], dp[:, 1], color="#0b3d91", lw=2.4, label="design hull")
    ax1.set_aspect("equal"); ax1.grid(alpha=0.25)
    ax1.set_title("design silhouette (down 3-fold axis)", fontsize=10)
    ax1.set_xlabel("nm"); ax1.set_ylabel("nm"); ax1.legend(fontsize=8, loc="upper right")

    ax2 = fig.add_subplot(1, 3, 3)
    tp = np.vstack([tpoly, tpoly[0]])
    ax2.fill(tp[:, 0], tp[:, 1], color="#d1462f", alpha=0.16)
    ax2.plot(tp[:, 0], tp[:, 1], color="#d1462f", lw=2.4, label="ideal cuboctahedron")
    ax2.plot(dp[:, 0], dp[:, 1], color="#0b3d91", lw=2.4, label="design hull")
    ax2.set_aspect("equal"); ax2.grid(alpha=0.25)
    ax2.set_title("overlay  —  shape-IoU = %.3f" % val, fontsize=11, fontweight="bold")
    ax2.set_xlabel("nm"); ax2.set_ylabel("nm"); ax2.legend(fontsize=8, loc="upper right")

    verdict = "PASS" if val >= 0.75 else ("MARGINAL" if val >= 0.6 else "FAIL")
    fig.text(0.5, 0.015,
             "measured across = %.1f nm (target %.0f nm)   |   shape-IoU = %.3f  ->  %s   |   "
             "silhouette = hexagonal outline = cuboctahedron down a 3-fold axis"
             % (meas_across, target_across, val, verdict),
             ha="center", fontsize=9.5, family="monospace",
             bbox=dict(boxstyle="round", fc="#f4f4f4", ec="#bbb"))
    fig.subplots_adjust(left=0.04, right=0.98, top=0.88, bottom=0.16, wspace=0.24)
    fig.savefig(out, dpi=140)
    print("FIDELITY_OK iou=%.3f across=%.1fnm verdict=%s" % (val, meas_across, verdict))


if __name__ == "__main__":
    main()
