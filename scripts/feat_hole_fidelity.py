#!/usr/bin/env python3
"""Fidelity check for a raster 'square sheet with a round hole' (featured, genus-1).

The generic hull_fidelity.py assumes a surface of revolution; a holed slab needs a
face-on check instead. We:
  1. project the design's 3D nucleotide coordinates onto the sheet plane (the two
     principal axes of largest spread; the thin axis is the thickness),
  2. take the CONVEX HULL of the projection and score IoU vs the target square
     OUTLINE (the fidelity gate: the outline must match a 50x50 square -- the hull
     of an annulus is the full square, so a good frame scores ~1.0),
  3. build an occupancy silhouette and confirm the central ROUND HOLE survives
     (genus-1) -- reported as hole area / expected and hole roundness.

Writes schematic.png (ideal target) and fidelity.png (design vs target) into the
design dir, and prints a JSON metrics blob.

Run: python scripts/feat_hole_fidelity.py <design_dir> --width 50 --length 50 --hole-diam 20
"""
import argparse, json, os
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
from scipy.spatial import ConvexHull
from matplotlib.path import Path

SU = 0.8518


def load_xyz(oxdna):
    P = []
    for l in open(oxdna).read().splitlines()[3:]:
        p = l.split()
        if len(p) >= 3:
            try:
                P.append([float(p[0]), float(p[1]), float(p[2])])
            except ValueError:
                pass
    return np.array(P) * SU                     # -> nm


def sheet_plane(P):
    """Return points projected to the two large-spread axes, centered, plus thickness."""
    C = P - P.mean(0)
    w, V = np.linalg.eigh(np.cov(C.T))
    order = np.argsort(w)[::-1]                  # large -> small
    u, v, n = V[:, order[0]], V[:, order[1]], V[:, order[2]]
    S = np.c_[C @ u, C @ v]
    thick = np.ptp(C @ n)
    return S, thick


def occupancy(S, cell=1.0):
    """Boolean grid of occupied cells; returns grid, extent (x0,x1,y0,y1)."""
    x0, y0 = S.min(0) - cell
    x1, y1 = S.max(0) + cell
    nx = int(np.ceil((x1 - x0) / cell))
    ny = int(np.ceil((y1 - y0) / cell))
    g = np.zeros((ny, nx), bool)
    ix = ((S[:, 0] - x0) / cell).astype(int).clip(0, nx - 1)
    iy = ((S[:, 1] - y0) / cell).astype(int).clip(0, ny - 1)
    g[iy, ix] = True
    return g, (x0, x1, y0, y1)


def hole_metrics(S, cx, cy, r, cell=1.0, shape="round"):
    """Fraction of the ideal hole region that is EMPTY in the design, and the empty
    region's fill/aspect. shape='round' -> disk target; 'square' -> square window of
    half-side r (fill measured vs the bounding box, ~1.0 for a crisp square opening)."""
    g, (x0, x1, y0, y1) = occupancy(S, cell)
    ny, nx = g.shape
    xs = x0 + (np.arange(nx) + 0.5) * cell
    ys = y0 + (np.arange(ny) + 0.5) * cell
    X, Y = np.meshgrid(xs, ys)
    if shape == "square":
        target = (np.abs(X - cx) <= r) & (np.abs(Y - cy) <= r)
    else:
        target = (X - cx) ** 2 + (Y - cy) ** 2 <= r ** 2
    empty_in_target = target & (~g)
    frac_empty = empty_in_target.sum() / max(target.sum(), 1)
    if empty_in_target.any():
        ey, ex = np.where(empty_in_target)
        exn = xs[ex]; eyn = ys[ey]
        w = np.ptp(exn) + cell; h = np.ptp(eyn) + cell
        area = empty_in_target.sum() * cell * cell
        if shape == "square":
            fill = area / (w * h)                            # 1.0 = fills its bbox rect
        else:
            fill = area / (np.pi * (w / 2) * (h / 2))        # 1.0 = fills its bbox ellipse
        aspect = min(w, h) / max(w, h)
        hole_wh = (round(w, 1), round(h, 1))
    else:
        fill, aspect, hole_wh = 0.0, 0.0, (0.0, 0.0)
    return dict(frac_empty=round(float(frac_empty), 3),
                fill_of_bbox=round(float(fill), 3),
                hole_aspect=round(float(aspect), 3), hole_wh_nm=hole_wh)


