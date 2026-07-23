#!/usr/bin/env python3
"""PI 2026-07-13: the designs (except the cylinder) were the WRONG shape. Measure it the way the
PI said — project each design's 3D coordinates to a 2D side view, take the convex hull, and
compare that silhouette to the target shape's silhouette.

Proportion-fair: the target is fitted to the design's OWN measured height & radius, so a correct
cylinder of ANY length matches a rectangle (shape right, not a fixed template), while a half-dome
sphere still fails against a full circle. shape-IoU is the fidelity call; top/bottom symmetry is a
diagnostic (a cone is CORRECTLY asymmetric).

Run: python scripts/hull_fidelity.py [design_root]   (default /tmp/fidelity_ref)
"""
import os, sys, datetime, numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.path import Path
from scipy.spatial import ConvexHull
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODAY = datetime.date.today().isoformat()
DROOT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/fidelity_ref"
TAG = os.path.basename(DROOT.rstrip("/")).replace("fidelity_", "")   # 'ref' (half) or 'full'
SHAPES = ["sphere", "ellipsoid", "capsule", "cylinder", "cone"]


def load(oxdna):
    P = []
    for l in open(oxdna).read().splitlines()[3:]:
        p = l.split()
        if len(p) >= 3:
            try: P.append([float(p[0]), float(p[1]), float(p[2])])
            except Exception: pass
    return np.array(P)


def revolution_axis(Q):
    """Axis of revolution = covariance eigenvector whose eigenvalue is the outlier
    (prolate -> largest; oblate/dome -> smallest)."""
    w, V = np.linalg.eigh(np.cov(Q.T))
    ax = int(np.argmax(np.abs(w - np.median(w))))
    return V[:, ax], V[:, [i for i in range(3) if i != ax][0]]


# intended aspect that was REQUESTED from the emitter (so the target is the WHOLE shape at its
# intended proportions -- a half-dome is then correctly too short vs a full sphere).
INTENDED_ASPECT = {
    ("ref", "sphere"): 1.0, ("ref", "ellipsoid"): 2.2, ("ref", "capsule"): 3.0,
    ("ref", "cylinder"): 4.0, ("ref", "cone"): 2.0,
    ("full", "sphere"): 1.0, ("full", "ellipsoid"): 1.8, ("full", "capsule"): 1.0,
    ("full", "cylinder"): 3.0, ("full", "cone"): 1.8,
}


def side_silhouette(P):
    """Meridian (side) view: vertical v = revolution axis, horizontal h = a perp axis."""
    Q = P - P.mean(0)
    a, perp = revolution_axis(Q)
    return np.c_[Q @ perp, Q @ a]


def _bbox_center(S):
    S = S.copy()
    S[:, 0] -= (S[:, 0].max() + S[:, 0].min()) / 2
    S[:, 1] -= (S[:, 1].max() + S[:, 1].min()) / 2
    return S


def design_norm(dS):
    """Normalize the design silhouette by its own radius (max |h|) and center on its bbox, so
    height-per-radius is preserved -- a half-dome is then visibly too short."""
    return _bbox_center(dS / (np.abs(dS[:, 0]).max() or 1.0))


def target_unit(shape, aspect, base_sign=-1):
    """Ideal WHOLE silhouette, radius normalized to 1, height set by the intended aspect."""
    s = shape.lower()
    if "ellip" in s:
        z = np.linspace(-aspect, aspect, 130); r = np.sqrt(np.maximum(1 - (z / aspect) ** 2, 0))
    elif "cyl" in s or "tube" in s:
        z = np.linspace(-aspect / 2, aspect / 2, 110); r = np.ones_like(z)
    elif "capsule" in s:
        half = aspect / 2.0; z = np.linspace(-(half + 1), half + 1, 150)
        r = np.where(np.abs(z) <= half, 1.0, np.sqrt(np.maximum(1 - (np.abs(z) - half) ** 2, 0)))
    elif "cone" in s:
        z = np.linspace(0, aspect, 110); r = 1 - z / aspect            # base r=1 at z=0
        S = np.vstack([np.c_[r, z], np.c_[-r[::-1], z[::-1]]]); S = _bbox_center(S)
        if base_sign > 0: S[:, 1] *= -1                                # put the wide base on +v if asked
        return S
    else:                                                             # sphere (aspect 1)
        z = np.linspace(-1, 1, 110); r = np.sqrt(np.maximum(1 - z * z, 0))
    return _bbox_center(np.vstack([np.c_[r, z], np.c_[-r[::-1], z[::-1]]]))


def hull_poly(S):
    h = ConvexHull(S); return S[h.vertices]


