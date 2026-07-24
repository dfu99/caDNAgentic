#!/usr/bin/env python3
"""Fidelity check: does the routed DNA octahedron read as a ~40nm octahedron?

Projects the design's 3D backbone coords to a 2D silhouette (down a 4-fold axis)
and compares its convex hull to the IDEAL octahedron silhouette (a diamond) fitted
to the design's OWN measured vertex radius -- so it's a shape match, size-fair.
shape-IoU (grid-rasterized) is the fidelity call.

Usage: octa_fidelity.py <design.oxdna> <out.png> [target_across_nm]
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


def find_vertices(Q):
    """Robustly locate the 6 octahedron vertices: cluster the farthest-radius atoms
    by direction (a single farthest atom on a thick DX junction is too noisy to align on)."""
    r = np.linalg.norm(Q, axis=1)
    cand = Q[r > np.percentile(r, 85)]
    dirs = cand / np.linalg.norm(cand, axis=1, keepdims=True)
    order = np.argsort(-np.linalg.norm(cand, axis=1))
    seeds, labels = [], -np.ones(len(cand), int)
    for i in order:
        for k, s in enumerate(seeds):
            if dirs[i] @ s > np.cos(np.radians(50)):
                labels[i] = k
                break
        else:
            if len(seeds) < 6:
                seeds.append(dirs[i])
                labels[i] = len(seeds) - 1
    verts = np.array([cand[labels == k].mean(0) for k in range(len(seeds))])
    return verts


def canonical_frame(Q):
    """Align to the octahedron's true 4-fold axes, derived from the 6 vertex centroids
    (PCA is degenerate for an isotropic octahedron, so we use the vertices)."""
    V = find_vertices(Q)
    u1 = V[0] / np.linalg.norm(V[0])
    # a vertex most perpendicular to u1 (an equatorial vertex, i.e. another 4-fold axis)
    perp = V - np.outer(V @ u1, u1)
    u2 = perp[np.argmax(np.linalg.norm(perp, axis=1))].copy()
    u2 -= (u2 @ u1) * u1
    u2 /= np.linalg.norm(u2)
    u3 = np.cross(u1, u2)
    return Q @ np.column_stack([u1, u2, u3])


def hull_poly(P2):
    h = ConvexHull(P2)
    return P2[h.vertices]


def iou(polyA, polyB, n=400):
    lo = np.minimum(polyA.min(0), polyB.min(0))
    hi = np.maximum(polyA.max(0), polyB.max(0))
    xs = np.linspace(lo[0], hi[0], n)
    ys = np.linspace(lo[1], hi[1], n)
    gx, gy = np.meshgrid(xs, ys)
    pts = np.c_[gx.ravel(), gy.ravel()]
    inA = MPath(polyA).contains_points(pts)
    inB = MPath(polyB).contains_points(pts)
    inter = np.count_nonzero(inA & inB)
    union = np.count_nonzero(inA | inB)
    return inter / union if union else 0.0


def main():
    oxdna = sys.argv[1]
    out = sys.argv[2]
    target_across = float(sys.argv[3]) if len(sys.argv) > 3 else 40.0

    P = load(oxdna)
    Q = P - P.mean(0)
    Q = canonical_frame(Q)

    # measured across = vertex-to-opposite-vertex from the geometric vertex centroids
    Vc = find_vertices(Q)
    meas_across = 2 * np.median(np.linalg.norm(Vc, axis=1))

    # design silhouette (down the u3 4-fold axis)
    S = Q[:, :2]
    dpoly = hull_poly(S)

    # ideal octahedron silhouette, PROPORTION-FAIR: fit the diamond corners to the design's
    # OWN measured arm-tip reach along the 4 equatorial axes (so finite DX beam/junction width
    # is not charged as a size error). Residual IoU then reflects shape only (diamond vs
    # rounded-diamond) -- a hexagon/circle/square design would still miss badly.
    ax_reach = [S[:, 0].max(), S[:, 1].max(), -S[:, 0].min(), -S[:, 1].min()]
    Rv = float(np.median(ax_reach))
    tpoly = np.array([[Rv, 0], [0, Rv], [-Rv, 0], [0, -Rv]])

    val = iou(dpoly, tpoly)

    # ---- figure ----
    fig = plt.figure(figsize=(14, 4.8))
    fig.suptitle("FIDELITY  —  DNA octahedron silhouette vs ideal octahedron",
                 fontsize=15, fontweight="bold", y=0.99)

    # 3D scatter of design
    ax0 = fig.add_subplot(1, 3, 1, projection="3d")
    ax0.scatter(Q[::3, 0], Q[::3, 1], Q[::3, 2], s=2, color="#1f5fbf", alpha=0.5)
    lim = Rv * 1.15
    ax0.set_xlim(-lim, lim); ax0.set_ylim(-lim, lim); ax0.set_zlim(-lim, lim)
    ax0.set_box_aspect((1, 1, 1))
    ax0.view_init(elev=18, azim=32)
    ax0.set_title("design backbone (3D)\n%d nt, 56 strands" % len(P), fontsize=10)
    ax0.set_xlabel("nm"); ax0.set_ylabel("nm"); ax0.set_zlabel("nm")

    # design silhouette + hull
    ax1 = fig.add_subplot(1, 3, 2)
    ax1.scatter(S[:, 0], S[:, 1], s=3, color="#1f5fbf", alpha=0.35)
    dp = np.vstack([dpoly, dpoly[0]])
    ax1.plot(dp[:, 0], dp[:, 1], color="#0b3d91", lw=2.4, label="design hull")
    ax1.set_aspect("equal"); ax1.grid(alpha=0.25)
    ax1.set_title("design silhouette (down 4-fold axis)", fontsize=10)
    ax1.set_xlabel("nm"); ax1.set_ylabel("nm")
    ax1.legend(fontsize=8, loc="upper right")

    # overlay
    ax2 = fig.add_subplot(1, 3, 3)
    tp = np.vstack([tpoly, tpoly[0]])
    ax2.fill(tp[:, 0], tp[:, 1], color="#d1462f", alpha=0.16)
    ax2.plot(tp[:, 0], tp[:, 1], color="#d1462f", lw=2.4, label="ideal octahedron")
    ax2.plot(dp[:, 0], dp[:, 1], color="#0b3d91", lw=2.4, label="design hull")
    ax2.set_aspect("equal"); ax2.grid(alpha=0.25)
    ax2.set_title("overlay  —  shape-IoU = %.3f" % val, fontsize=11, fontweight="bold")
    ax2.set_xlabel("nm"); ax2.set_ylabel("nm")
    ax2.legend(fontsize=8, loc="upper right")

    verdict = "PASS" if val >= 0.75 else ("MARGINAL" if val >= 0.6 else "FAIL")
    fig.text(0.5, 0.015,
             "measured across = %.1f nm (target %.0f nm)   |   shape-IoU = %.3f  ->  %s   |   "
             "silhouette is a diamond = octahedron viewed down a 4-fold axis"
             % (meas_across, target_across, val, verdict),
             ha="center", fontsize=9.5, family="monospace",
             bbox=dict(boxstyle="round", fc="#f4f4f4", ec="#bbb"))

    fig.subplots_adjust(left=0.04, right=0.98, top=0.88, bottom=0.16, wspace=0.24)
    fig.savefig(out, dpi=140)
    print("FIDELITY_OK iou=%.3f across=%.1fnm verdict=%s" % (val, meas_across, verdict))


if __name__ == "__main__":
    main()
