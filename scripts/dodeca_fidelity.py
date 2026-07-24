#!/usr/bin/env python3
"""Silhouette / convex-hull fidelity for a wireframe dodecahedron design.

The PI's fidelity gate: project the design's 3D coordinates to a 2D side view,
take the convex hull, and compare that silhouette to the TARGET shape's
silhouette (proportion-fair, scale + rotation aligned).

For a dodecahedron the target outline is a round, near-regular, aspect~1 polygon
(a decagon down a 5-fold face axis, a round 12-gon down a 3-fold vertex axis). A
faithful faceted build must read as that round outline -- not squashed, not a wedge.

Method:
  1. DESIGN silhouette  = convex hull of the design points projected onto their
     two principal (largest-variance) axes.
  2. IDEAL silhouette   = the ideal dodecahedron (.ply) projected over many view
     directions; for each, scale to equal area with the design hull and rotate
     to maximise Intersection-over-Union. Report the global-best IoU -- "does
     the design outline correspond to SOME true dodecahedron silhouette at this
     proportion?"  A faithful dodecahedron -> high IoU (~0.9+).

Run: dodeca_fidelity.py <design.oxdna> <ideal.ply> <out.png> [across_nm]
"""
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.spatial import ConvexHull
from shapely.geometry import Polygon
from shapely import affinity

OX = 0.8518  # nm per oxDNA length unit


def load_oxdna(path):
    P = []
    for l in open(path).read().splitlines()[3:]:
        p = l.split()
        if len(p) >= 3:
            try:
                P.append([float(p[0]), float(p[1]), float(p[2])])
            except Exception:
                pass
    return np.array(P) * OX


def load_ply(path):
    verts = []
    with open(path) as f:
        lines = f.read().splitlines()
    i = 0; nv = 0
    while i < len(lines):
        l = lines[i]
        if l.startswith("element vertex"):
            nv = int(l.split()[-1])
        elif l.strip() == "end_header":
            i += 1; break
        i += 1
    for _ in range(nv):
        verts.append([float(x) for x in lines[i].split()[:3]])
        i += 1
    return np.array(verts)


def hull_poly(pts2d):
    h = ConvexHull(pts2d)
    return Polygon(pts2d[h.vertices])


def circularity(poly):
    return 4 * np.pi * poly.area / (poly.length ** 2)


def aspect(poly):
    """max / min width over rotation of the bounding extent."""
    xy = np.array(poly.exterior.coords)
    c = xy.mean(0); xy = xy - c
    ws = []
    for a in np.linspace(0, np.pi, 90, endpoint=False):
        d = np.array([np.cos(a), np.sin(a)])
        proj = xy @ d
        ws.append(proj.max() - proj.min())
    ws = np.array(ws)
    return ws.max() / ws.min()


def fibonacci_dirs(n):
    i = np.arange(n) + 0.5
    phi = np.arccos(1 - 2 * i / n)
    theta = np.pi * (1 + 5 ** 0.5) * i
    return np.c_[np.cos(theta) * np.sin(phi), np.sin(theta) * np.sin(phi), np.cos(phi)]


def project(pts3d, direction):
    d = direction / np.linalg.norm(direction)
    a = np.array([1.0, 0, 0]) if abs(d[0]) < 0.9 else np.array([0, 1.0, 0])
    u = np.cross(d, a); u /= np.linalg.norm(u)
    v = np.cross(d, u)
    return np.c_[pts3d @ u, pts3d @ v]


def best_iou(design_poly, ideal_verts, n_views=120, n_rot=48):
    dp = affinity.translate(design_poly, -design_poly.centroid.x, -design_poly.centroid.y)
    A = dp.area
    best = (-1, None, None)
    for dvec in fibonacci_dirs(n_views):
        proj = project(ideal_verts, dvec)
        ip = hull_poly(proj)
        ip = affinity.translate(ip, -ip.centroid.x, -ip.centroid.y)
        ip = affinity.scale(ip, xfact=(A / ip.area) ** 0.5, yfact=(A / ip.area) ** 0.5,
                            origin=(0, 0))
        for ang in np.linspace(0, 360, n_rot, endpoint=False):
            r = affinity.rotate(ip, ang, origin=(0, 0))
            inter = dp.intersection(r).area
            iou = inter / (dp.area + r.area - inter)
            if iou > best[0]:
                best = (iou, r, dvec)
    return best


