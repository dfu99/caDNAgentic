"""Named-polyhedron mesh library (pure Python, zero dependencies).

Self-contained port of the caDNAgentic polyhedron generators. Provides
vertex/face tables for the Platonic solids plus the cuboctahedron, suitable
for feeding faceted-wireframe DNA-origami pipelines (pyDAEDALUS-style .ply).

Public API
----------
polyhedron(kind, R=1.0) -> (V, F)
    V : list of [x, y, z] float vertices (scaled to circumradius R)
    F : list of vertex-index lists (triangles or polygons, CCW-consistent)
write_ply(kind, out_ply, R=1.0) -> out_ply
    Write an ASCII .ply whose topology is identical to the pyDAEDALUS
    reference for the given solid.

Covered kinds (with aliases):
    tetrahedron
    cube / hexahedron
    octahedron
    dodecahedron
    icosahedron
    cuboctahedron

Geometry note: vertex coordinates and face incidence tables are mathematical
facts about these solids (not copyrightable). The octahedron / cube /
tetrahedron / icosahedron are emitted analytically; the dodecahedron and
cuboctahedron tables were parsed from the pyDAEDALUS PLY_Files reference set
and embedded verbatim, then re-derived here as pure data.
"""

import math

__all__ = ["polyhedron", "write_ply", "validate", "KINDS"]

# ---------------------------------------------------------------------------
# Kind normalization
# ---------------------------------------------------------------------------

_ALIASES = {
    "tetrahedron": "tetrahedron",
    "tetra": "tetrahedron",
    "cube": "cube",
    "hexahedron": "cube",
    "octahedron": "octahedron",
    "octa": "octahedron",
    "dodecahedron": "dodecahedron",
    "dodeca": "dodecahedron",
    "icosahedron": "icosahedron",
    "icosa": "icosahedron",
    "cuboctahedron": "cuboctahedron",
    "cubocta": "cuboctahedron",
}

KINDS = ("tetrahedron", "cube", "octahedron", "dodecahedron",
         "icosahedron", "cuboctahedron")


def _canon(kind):
    k = str(kind).strip().lower()
    if k not in _ALIASES:
        raise ValueError(
            "polyhedra: unknown kind %r (known: %s)"
            % (kind, ", ".join(sorted(set(_ALIASES.values()))))
        )
    return _ALIASES[k]


# ---------------------------------------------------------------------------
# Embedded reference tables (parsed from pyDAEDALUS PLY_Files, unit circumradius)
# ---------------------------------------------------------------------------

# 04_dodecahedron.ply : 20 vertices, 12 pentagonal faces. Reference norms
# were ~1.07047; divided through here so the embedded data sits on the unit
# circumsphere and scales linearly with R.
_DODECA_CIRCUMR = 1.07047
_DODECA_V_RAW = [
    [0.0, 0.0, 1.07047], [0.71364, 0.0, 0.79788],
    [-0.35682, 0.618, 0.79788], [-0.35682, -0.618, 0.79788],
    [0.79788, 0.61803, 0.35682], [0.79788, -0.618, 0.35682],
    [-0.93417, 0.38197, 0.35682], [0.13629, 1.0, 0.35682],
    [0.13629, -1.0, 0.35682], [-0.93417, -0.38197, 0.35682],
    [0.93417, 0.38197, -0.35682], [0.93417, -0.38197, -0.35682],
    [-0.79788, 0.618, -0.35682], [-0.13629, 1.0, -0.35682],
    [-0.13629, -1.0, -0.35682], [-0.79788, -0.61803, -0.35682],
    [0.35682, 0.618, -0.79788], [0.35682, -0.618, -0.79788],
    [-0.71364, 0.0, -0.79788], [0.0, 0.0, -1.07047],
]
_DODECA_F = [
    [0, 1, 4, 7, 2], [0, 2, 6, 9, 3], [0, 3, 8, 5, 1],
    [1, 5, 11, 10, 4], [2, 7, 13, 12, 6], [3, 9, 15, 14, 8],
    [4, 10, 16, 13, 7], [5, 8, 14, 17, 11], [6, 12, 18, 15, 9],
    [10, 11, 17, 19, 16], [12, 13, 16, 19, 18], [14, 15, 18, 19, 17],
]

# 06_cuboctahedron.ply : 12 vertices, 14 faces (8 triangles + 6 squares).
# Reference norms were 1.1547 (== 2/sqrt(3)); divided through to unit circumradius.
_CUBOCTA_CIRCUMR = 1.1547
_CUBOCTA_V_RAW = [
    [0.0, 0.0, 1.1547], [1.0, 0.0, 0.57735],
    [0.333333, 0.942809, 0.57735], [-1.0, 0.0, 0.57735],
    [-0.333333, -0.942809, 0.57735], [1.0, 0.0, -0.57735],
    [0.666667, -0.942809, 0.0], [-0.666667, 0.942809, 0.0],
    [0.333333, 0.942809, -0.57735], [-1.0, 0.0, -0.57735],
    [-0.333333, -0.942809, -0.57735], [0.0, 0.0, -1.1547],
]
_CUBOCTA_F = [
    [0, 1, 2], [0, 3, 4], [1, 6, 5], [2, 8, 7],
    [3, 7, 9], [4, 10, 6], [5, 11, 8], [9, 11, 10],
    [0, 2, 7, 3], [0, 4, 6, 1], [1, 5, 8, 2],
    [3, 9, 10, 4], [5, 6, 10, 11], [7, 8, 11, 9],
]

