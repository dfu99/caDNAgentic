"""2D planar glyph wireframe — the PERDIX principle, native and in-package.

PERDIX designs a 2D/planar DNA-origami wireframe from a flat outline. Here that outline is a character
glyph: a font vector outline (matplotlib's bundled DejaVu Sans — no font files, no external tool) is
filled with a uniform interior grid and Delaunay-triangulated into a planar (z=0) triangle mesh whose
EDGES are the wireframe members. The native A-trail engine (route/) then routes it exactly as it routes
a closed mesh — the doubled-edge Eulerian cover works for an open/planar mesh too (doubling makes every
vertex even-degree regardless of boundary). Holes (A, D) and concave strokes (N, T) are handled by the
even-odd fill of the glyph path. This is the `boundary="open"` delta the closed-mesh port left as next.

Uniform interior grid ONLY (no boundary resampling): mixing near-coincident boundary+grid points made
tiny edges that blew the emit scale up (a glyph came out at millions of nt); a uniform grid keeps edges
near-uniform and the structure at a sane size.
"""
import numpy as np


def _glyph_path(char, size=1.0):
    from matplotlib.textpath import TextPath
    from matplotlib.font_manager import FontProperties
    return TextPath((0, 0), str(char), size=size, prop=FontProperties(family="DejaVu Sans", weight="bold"))


def glyph_mesh(char, grid=20):
    """A character -> a planar (z=0) triangle mesh (verts, faces) conforming to the glyph outline."""
    from scipy.spatial import Delaunay
    tp = _glyph_path(char)
    v = tp.vertices
    lo = v.min(0); hi = v.max(0); s = float(max(hi - lo)) or 1.0
    nx_ = max(6, int(round(grid * (hi[0] - lo[0]) / s)))
    ny_ = max(6, int(round(grid * (hi[1] - lo[1]) / s)))
    gx, gy = np.meshgrid(np.linspace(lo[0], hi[0], nx_), np.linspace(lo[1], hi[1], ny_))
    P = np.c_[gx.ravel(), gy.ravel()]
    P = P[tp.contains_points(P)]                              # keep grid points inside the glyph
    if len(P) < 4:
        raise ValueError("glyph %r too thin at grid=%d" % (char, grid))
    tri = Delaunay(P)
    F = [[int(i) for i in smp] for smp in tri.simplices if tp.contains_point(P[smp].mean(0))]
    if not F:
        raise ValueError("glyph %r produced no interior triangles" % char)
    V = P - (P.max(0) + P.min(0)) / 2.0
    V = V / (np.abs(V).max() or 1.0)                          # centered unit box, planar
    return np.c_[V, np.zeros(len(V))].tolist(), F


def glyph_ply(char, out_ply, grid=20):
    from .proc_mesh import _write_ply
    V, F = glyph_mesh(char, grid=grid)
    return _write_ply(out_ply, V, F)


def glyph_raster(char, n=56):
    """Occupancy grid (n x n) of the FILLED glyph, in a centroid + max-radius (rotation-invariant)
    normalized frame — the target the 2D footprint-fidelity gate matches the design against."""
    tp = _glyph_path(char)
    v = tp.vertices; lo = v.min(0); hi = v.max(0)
    f = np.linspace(0, 1, 90)
    gx, gy = np.meshgrid(lo[0] + f * (hi[0] - lo[0]), lo[1] + f * (hi[1] - lo[1]))
    S = np.c_[gx.ravel(), gy.ravel()]
    S = S[tp.contains_points(S)]                              # filled-area sample
    c = S.mean(0); rad = float(np.linalg.norm(S - c, axis=1).max()) or 1.0
    xs = np.linspace(-1, 1, n); rx, ry = np.meshgrid(xs, xs)
    Pw = np.c_[rx.ravel(), ry.ravel()] * rad + c
    return tp.contains_points(Pw).reshape(n, n)