def raster(poly, xs, ys):
    gx, gy = np.meshgrid(xs, ys)
    return Path(poly).contains_points(np.c_[gx.ravel(), gy.ravel()]).reshape(len(ys), len(xs))


def iou_sym(dP, tP):
    """IoU of design vs target hull (absolute frame), and design top/bottom symmetry."""
    xlo = min(dP[:, 0].min(), tP[:, 0].min()); xhi = max(dP[:, 0].max(), tP[:, 0].max())
    ylo = min(dP[:, 1].min(), tP[:, 1].min()); yhi = max(dP[:, 1].max(), tP[:, 1].max())
    m = 0.05 * max(xhi - xlo, yhi - ylo, 1e-6)
    xs = np.linspace(xlo - m, xhi + m, 260); ys = np.linspace(ylo - m, yhi + m, 260)
    A = raster(dP, xs, ys); B = raster(tP, xs, ys)
    iou = (A & B).sum() / max((A | B).sum(), 1)
    sym = (A & A[::-1]).sum() / max((A | A[::-1]).sum(), 1)
    return iou, sym


def shape_metrics(droot, shape, tag=None):
    """(n_points, shape-IoU, top/bottom-sym, design_hull, target_hull). Design normalized by its
    own radius; target = the WHOLE intended shape (intended aspect), also radius-1. A half-dome is
    then too short vs the full target -> low IoU. Both centered on their bbox for the overlay."""
    tag = tag or TAG
    dS = side_silhouette(load(os.path.join(droot, shape, "chimera.oxdna")))
    d = design_norm(dS)
    aspect = INTENDED_ASPECT.get((tag, shape), 2.0)
    base_sign = -1
    if "cone" in shape.lower():
        # a DNA cone is inherently apex-truncated (tiny rings can't route), so compare against a
        # triangle of the design's OWN height/radius -- fairly rewarding more taper, not a fixed tip.
        aspect = max((d[:, 1].max() - d[:, 1].min()) / (np.abs(d[:, 0]).max() or 1.0), 0.5)
        pos = np.abs(d[d[:, 1] > 0][:, 0]).max() if (d[:, 1] > 0).any() else 0
        neg = np.abs(d[d[:, 1] <= 0][:, 0]).max() if (d[:, 1] <= 0).any() else 0
        base_sign = 1 if pos >= neg else -1
    t = target_unit(shape, aspect, base_sign=base_sign)
    dP = hull_poly(d); tP = hull_poly(t)
    iou, sym = iou_sym(dP, tP)
    return len(dS), iou, sym, dP, tP


def main():
    fig, axes = plt.subplots(2, len(SHAPES), figsize=(3.0 * len(SHAPES), 6.4))
    print("shape       nt     shape-IoU  top/bot-sym  verdict")
    for i, shape in enumerate(SHAPES):
        try:
            n, iou, sym, dP, tP = shape_metrics(DROOT, shape)
        except Exception as e:
            print("%-10s  (missing/failed: %s)" % (shape, type(e).__name__)); continue
        verdict = "OK" if iou > 0.72 else "WRONG"
        print("%-10s %6d  %8.2f   %8.2f     %s" % (shape, n, iou, sym, verdict))
        col = "#c0392b" if verdict == "WRONG" else "#1e8449"
        for ax, poly, ttl, c in [(axes[0, i], dP, "%s DESIGN" % shape, col),
                                 (axes[1, i], tP, "%s TARGET" % shape, "#12335c")]:
            pc = np.vstack([poly, poly[:1]])
            ax.fill(pc[:, 0], pc[:, 1], color=c, alpha=0.25); ax.plot(pc[:, 0], pc[:, 1], color=c, lw=1.6)
            ax.set_aspect("equal"); ax.set_title(ttl, fontsize=9, weight="bold", color=c)
            ax.set_xticks([]); ax.set_yticks([])
        axes[0, i].set_xlabel("IoU %.2f · sym %.2f" % (iou, sym), fontsize=8, color=col)
    axes[0, 0].set_ylabel("as-DESIGNED\n(side silhouette hull)", fontsize=9, weight="bold")
    axes[1, 0].set_ylabel("TARGET\n(ideal, fitted to design dims)", fontsize=9, weight="bold")
    fig.suptitle("Convex-hull fidelity check (PI method) [%s]: design side-silhouette hull vs target (fitted to its dims)\n"
                 "verdict = shape-IoU > 0.72; symmetry is a diagnostic (a cone is correctly asymmetric)" % TAG.upper(),
                 fontsize=11, weight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    out = os.path.join(ROOT, "figures", "hull_fidelity_%s_%s.png" % (TAG, TODAY))
    fig.savefig(out, dpi=140); print("wrote", out)


if __name__ == "__main__":
    main()