_DODECA_V = [[x / _DODECA_CIRCUMR, y / _DODECA_CIRCUMR, z / _DODECA_CIRCUMR]
             for x, y, z in _DODECA_V_RAW]
_CUBOCTA_V = [[x / _CUBOCTA_CIRCUMR, y / _CUBOCTA_CIRCUMR, z / _CUBOCTA_CIRCUMR]
              for x, y, z in _CUBOCTA_V_RAW]


# ---------------------------------------------------------------------------
# Mesh construction (all normalized to circumradius R)
# ---------------------------------------------------------------------------

def polyhedron(kind, R=1.0):
    """Return (V, F) for a named polyhedron scaled to circumradius R.

    V is a list of [x, y, z] float lists; F is a list of vertex-index lists.
    Every vertex sits on the sphere of radius R (the circumsphere).
    """
    k = _canon(kind)

    if k == "octahedron":
        V = [[R, 0, 0], [-R, 0, 0], [0, R, 0], [0, -R, 0], [0, 0, R], [0, 0, -R]]
        F = [[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4],
             [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]]

    elif k == "tetrahedron":
        c = R / math.sqrt(3.0)  # circumradius of (+-c,+-c,+-c) corner is R
        V = [[c, c, c], [c, -c, -c], [-c, c, -c], [-c, -c, c]]
        F = [[0, 1, 2], [0, 3, 1], [0, 2, 3], [1, 3, 2]]

    elif k == "cube":
        c = R / math.sqrt(3.0)  # corner distance from origin == R
        V = [[x, y, z] for x in (-c, c) for y in (-c, c) for z in (-c, c)]
        F = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 2, 6, 4],
             [1, 5, 7, 3], [0, 4, 5, 1], [2, 3, 7, 6]]

    elif k == "icosahedron":
        phi = (1.0 + 5.0 ** 0.5) / 2.0
        s = R / math.sqrt(1.0 + phi * phi)
        base = [[-1, phi, 0], [1, phi, 0], [-1, -phi, 0], [1, -phi, 0],
                [0, -1, phi], [0, 1, phi], [0, -1, -phi], [0, 1, -phi],
                [phi, 0, -1], [phi, 0, 1], [-phi, 0, -1], [-phi, 0, 1]]
        V = [[x * s, y * s, z * s] for x, y, z in base]
        F = [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11],
             [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8],
             [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9],
             [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]]

    elif k == "dodecahedron":
        V = [[x * R, y * R, z * R] for x, y, z in _DODECA_V]
        F = [list(f) for f in _DODECA_F]

    elif k == "cuboctahedron":
        V = [[x * R, y * R, z * R] for x, y, z in _CUBOCTA_V]
        F = [list(f) for f in _CUBOCTA_F]

    else:  # pragma: no cover - _canon guarantees a known kind
        raise ValueError("polyhedra: unhandled kind %r" % kind)

    return V, F


# ---------------------------------------------------------------------------
# PLY output
# ---------------------------------------------------------------------------

def write_ply(kind, out_ply, R=1.0):
    """Write an ASCII .ply for `kind` and return the output path.

    Topology (vertex count, face count, edge incidence) is identical to the
    pyDAEDALUS reference for the same solid.
    """
    import os
    V, F = polyhedron(kind, R)
    d = os.path.dirname(out_ply)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(out_ply, "w") as fh:
        fh.write("ply\nformat ascii 1.0\n")
        fh.write("element vertex %d\n" % len(V))
        fh.write("property float32 x\nproperty float32 y\nproperty float32 z\n")
        fh.write("element face %d\n" % len(F))
        fh.write("property list uint8 int32 vertex_indices\n")
        fh.write("end_header\n")
        for v in V:
            fh.write("%.6f %.6f %.6f\n" % (v[0], v[1], v[2]))
        for fc in F:
            fh.write(("%d " % len(fc)) + " ".join(str(i) for i in fc) + "\n")
    return out_ply


# ---------------------------------------------------------------------------
# Topology validation
# ---------------------------------------------------------------------------

def validate(kind, R=1.0):
    """Return a dict with V/E/F counts, Euler characteristic and manifold flag.

    A closed 2-manifold has every edge shared by exactly two faces and
    Euler characteristic V - E + F == 2.
    """
    V, F = polyhedron(kind, R)
    edges = {}
    for f in F:
        n = len(f)
        for i in range(n):
            a, b = f[i], f[(i + 1) % n]
            e = (a, b) if a < b else (b, a)
            edges[e] = edges.get(e, 0) + 1
    E = len(edges)
    manifold = all(c == 2 for c in edges.values())
    chi = len(V) - E + len(F)
    return {"kind": _canon(kind), "V": len(V), "E": E, "F": len(F),
            "chi": chi, "manifold": manifold, "closed": manifold and chi == 2}


if __name__ == "__main__":
    _EXPECT = {
        "tetrahedron": (4, 6, 4), "cube": (8, 12, 6), "octahedron": (6, 12, 8),
        "dodecahedron": (20, 30, 12), "icosahedron": (12, 30, 20),
        "cuboctahedron": (12, 24, 14),
    }
    for _k in KINDS:
        r = validate(_k)
        ok = (r["V"], r["E"], r["F"]) == _EXPECT[_k] and r["closed"]
        print("%-14s V=%2d E=%2d F=%2d  chi=%d  manifold=%s  %s"
              % (_k, r["V"], r["E"], r["F"], r["chi"], r["manifold"],
                 "OK" if ok else "MISMATCH"))