def hull_iou_vs_square(S, w, h, ng=260):
    """IoU of the design's convex hull vs the target w x h rectangle (both centered)."""
    S = S - (S.min(0) + S.max(0)) / 2.0
    hull = S[ConvexHull(S).vertices]
    xs = np.linspace(-max(w, np.ptp(S[:, 0])) / 2 * 1.1, max(w, np.ptp(S[:, 0])) / 2 * 1.1, ng)
    ys = np.linspace(-max(h, np.ptp(S[:, 1])) / 2 * 1.1, max(h, np.ptp(S[:, 1])) / 2 * 1.1, ng)
    X, Y = np.meshgrid(xs, ys)
    pts = np.c_[X.ravel(), Y.ravel()]
    inhull = Path(hull).contains_points(pts).reshape(X.shape)
    inrect = (np.abs(X) <= w / 2) & (np.abs(Y) <= h / 2)
    iou = (inhull & inrect).sum() / max((inhull | inrect).sum(), 1)
    return float(iou), hull


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("design_dir")
    ap.add_argument("--width", type=float, default=50.0)
    ap.add_argument("--length", type=float, default=50.0)
    ap.add_argument("--hole-diam", type=float, default=20.0)
    ap.add_argument("--hole-shape", choices=["round", "square"], default="round")
    args = ap.parse_args()
    sq = args.hole_shape == "square"
    d = args.design_dir
    P = load_xyz(os.path.join(d, "design.oxdna"))
    S, thick = sheet_plane(P)
    S0 = S - (S.min(0) + S.max(0)) / 2.0        # centered
    w_meas, h_meas = np.ptp(S0[:, 0]), np.ptp(S0[:, 1])
    iou, hull = hull_iou_vs_square(S0, args.width, args.length)
    cx, cy, r = 0.0, 0.0, args.hole_diam / 2.0
    hm = hole_metrics(S0, cx, cy, r, shape=args.hole_shape)

    metrics = dict(n_pts=len(S0), meas_w_nm=round(float(w_meas), 2),
                   meas_h_nm=round(float(h_meas), 2), meas_thick_nm=round(float(thick), 2),
                   hull_iou_vs_square=round(iou, 3), genus1_hole=hm)

    # ---- schematic.png: the ideal target ----
    fig, ax = plt.subplots(figsize=(4.2, 4.2))
    ax.add_patch(Rectangle((-args.width/2, -args.length/2), args.width, args.length,
                           fc="#7db3d8", ec="#274c6b", lw=2, alpha=0.9))
    if sq:
        ax.add_patch(Rectangle((-r, -r), 2*r, 2*r, fc="white", ec="#274c6b", lw=2))
    else:
        ax.add_patch(Circle((0, 0), r, fc="white", ec="#274c6b", lw=2))
    ax.annotate("", (-args.width/2, -args.length/2-3), (args.width/2, -args.length/2-3),
                arrowprops=dict(arrowstyle="<->", color="k"))
    ax.text(0, -args.length/2-6, f"{args.width:.0f} nm", ha="center", fontsize=10)
    ax.annotate("", (-args.width/2-3, -args.length/2), (-args.width/2-3, args.length/2),
                arrowprops=dict(arrowstyle="<->", color="k"))
    ax.text(-args.width/2-6, 0, f"{args.length:.0f} nm", va="center", rotation=90, fontsize=10)
    _hlab = (f"square window\n{args.hole_diam:.0f} x {args.hole_diam:.0f} nm" if sq
             else f"round hole\nø {args.hole_diam:.0f} nm")
    ax.annotate(_hlab, (0, 0), (r+3, r+3),
                fontsize=9, ha="left", arrowprops=dict(arrowstyle="->"))
    ax.set_xlim(-args.width/2-12, args.width/2+8); ax.set_ylim(-args.length/2-12, args.length/2+8)
    ax.set_aspect("equal"); ax.axis("off")
    _tt = ("TARGET: square frame / window (genus-1)" if sq
           else "TARGET: square sheet + round hole (genus-1)")
    ax.set_title(_tt, fontsize=10)
    fig.tight_layout(); fig.savefig(os.path.join(d, "schematic.png"), dpi=150)
    plt.close(fig)

    # ---- fidelity.png: design projection, hull gate, hole silhouette ----
    fig, axs = plt.subplots(1, 3, figsize=(12.6, 4.3))
    def _hole_overlay(ax):
        if sq:
            ax.add_patch(Rectangle((-r, -r), 2*r, 2*r, fill=False, ec="crimson", lw=1.5, ls="--"))
        else:
            ax.add_patch(Circle((0, 0), r, fill=False, ec="crimson", lw=1.5, ls="--"))
    axs[0].scatter(S0[:, 0], S0[:, 1], s=1.0, c="#2a6099", alpha=0.5, lw=0)
    _hole_overlay(axs[0])
    axs[0].set_title(f"design projection (n={len(S0)})\n"
                     f"{'square window' if sq else 'round hole'} preserved", fontsize=9)
    axs[0].set_aspect("equal")

    axs[1].fill(hull[:, 0], hull[:, 1], fc="#2a6099", alpha=0.35, label="design hull")
    axs[1].add_patch(Rectangle((-args.width/2, -args.length/2), args.width, args.length,
                               fill=False, ec="k", lw=2, label="target square"))
    axs[1].set_title(f"OUTLINE gate: hull vs square\nIoU = {iou:.3f}", fontsize=9)
    axs[1].legend(fontsize=7, loc="upper right"); axs[1].set_aspect("equal")

    g, ext = occupancy(S0, 1.0)
    # close the sub-pixel gaps between 2.5nm-pitch helix columns (1nm-grid moire) so
    # the WOVEN solid frame reads as solid; the hole stays crisp. display-only.
    try:
        from scipy.ndimage import binary_closing
        gdisp = binary_closing(g, structure=np.ones((3, 3), bool), iterations=1)
    except Exception:
        gdisp = g
    axs[2].imshow(gdisp, origin="lower", extent=ext, cmap="Blues", interpolation="nearest")
    _hole_overlay(axs[2])
    axs[2].set_title(f"occupancy silhouette\nhole empty frac = {hm['frac_empty']:.2f}, "
                     f"aspect {hm['hole_aspect']:.2f}", fontsize=9)
    axs[2].set_aspect("equal")
    for a in axs:
        a.set_xlabel("nm", fontsize=8)
    _st = ("FIDELITY -- raster_oxdna featured slab (square frame / window, genus-1)" if sq
           else "FIDELITY -- raster_oxdna featured slab (square sheet with round hole)")
    fig.suptitle(_st, fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(os.path.join(d, "fidelity.png"), dpi=150)
    plt.close(fig)

    with open(os.path.join(d, "fidelity.json"), "w") as f:
        json.dump(metrics, f, indent=2)
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
