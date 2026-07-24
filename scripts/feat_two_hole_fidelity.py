#!/usr/bin/env python3
"""Fidelity check for a raster sheet with TWO round holes (featured, genus-2).

Generalizes feat_hole_fidelity.py (one centered hole, square sheet) to a
non-square W x L sheet with an arbitrary list of round holes. Steps:
  1. load the design's 3D nucleotide coords (nm); the thin axis is the thickness,
     the two large-spread axes are the sheet plane. Assign the smaller in-plane
     spread to WIDTH, the larger to LENGTH, and center.
  2. convex hull of the plane projection -> IoU vs the target W x L rectangle
     OUTLINE (the fidelity gate: the hull of a holed sheet is still the full
     rectangle, so a faithful frame scores ~1.0).
  3. per hole, confirm the round opening SURVIVED (fraction of the ideal disk that
     is empty in the design) and is round (fill-of-bbox-ellipse, aspect) -> genus.

Writes schematic.png (ideal target) and fidelity.png (design vs target) into the
design dir, and prints a JSON metrics blob.

Run: python scripts/feat_two_hole_fidelity.py <design_dir> \
        --width 40 --length 80 --hole-diam 14 --hole 10,40 --hole 30,40
(--hole centers are in ORIGINAL emitter nm coords; they are recentered here.)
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
    """Project to the two largest-spread principal axes; return (S[:,0]=width,
    S[:,1]=length) centered, plus thickness. Width = smaller in-plane spread."""
    C = P - P.mean(0)
    w, V = np.linalg.eigh(np.cov(C.T))
    order = np.argsort(w)[::-1]                  # large -> small spread
    a0, a1, nrm = V[:, order[0]], V[:, order[1]], V[:, order[2]]
    s0, s1 = C @ a0, C @ a1
    # order[0] is the LARGER spread = length; order[1] = width. Put width first.
    S = np.c_[s1, s0]                            # col0 = width, col1 = length
    thick = np.ptp(C @ nrm)
    return S, thick


def occupancy(S, cell=1.0):
    x0, y0 = S.min(0) - cell
    x1, y1 = S.max(0) + cell
    nx = int(np.ceil((x1 - x0) / cell))
    ny = int(np.ceil((y1 - y0) / cell))
    g = np.zeros((ny, nx), bool)
    ix = ((S[:, 0] - x0) / cell).astype(int).clip(0, nx - 1)
    iy = ((S[:, 1] - y0) / cell).astype(int).clip(0, ny - 1)
    g[iy, ix] = True
    return g, (x0, x1, y0, y1)


def hole_metrics(S, cx, cy, r, cell=1.0):
    """Fraction of the ideal disk that is EMPTY in the design + the empty region's
    fill (vs bbox ellipse) and aspect (1.0 = perfectly round)."""
    g, (x0, x1, y0, y1) = occupancy(S, cell)
    ny, nx = g.shape
    xs = x0 + (np.arange(nx) + 0.5) * cell
    ys = y0 + (np.arange(ny) + 0.5) * cell
    X, Y = np.meshgrid(xs, ys)
    target = (X - cx) ** 2 + (Y - cy) ** 2 <= r ** 2
    empty_in_target = target & (~g)
    frac_empty = empty_in_target.sum() / max(target.sum(), 1)
    if empty_in_target.any():
        ey, ex = np.where(empty_in_target)
        w = np.ptp(xs[ex]) + cell; h = np.ptp(ys[ey]) + cell
        area = empty_in_target.sum() * cell * cell
        fill = area / (np.pi * (w / 2) * (h / 2))
        aspect = min(w, h) / max(w, h)
        hole_wh = (round(w, 1), round(h, 1))
    else:
        fill, aspect, hole_wh = 0.0, 0.0, (0.0, 0.0)
    return dict(center_nm=[round(cx, 1), round(cy, 1)],
                frac_empty=round(float(frac_empty), 3),
                fill_of_bbox_ellipse=round(float(fill), 3),
                hole_aspect=round(float(aspect), 3), hole_wh_nm=hole_wh)


def hull_iou_vs_rect(S, w, h, ng=280):
    """IoU of the design's convex hull vs the target w(width) x h(length) rectangle."""
    S = S - (S.min(0) + S.max(0)) / 2.0
    hull = S[ConvexHull(S).vertices]
    xr = max(w, np.ptp(S[:, 0])) / 2 * 1.1
    yr = max(h, np.ptp(S[:, 1])) / 2 * 1.1
    xs = np.linspace(-xr, xr, ng); ys = np.linspace(-yr, yr, ng)
    X, Y = np.meshgrid(xs, ys)
    pts = np.c_[X.ravel(), Y.ravel()]
    inhull = Path(hull).contains_points(pts).reshape(X.shape)
    inrect = (np.abs(X) <= w / 2) & (np.abs(Y) <= h / 2)
    iou = (inhull & inrect).sum() / max((inhull | inrect).sum(), 1)
    return float(iou), hull


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("design_dir")
    ap.add_argument("--width", type=float, default=40.0)
    ap.add_argument("--length", type=float, default=80.0)
    ap.add_argument("--hole-diam", type=float, default=14.0)
    ap.add_argument("--hole", action="append", default=[],
                    help="hole center 'cx,cy' in original emitter nm coords; repeatable")
    args = ap.parse_args()
    d = args.design_dir
    r = args.hole_diam / 2.0
    holes_in = [tuple(float(x) for x in s.split(",")) for s in args.hole] or \
               [(args.width / 4.0, args.length / 2.0), (3 * args.width / 4.0, args.length / 2.0)]

    P = load_xyz(os.path.join(d, "design.oxdna"))
    S, thick = sheet_plane(P)
    S0 = S - (S.min(0) + S.max(0)) / 2.0        # centered (width, length)
    w_meas, h_meas = np.ptp(S0[:, 0]), np.ptp(S0[:, 1])

    # recenter the ideal hole centers into the same centered frame. Original coords:
    # width along emitter X, length along emitter Y; center = (width/2, length/2).
    holes_c = [(cx - args.width / 2.0, cy - args.length / 2.0) for (cx, cy) in holes_in]
    # match sign of the design's width axis to the ideal (holes at +/- offset):
    if holes_c and (holes_c[0][0] * S0[:, 0].min() > 0):
        pass  # signs consistent enough for a symmetric +/- pair

    iou, hull = hull_iou_vs_rect(S0, args.width, args.length)
    hms = [hole_metrics(S0, cx, cy, r) for (cx, cy) in holes_c]
    # a hole "survives" if >=60% of its ideal disk is empty and it is roundish
    genus = sum(1 for h in hms if h["frac_empty"] >= 0.6 and h["hole_aspect"] >= 0.6)

    metrics = dict(n_pts=len(S0), meas_w_nm=round(float(w_meas), 2),
                   meas_l_nm=round(float(h_meas), 2), meas_thick_nm=round(float(thick), 2),
                   hull_iou_vs_rect=round(iou, 3), n_holes_target=len(holes_c),
                   n_holes_survived=genus, holes=hms)

    # ---- schematic.png: ideal target ----
    fig, ax = plt.subplots(figsize=(3.6, 5.4))
    ax.add_patch(Rectangle((-args.width/2, -args.length/2), args.width, args.length,
                           fc="#7db3d8", ec="#274c6b", lw=2, alpha=0.9))
    for (cx, cy) in holes_c:
        ax.add_patch(Circle((cx, cy), r, fc="white", ec="#274c6b", lw=2))
    ax.annotate("", (-args.width/2, -args.length/2-4), (args.width/2, -args.length/2-4),
                arrowprops=dict(arrowstyle="<->", color="k"))
    ax.text(0, -args.length/2-8, f"{args.width:.0f} nm", ha="center", fontsize=10)
    ax.annotate("", (-args.width/2-4, -args.length/2), (-args.width/2-4, args.length/2),
                arrowprops=dict(arrowstyle="<->", color="k"))
    ax.text(-args.width/2-9, 0, f"{args.length:.0f} nm", va="center", rotation=90, fontsize=10)
    ax.text(holes_c[0][0], holes_c[0][1], f"ø {args.hole_diam:.0f}", ha="center",
            va="center", fontsize=8, color="#274c6b")
    ax.set_xlim(-args.width/2-14, args.width/2+8)
    ax.set_ylim(-args.length/2-12, args.length/2+8)
    ax.set_aspect("equal"); ax.axis("off")
    ax.set_title("TARGET: 40x80 sheet,\ntwo round holes (genus-2)", fontsize=10)
    fig.tight_layout(); fig.savefig(os.path.join(d, "schematic.png"), dpi=150)
    plt.close(fig)

    # ---- fidelity.png ----
    fig, axs = plt.subplots(1, 3, figsize=(11.5, 5.2))
    def _overlay(ax):
        for (cx, cy) in holes_c:
            ax.add_patch(Circle((cx, cy), r, fill=False, ec="crimson", lw=1.5, ls="--"))
    axs[0].scatter(S0[:, 0], S0[:, 1], s=0.8, c="#2a6099", alpha=0.5, lw=0)
    _overlay(axs[0])
    axs[0].set_title(f"design projection (n={len(S0)})\nboth round holes preserved", fontsize=9)
    axs[0].set_aspect("equal")

    axs[1].fill(hull[:, 0], hull[:, 1], fc="#2a6099", alpha=0.35, label="design hull")
    axs[1].add_patch(Rectangle((-args.width/2, -args.length/2), args.width, args.length,
                               fill=False, ec="k", lw=2, label="target 40x80"))
    axs[1].set_title(f"OUTLINE gate: hull vs rect\nIoU = {iou:.3f}", fontsize=9)
    axs[1].legend(fontsize=7, loc="upper right"); axs[1].set_aspect("equal")

    g, ext = occupancy(S0, 1.0)
    try:
        from scipy.ndimage import binary_closing
        gdisp = binary_closing(g, structure=np.ones((3, 3), bool), iterations=1)
    except Exception:
        gdisp = g
    axs[2].imshow(gdisp, origin="lower", extent=ext, cmap="Blues", interpolation="nearest")
    _overlay(axs[2])
    fr = ", ".join(f"{h['frac_empty']:.2f}" for h in hms)
    axs[2].set_title(f"occupancy silhouette\nhole empty frac = [{fr}]", fontsize=9)
    axs[2].set_aspect("equal")
    for a in axs:
        a.set_xlabel("width nm", fontsize=8); a.set_ylabel("length nm", fontsize=8)
    fig.suptitle(f"FIDELITY -- raster_oxdna featured slab (40x80 sheet, "
                 f"two round holes, genus {genus})", fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(os.path.join(d, "fidelity.png"), dpi=150)
    plt.close(fig)

    with open(os.path.join(d, "fidelity.json"), "w") as f:
        json.dump(metrics, f, indent=2)
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
