"""Convex-hull silhouette IoU fidelity primitives (self-contained port).

The PI's shape-fidelity method: project a design's 3D oxDNA coordinates to a 2D side
(meridian) view, take the convex hull of that silhouette, and IoU it against the target
shape's silhouette. The target is fitted to the design's OWN measured height & radius, so
proportion — not absolute size — is what is judged: a correct cylinder of any length matches
its rectangle, while a half-dome sphere still fails against a full circle. shape-IoU is the
fidelity call; top/bottom symmetry is a diagnostic (a cone is CORRECTLY asymmetric).

This module is the in-package, dependency-free port of the validated reference primitives
(originally scripts/hull_fidelity.py, committed 2026-07-13). It exposes exactly the geometry
primitives the fidelity gates import — with identical numeric behavior — and carries no
dependence on the surrounding repo layout.

Public API (identical semantics to the reference):
    load(oxdna_path)            -> Nx3 float array of coordinates
    side_silhouette(loaded)     -> Nx2 meridian-view silhouette
    design_norm(sil)            -> radius-normalized, bbox-centered silhouette
    hull_poly(pts2d)            -> convex-hull vertex polygon
    iou_sym(polyA, polyB)       -> (shape-IoU, top/bottom-symmetry)
    target_unit(shape, aspect, base_sign=-1) -> ideal WHOLE silhouette, radius-normalized
"""
import numpy as np
from matplotlib.path import Path
from scipy.spatial import ConvexHull

__all__ = ["load", "side_silhouette", "design_norm", "hull_poly", "iou_sym", "target_unit"]


def load(oxdna):
    """Read an .oxdna configuration file into an Nx3 array of the leading 3 columns per line.

    Skips the 3-line header (timestep / box / energy) exactly as the reference does, and
    tolerates malformed lines."""
    P = []
    for l in open(oxdna).read().splitlines()[3:]:
        p = l.split()
        if len(p) >= 3:
            try:
                P.append([float(p[0]), float(p[1]), float(p[2])])
            except Exception:
                pass
    return np.array(P)


def revolution_axis(Q):
    """Axis of revolution = covariance eigenvector whose eigenvalue is the outlier
    (prolate -> largest; oblate/dome -> smallest)."""
    w, V = np.linalg.eigh(np.cov(Q.T))
    ax = int(np.argmax(np.abs(w - np.median(w))))
    return V[:, ax], V[:, [i for i in range(3) if i != ax][0]]


def side_silhouette(P):
    """Meridian (side) view: vertical v = revolution axis, horizontal h = a perp axis."""
    with np.errstate(divide="ignore", over="ignore", invalid="ignore"):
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
        z = np.linspace(-aspect, aspect, 130)
        r = np.sqrt(np.maximum(1 - (z / aspect) ** 2, 0))
    elif "cyl" in s or "tube" in s:
        z = np.linspace(-aspect / 2, aspect / 2, 110)
        r = np.ones_like(z)
    elif "capsule" in s:
        half = aspect / 2.0
        z = np.linspace(-(half + 1), half + 1, 150)
        r = np.where(np.abs(z) <= half, 1.0, np.sqrt(np.maximum(1 - (np.abs(z) - half) ** 2, 0)))
    elif "cone" in s:
        z = np.linspace(0, aspect, 110)
        r = 1 - z / aspect                                             # base r=1 at z=0
        S = np.vstack([np.c_[r, z], np.c_[-r[::-1], z[::-1]]])
        S = _bbox_center(S)
        if base_sign > 0:
            S[:, 1] *= -1                                              # put the wide base on +v if asked
        return S
    else:                                                             # sphere (aspect 1)
        z = np.linspace(-1, 1, 110)
        r = np.sqrt(np.maximum(1 - z * z, 0))
    return _bbox_center(np.vstack([np.c_[r, z], np.c_[-r[::-1], z[::-1]]]))


def hull_poly(S):
    h = ConvexHull(S)
    return S[h.vertices]


def raster(poly, xs, ys):
    gx, gy = np.meshgrid(xs, ys)
    return Path(poly).contains_points(np.c_[gx.ravel(), gy.ravel()]).reshape(len(ys), len(xs))


def iou_sym(dP, tP):
    """IoU of design vs target hull (absolute frame), and design top/bottom symmetry."""
    xlo = min(dP[:, 0].min(), tP[:, 0].min())
    xhi = max(dP[:, 0].max(), tP[:, 0].max())
    ylo = min(dP[:, 1].min(), tP[:, 1].min())
    yhi = max(dP[:, 1].max(), tP[:, 1].max())
    m = 0.05 * max(xhi - xlo, yhi - ylo, 1e-6)
    xs = np.linspace(xlo - m, xhi + m, 260)
    ys = np.linspace(ylo - m, yhi + m, 260)
    A = raster(dP, xs, ys)
    B = raster(tP, xs, ys)
    iou = (A & B).sum() / max((A | B).sum(), 1)
    sym = (A & A[::-1]).sum() / max((A | A[::-1]).sum(), 1)
    return iou, sym
