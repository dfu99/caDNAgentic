"""Procedural target-geometry meshes — so the buildable set is NOT a hardcoded emitter enumeration.

Any surface of revolution (the emitter's own full_profile r(z)) or a named polyhedron can be turned
into a closed triangle-mesh .ply here, which the MESH backends (pyDAEDALUS / TALOS) can then route.
That is what lets a SoR shape fall back to a mesh method when DNAxiS fails, and lets a novel r(z)
be built without adding an emitter branch: the mesh is generated, not looked up.
"""
import os, sys, math
import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.environ.get("CADDNA_REPO") or os.path.dirname(_HERE)
_EMIT = os.path.join(_ROOT, "experiments", "chimera_v0")
if _EMIT not in sys.path:
    sys.path.insert(0, _EMIT)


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


def sor_ply(shape, out_ply, R=1.0, aspect=1.0, exponent=2.0, n_z=18, n_th=20, cap=True):
    """Revolve the emitter's OWN full_profile r(z) into a closed UV triangle mesh. Works for ANY
    surface of revolution the profile engine supports — no per-shape code. Poles are capped so the
    mesh is a closed 2-manifold (what the mesh routers require)."""
    from emit_hemisphere_dnaxis import full_profile
    r_of_z, z_hi, z_lo = full_profile(shape, R, aspect, exponent)
    zs = np.linspace(z_lo, z_hi, n_z)
    th = np.linspace(0, 2 * math.pi, n_th, endpoint=False)
    V, ring_start = [], []
    for z in zs:
        r = max(float(r_of_z(z)), 1e-6)
        ring_start.append(len(V))
        for t in th:
            V.append((r * math.cos(t), r * math.sin(t), float(z)))
    F = []
    for i in range(n_z - 1):
        a, b = ring_start[i], ring_start[i + 1]
        for j in range(n_th):
            j2 = (j + 1) % n_th
            F.append([a + j, a + j2, b + j2])
            F.append([a + j, b + j2, b + j])
    if cap:
        # cap the two poles with a center vertex + a triangle fan
        for ring, zc in ((0, z_lo), (n_z - 1, z_hi)):
            c = len(V); V.append((0.0, 0.0, float(zc)))
            s = ring_start[ring]
            for j in range(n_th):
                j2 = (j + 1) % n_th
                F.append([c, s + j2, s + j] if ring == 0 else [c, s + j, s + j2])
    return _write_ply(out_ply, V, F)


def polyhedron_ply(kind, out_ply, R=1.0):
    """A named polyhedron mesh. Reuses the pinned pyDAEDALUS PLY library for the platonic/Archimedean
    set (a real, correct mesh — NOT the generate._write_polyhedron_ply icosa-substitution bug), and
    falls back to the emitter's tetra/cube/octa/icosa generator for the basics."""
    lib = os.path.join(_ROOT, ".repos", "pyDAEDALUS", "PLY_Files")
    aliases = {"tetrahedron": "01_tetrahedron", "cube": "02_cube", "hexahedron": "02_cube",
               "octahedron": "03_octahedron", "dodecahedron": "04_dodecahedron",
               "icosahedron": "05_icosahedron", "cuboctahedron": "06_cuboctahedron"}
    key = kind.lower()
    if key in aliases:
        src = os.path.join(lib, aliases[key] + ".ply")
        if os.path.exists(src):
            import shutil
            os.makedirs(os.path.dirname(os.path.abspath(out_ply)), exist_ok=True)
            shutil.copy(src, out_ply)
            return out_ply
    # fall back to the emitter's own generator (octa/cube/tetra/icosa) — honest, no silent substitution
    from generate import _write_polyhedron_ply  # noqa
    if key not in ("octahedron", "cube", "tetrahedron", "icosahedron"):
        raise ValueError("no mesh available for polyhedron %r (add a .ply to the library)" % kind)
    _write_polyhedron_ply(out_ply, key, R)
    return out_ply
