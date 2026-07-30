"""Procedural target-geometry meshes — so the buildable set is NOT a hardcoded emitter enumeration.

Any surface of revolution (the emitter's own full_profile r(z)) or a named polyhedron can be turned
into a closed triangle-mesh .ply here, which the MESH backends (pyDAEDALUS / TALOS) can then route.
That is what lets a SoR shape fall back to a mesh method when DNAxiS fails, and lets a novel r(z)
be built without adding an emitter branch: the mesh is generated, not looked up.
"""
import os, math
import numpy as np


def _write_ply(path, V, F):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w") as f:
        f.write("ply\nformat ascii 1.0\n")
        f.write("element vertex %d\nproperty float x\nproperty float y\nproperty float z\n" % len(V))
        f.write("element face %d\nproperty list uchar int vertex_index\nend_header\n" % len(F))
        for v in V:
            f.write("%.5f %.5f %.5f\n" % (v[0], v[1], v[2]))
        for fc in F:
            f.write(("%d " % len(fc)) + " ".join(map(str, fc)) + "\n")
    return path


def _icosphere(n_sub=2):
    """Unit geodesic sphere (subdivided icosahedron), returned as (V, F). Edges are near-uniform and
    there is NO pole singularity — unlike a UV/lat-long mesh, whose vanishing pole rings create the
    zero-length edges that blow up the native A-trail placement. Edge count ~ 30*4^n_sub."""
    from . import polyhedra
    V, F = polyhedra.polyhedron("icosahedron", 1.0)
    V = [[float(a), float(b), float(c)] for a, b, c in V]
    for _ in range(int(n_sub)):
        mid, newF = {}, []

        def _m(a, b):
            k = (a, b) if a < b else (b, a)
            if k in mid:
                return mid[k]
            p = [(V[a][i] + V[b][i]) * 0.5 for i in range(3)]
            n = math.sqrt(p[0] * p[0] + p[1] * p[1] + p[2] * p[2]) or 1.0
            V.append([p[0] / n, p[1] / n, p[2] / n])       # project the midpoint back to the sphere
            mid[k] = len(V) - 1
            return mid[k]

        for a, b, c in F:
            ab, bc, ca = _m(a, b), _m(b, c), _m(c, a)
            newF += [[a, ab, ca], [b, bc, ab], [c, ca, bc], [ab, bc, ca]]
        F = newF
    return V, F


def sor_ply(shape, out_ply, R=1.0, aspect=1.0, exponent=2.0, n_sub=1, **_legacy):
    """Turn any surface of revolution (full_profile r(z)) into a well-conditioned CLOSED triangle mesh
    for the native wireframe engine — no per-shape code, no repo dependency.

    Every shape is built by DEFORMING A GEODESIC SPHERE (subdivided icosahedron): a vertex's latitude
    maps to a height parameter and its planar radius to r(z). This keeps edges near-uniform and
    pole-singularity-free — a lat/long UV mesh's collapsing pole rings otherwise make zero-length edges
    that drive the A-trail placement to NaN, and its shrinking rings make a 40x edge-length spread that
    balloons the nt count. Open profiles (nonzero rim radius: cone / paraboloid / tube) are CLOSED with
    a flat cap at each open end — mapped from the corresponding polar zone of the sphere — so the result
    is a genuine closed 2-manifold with the same silhouette as the open surface. n_sub sets the
    resolution (edge count ~ 30*4^n_sub)."""
    from .geom_profiles import full_profile      # in-package r(z) engine (no repo dependency)
    r_of_z, z_hi, z_lo = full_profile(shape, R, aspect, exponent)
    r_lo = max(float(r_of_z(z_lo)), 0.0)
    r_hi = max(float(r_of_z(z_hi)), 0.0)
    open_lo = r_lo > 0.08 * R
    open_hi = r_hi > 0.08 * R
    CAP = 0.35                                              # latitude fraction each flat cap occupies
    s_lo = -1.0 + (CAP if open_lo else 0.0)
    s_hi = 1.0 - (CAP if open_hi else 0.0)
    V0, F = _icosphere(n_sub)
    V = []
    for (x, y, zs) in V0:
        rho = math.hypot(x, y)
        if zs < s_lo:                                       # flat base cap at z_lo (open low rim)
            z = z_lo
            rr = r_lo * (zs + 1.0) / (s_lo + 1.0)
        elif zs > s_hi:                                     # flat cap at z_hi (open high rim)
            z = z_hi
            rr = r_hi * (1.0 - zs) / (1.0 - s_hi)
        else:                                               # lateral surface of revolution
            t = (zs - s_lo) / (s_hi - s_lo) if s_hi > s_lo else 0.5
            z = z_lo + t * (z_hi - z_lo)
            rr = max(float(r_of_z(z)), 0.0)
        V.append((rr * x / rho, rr * y / rho, z) if rho > 1e-9 else (0.0, 0.0, z))
    return _write_ply(out_ply, V, F)


def polyhedron_ply(kind, out_ply, R=1.0):
    """A named polyhedron mesh, generated in-package (pure Python, no GPL PLY copy). The platonic set
    is analytic; the dodecahedron and cuboctahedron carry exact vertex/face tables embedded verbatim
    from the reference (see caddna_harness.polyhedra). Raises ValueError for an unknown solid — no
    silent icosahedron substitution."""
    from . import polyhedra
    return polyhedra.write_ply(kind, out_ply, R=R)