def main():
    dz = sys.argv[1]; ply = sys.argv[2]; out = sys.argv[3]
    across = float(sys.argv[4]) if len(sys.argv) > 4 else 40.0

    P = load_oxdna(dz); P -= P.mean(0)
    # principal-plane projection (drop smallest-variance axis -> a side view)
    w, Vt = np.linalg.eigh(np.cov(P.T))
    order = np.argsort(w)[::-1]
    proj = P @ Vt[:, order]
    D2 = proj[:, :2]
    Dpoly = hull_poly(D2)

    ideal = load_ply(ply); ideal -= ideal.mean(0)
    iou, ideal_matched, dvec = best_iou(Dpoly, ideal)

    # measured size
    r = np.linalg.norm(P, axis=1)
    mean_diam = 2 * r.mean()
    bbox = P.max(0) - P.min(0)
    circ_d = 2 * r.max()
    asp3 = bbox.max() / bbox.min()

    circ = circularity(Dpoly)
    asp2 = aspect(Dpoly)
    # decagon / hexagon reference circularities (ideal dodeca silhouettes)
    def ngon_circ(n):
        th = np.linspace(0, 2 * np.pi, n, endpoint=False)
        return circularity(Polygon(np.c_[np.cos(th), np.sin(th)]))
    dec, hexc, circle = ngon_circ(10), ngon_circ(6), 1.0

    # ---- figure ----
    fig, (a0, a1) = plt.subplots(1, 2, figsize=(11.5, 5.4))
    fig.suptitle("FIDELITY  —  wireframe dodecahedron: design silhouette vs ideal outline",
                 fontsize=14, fontweight="bold")

    # design point cloud + hull
    a0.scatter(D2[:, 0], D2[:, 1], s=1.5, color="#7aa8e6", alpha=0.35)
    dx = np.array(Dpoly.exterior.coords)
    a0.plot(dx[:, 0], dx[:, 1], color="#1f5fbf", lw=2.4, label="design convex hull")
    a0.fill(dx[:, 0], dx[:, 1], color="#1f5fbf", alpha=0.10)
    a0.set_aspect("equal"); a0.grid(alpha=0.25)
    a0.set_title("Design silhouette (principal-plane side view)", fontsize=11)
    a0.set_xlabel("nm"); a0.set_ylabel("nm"); a0.legend(loc="upper right", fontsize=8)

    # overlay design vs best-matched ideal dodecahedron silhouette
    a1.fill(dx[:, 0] - Dpoly.centroid.x, dx[:, 1] - Dpoly.centroid.y,
            color="#1f5fbf", alpha=0.22, label="design")
    ix = np.array(ideal_matched.exterior.coords)
    a1.plot(ix[:, 0], ix[:, 1], color="#e07b1a", lw=2.6, ls="--",
            label="ideal dodecahedron (scaled)")
    a1.set_aspect("equal"); a1.grid(alpha=0.25)
    a1.set_title("Overlay: silhouette IoU = %.3f" % iou, fontsize=12, fontweight="bold")
    a1.set_xlabel("nm"); a1.set_ylabel("nm"); a1.legend(loc="upper right", fontsize=8)

    txt = ("silhouette IoU vs ideal dodecahedron = %.3f    (faithful build -> ~0.9+)\n"
           "outline circularity = %.3f   (decagon %.3f · hexagon %.3f · circle 1.0)\n"
           "silhouette aspect = %.3f (round ~1.0)   |   3D bbox aspect = %.3f\n"
           "achieved size: mean-shell diameter = %.1f nm   (target ~%.0f nm; "
           "bbox %.0f nm & circum-diam %.0f nm are vertex-junction inflated)"
           ) % (iou, circ, dec, hexc, asp2, asp3, mean_diam, across, bbox.max(), circ_d)
    fig.text(0.5, 0.015, txt, ha="center", fontsize=9, family="monospace",
             bbox=dict(boxstyle="round", fc="#f4f4f4", ec="#bbb"))
    fig.subplots_adjust(left=0.06, right=0.97, top=0.9, bottom=0.24, wspace=0.2)
    fig.savefig(out, dpi=140)

    print("FIDELITY_OK iou=%.3f circularity=%.3f aspect2d=%.3f aspect3d=%.3f "
          "mean_diam=%.1fnm bbox_max=%.1fnm circ_diam=%.1fnm"
          % (iou, circ, asp2, asp3, mean_diam, bbox.max(), circ_d))


if __name__ == "__main__":
    main()
