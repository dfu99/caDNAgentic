"""
geom_v0.py — Geometric mock-up of chimeric sphere + dodecahedron.

This is a pure-geometry placeholder, NOT a real DNA design yet. It lets us
visualize the target shape and check that the equator interface is sane
before committing to scaffold routing in cadnano JSON.

Outputs:
  renders/chimera_v0_<timestamp>.png — 3D matplotlib scatter
"""

import argparse
import datetime as dt
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401
from mpl_toolkits.mplot3d.art3d import Poly3DCollection


PHI = (1 + math.sqrt(5)) / 2  # Golden ratio — used for dodecahedron vertices

PENTAGON_CIRCUMRADIUS_FACTOR = 1.0 / (2.0 * math.sin(math.pi / 5.0))  # L * this = circumradius
DECAGON_CIRCUMRADIUS_FACTOR = 1.0 / (2.0 * math.sin(math.pi / 10.0))  # L * this = decagon circumR


def _build_adjacency(verts, edge_nm):
    n = len(verts)
    adj = [[] for _ in range(n)]
    tol = 0.05 * edge_nm
    for i in range(n):
        for j in range(i + 1, n):
            if abs(np.linalg.norm(verts[i] - verts[j]) - edge_nm) < tol:
                adj[i].append(j)
                adj[j].append(i)
    return adj


def _dfs_face(adj, path, target):
    """Find 5-cycle back to target via DFS."""
    curr = path[-1]
    prev = path[-2] if len(path) >= 2 else None
    if len(path) == 5:
        return path[:] if target in adj[curr] else None
    for nxt in adj[curr]:
        if nxt == prev:
            continue
        if nxt == target and len(path) < 4:
            continue
        if nxt in path[:-1] and nxt != target:
            continue
        path.append(nxt)
        result = _dfs_face(adj, path, target)
        if result is not None:
            return result
        path.pop()
    return None


def find_bottom_face(verts, edge_nm):
    """Return 5 vertex indices forming the pentagonal face with smallest mean z."""
    adj = _build_adjacency(verts, edge_nm)
    faces = []
    seen = set()
    for start in range(len(verts)):
        for second in adj[start]:
            result = _dfs_face(adj, [start, second], start)
            if result is not None:
                key = tuple(sorted(result))
                if key not in seen:
                    seen.add(key)
                    faces.append(result)
    if not faces:
        return list(range(5))
    return min(faces, key=lambda f: np.mean(verts[f, 2]))


def _rotation_matrix(a, b):
    """Rotation matrix that rotates unit vector a onto unit vector b."""
    a = np.array(a, dtype=float)
    b = np.array(b, dtype=float)
    a /= np.linalg.norm(a)
    b /= np.linalg.norm(b)
    v = np.cross(a, b)
    c = float(np.dot(a, b))
    if abs(c + 1.0) < 1e-8:
        perp = np.array([1.0, 0.0, 0.0]) if abs(a[0]) < 0.9 else np.array([0.0, 1.0, 0.0])
        v = np.cross(a, perp)
        v /= np.linalg.norm(v)
        return 2.0 * np.outer(v, v) - np.eye(3)
    s = np.linalg.norm(v)
    if s < 1e-10:
        return np.eye(3)
    kmat = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + kmat + kmat @ kmat * (1.0 - c) / (s * s)


def orient_face_down(verts, edge_nm):
    """Rotate+translate dodecahedron so its bottom pentagonal face sits flat at z=0."""
    face_idx = find_bottom_face(verts, edge_nm)
    face_verts = verts[face_idx]
    # Face normal via cross product of two edge vectors
    v0, v1, v2 = face_verts[0], face_verts[1], face_verts[2]
    normal = np.cross(v1 - v0, v2 - v0)
    normal /= np.linalg.norm(normal)
    # Ensure normal points downward (toward -z) — if it points up, flip
    centroid = face_verts.mean(axis=0)
    dodec_center = verts.mean(axis=0)
    if np.dot(centroid - dodec_center, normal) > 0:
        normal = -normal  # face normal points away from center; invert to get outward
    # Actually we want outward normal pointing down, so flip if it points up
    if normal[2] > 0:
        normal = -normal
    rot = _rotation_matrix(normal, np.array([0.0, 0.0, -1.0]))
    rotated = (rot @ verts.T).T
    # Translate so face center is at z=0
    face_z = rotated[face_idx, 2].mean()
    rotated[:, 2] -= face_z
    return rotated, face_idx


def hemisphere_helix_positions(radius_nm=30.0, ring_spacing_nm=2.5):
    """Sample helix positions on the bottom hemisphere as DNAxiS rings.

    Each ring is a horizontal circle at constant z. Ring radius shrinks
    from the equator (r=R, z=0) to the south pole (r=0, z=-R).

    Returns: list of (x,y,z) helix positions, plus list of ring radii.
    """
    positions = []
    rings = []
    n_rings = max(1, int(round(radius_nm / ring_spacing_nm)))
    for i in range(n_rings + 1):
        z = -radius_nm + i * ring_spacing_nm
        if z > 0:
            break
        r = math.sqrt(max(0.0, radius_nm**2 - z**2))
        # Number of helices around this ring; ~2.6 nm spacing per helix
        n_hel = max(1, int(round(2 * math.pi * r / 2.6))) if r > 0 else 1
        for k in range(n_hel):
            theta = 2 * math.pi * k / max(1, n_hel)
            positions.append((r * math.cos(theta), r * math.sin(theta), z))
        rings.append((z, r, n_hel))
    return np.array(positions), rings


def dodecahedron_vertices(edge_nm=21.0):
    """Standard regular dodecahedron — 20 vertices.

    Edge length is set by scaling the canonical phi-based coordinates.
    Returns: (20, 3) array of vertex positions.
    """
    a, b = 1.0, PHI
    inv = 1.0 / PHI
    raw = []
    for x in (-1, 1):
        for y in (-1, 1):
            for z in (-1, 1):
                raw.append((x * a, y * a, z * a))
    for x in (-inv, inv):
        for y in (-b, b):
            raw.append((0, x, y))
            raw.append((x, y, 0))
            raw.append((y, 0, x))
    raw = np.unique(np.round(np.array(raw), 6), axis=0)
    # Canonical edge length for these coords is 2/phi
    canonical_edge = 2.0 / PHI
    scale = edge_nm / canonical_edge
    return raw * scale


def dodecahedron_edges(verts, edge_nm):
    """Return list of (i,j) index pairs that are dodecahedron edges."""
    n = len(verts)
    edges = []
    tol = 0.05 * edge_nm
    for i in range(n):
        for j in range(i + 1, n):
            d = np.linalg.norm(verts[i] - verts[j])
            if abs(d - edge_nm) < tol:
                edges.append((i, j))
    return edges


def filter_open_dome(verts, edge_nm, cutoff_fraction=0.65):
    """Keep the lower 3 vertex layers of a face-down dodecahedron.

    The full dodecahedron (face-down) has 4 vertex layers at z≈0, z1, z2, z3.
    cutoff_fraction=0.65 retains layers 0, 1, 2 (15 vertices, 20 edges):
      L0 (base pentagon, z=0)  — 5V, degree 3
      L1 (middle ring)         — 5V, degree 3
      L2 (upper ring, open)    — 5V, degree 2 (one edge cut per vertex)
    This 3-layer "open dome" has a proper connected mesh and saves ~33% scaffold
    bp vs the full dodecahedron (20E vs 30E).

    Returns: filtered vertex array (new indices), boolean keep mask.
    """
    max_z = verts[:, 2].max()
    cutoff = max_z * cutoff_fraction + 0.01 * edge_nm
    keep = verts[:, 2] <= cutoff
    return verts[keep], keep


def geodesic_dome_v1_vertices_and_edges(edge_nm: float):
    """Equilateral pentagonal pyramid — V1 geodesic cap (6V, 10E).

    All 10 edges have length edge_nm (5 base-ring + 5 lateral).
    Base pentagon sits at z=0; apex is above at z=h.
    Topology: 6 odd-degree vertices → 3 Chinese-Postman extra traversals.
    """
    R_base = edge_nm * PENTAGON_CIRCUMRADIUS_FACTOR
    h = math.sqrt(max(0.0, edge_nm**2 - R_base**2))
    verts = []
    for k in range(5):
        theta = 2.0 * math.pi * k / 5
        verts.append([R_base * math.cos(theta), R_base * math.sin(theta), 0.0])
    verts.append([0.0, 0.0, h])  # apex (index 5)
    verts = np.array(verts)
    edges = [(k, (k + 1) % 5) for k in range(5)]   # base ring
    edges += [(k, 5) for k in range(5)]              # lateral to apex
    bottom_face_idx = [0, 1, 2, 3, 4]
    return verts, edges, bottom_face_idx


def geodesic_v2_dome_vertices_and_edges(edge_nm: float):
    """Pentagonal antiprism + apex — V2 geodesic dome (11V, 25E).

    Three layers, all edges exactly equal to edge_nm:
      - Bottom pentagon (z=0):  5V — interface ring, same circumradius as V1
      - Middle pentagon (z=h1): 5V — rotated π/5, same radius; antiprism geometry
      - Apex (z=h2):            1V

    Vertex degrees:
      bottom  5V → degree 4 (2 ring + 2 lateral)  — even
      middle  5V → degree 5 (2 ring + 2 lateral + 1 apex) — odd
      apex    1V → degree 5 — odd
    → 6 odd-degree vertices → 3 Chinese-Postman extra traversals.
    """
    R = edge_nm * PENTAGON_CIRCUMRADIUS_FACTOR  # circumradius of each pentagon ring

    # Middle ring height: distance from base vertex k to mid vertex k (rotated π/5)
    # equals edge_nm when both pentagons have the same circumradius R.
    # dist² = R² + R² - 2R²cos(π/5) + h1² = edge_nm²
    h1 = math.sqrt(max(0.0, edge_nm ** 2 - 2.0 * R ** 2 * (1.0 - math.cos(math.pi / 5))))

    # Apex height: distance from mid vertex to apex = edge_nm
    # dist² = R² + (h2-h1)² = edge_nm²
    h2 = h1 + math.sqrt(max(0.0, edge_nm ** 2 - R ** 2))

    verts = []
    for k in range(5):
        theta = 2.0 * math.pi * k / 5
        verts.append([R * math.cos(theta), R * math.sin(theta), 0.0])
    for k in range(5):
        theta = 2.0 * math.pi * k / 5 + math.pi / 5  # rotated π/5
        verts.append([R * math.cos(theta), R * math.sin(theta), h1])
    verts.append([0.0, 0.0, h2])  # apex, index 10
    verts = np.array(verts)

    edges = []
    edges += [(k, (k + 1) % 5) for k in range(5)]                  # bottom ring
    edges += [(k, 5 + k) for k in range(5)]                         # base → mid k
    edges += [(k, 5 + (k + 4) % 5) for k in range(5)]              # base → mid k-1
    edges += [(5 + k, 5 + (k + 1) % 5) for k in range(5)]          # middle ring
    edges += [(5 + k, 10) for k in range(5)]                        # mid → apex

    return verts, edges, [0, 1, 2, 3, 4]


def geodesic_v3_decagonal_vertices_and_edges(edge_nm: float):
    """Decagonal antiprism + apex — V3 geodesic dome (21V, 50E).

    Four layers, all edges exactly equal to edge_nm:
      - Bottom decagon (z=0):  10V — interface ring, circumradius = L/DECAGON_CIRCUMRADIUS
      - Middle decagon (z=h1): 10V — rotated π/10, same radius; antiprism geometry
      - Apex (z=h2):             1V

    This uses a 10-fold interface instead of 5-fold, doubling the number of
    top-ring helices that participate in the interface for radii where n_hel
    is divisible by 10 (e.g. R=25nm → n_hel=60).

    Vertex degrees:
      bottom  10V → degree 4 (2 ring + 2 lateral)  — even
      middle  10V → degree 5 (2 ring + 2 lateral + 1 apex) — odd
      apex     1V → degree 10 — even
    → 10 odd-degree vertices → 5 Chinese-Postman extra traversals.

    Interface: bottom 10 vertices (indices 0–9) match top-ring helices.
    """
    R = edge_nm * DECAGON_CIRCUMRADIUS_FACTOR  # circumradius of each decagon ring

    # Middle ring height: lateral edge = edge_nm between base k and mid k (rotated π/10)
    # dist² = 2*R²*(1 - cos(π/10)) + h1²  = edge_nm²
    h1 = math.sqrt(max(0.0, edge_nm ** 2 - 2.0 * R ** 2 * (1.0 - math.cos(math.pi / 10))))

    # Apex height: dist from mid vertex to apex = edge_nm
    # dist² = R² + (h2-h1)² = edge_nm²
    h2 = h1 + math.sqrt(max(0.0, edge_nm ** 2 - R ** 2))

    verts = []
    for k in range(10):
        theta = 2.0 * math.pi * k / 10
        verts.append([R * math.cos(theta), R * math.sin(theta), 0.0])
    for k in range(10):
        theta = 2.0 * math.pi * k / 10 + math.pi / 10  # rotated π/10
        verts.append([R * math.cos(theta), R * math.sin(theta), h1])
    verts.append([0.0, 0.0, h2])  # apex, index 20
    verts = np.array(verts)

    edges = []
    edges += [(k, (k + 1) % 10) for k in range(10)]                   # bottom ring
    edges += [(k, 10 + k) for k in range(10)]                          # base → mid k
    edges += [(k, 10 + (k + 9) % 10) for k in range(10)]              # base → mid k-1
    edges += [(10 + k, 10 + (k + 1) % 10) for k in range(10)]         # middle ring
    edges += [(10 + k, 20) for k in range(10)]                         # mid → apex

    return verts, edges, list(range(10))  # bottom_face_idx = 0..9


def geodesic_v4_cupola_vertices_and_edges(edge_nm: float):
    """Pentagonal cupola (J5 Johnson solid) — V4 geodesic cap (15V, 25E).

    Bottom: regular decagon (z=0), circumradius = L * DECAGON_CIRCUMRADIUS_FACTOR.
    Top: regular pentagon (z=h), circumradius = L * PENTAGON_CIRCUMRADIUS_FACTOR.
    Lateral: 10 edges — each top vertex (10+k) connects to decagon vertices 2k and 2k+1.

    All 25 edges have length edge_nm.  This uses the same 10-fold decagonal
    interface as V3 (decagonal antiprism), but has far fewer edges (25 vs 50).
    With 5 Chinese-Postman extra traversals (10 odd-degree bottom vertices),
    total scaffold traversals = 30 vs 55 for V3, roughly halving the wireframe
    scaffold budget and allowing larger R to fit in M13.

    Topology: 15V, 25E.  Degrees: 10 bottom = 3 (odd), 5 top = 4 (even).
    → 10 odd-degree vertices → 5 Chinese-Postman extra traversals.
    """
    R_dec = edge_nm * DECAGON_CIRCUMRADIUS_FACTOR
    R_pent = edge_nm * PENTAGON_CIRCUMRADIUS_FACTOR

    # t_0 at angle π/10, b_0 at angle 0; lateral edge length = edge_nm determines h.
    # h² = edge_nm² − |t_0_xy − b_0_xy|²
    h = math.sqrt(max(0.0,
        edge_nm ** 2
        - (R_dec - R_pent * math.cos(math.pi / 10)) ** 2
        - (R_pent * math.sin(math.pi / 10)) ** 2
    ))

    verts = []
    for k in range(10):
        theta = 2.0 * math.pi * k / 10
        verts.append([R_dec * math.cos(theta), R_dec * math.sin(theta), 0.0])
    for k in range(5):
        theta = 2.0 * math.pi * k / 5 + math.pi / 10  # rotated π/10 above decagon
        verts.append([R_pent * math.cos(theta), R_pent * math.sin(theta), h])
    verts = np.array(verts)

    edges = []
    edges += [(k, (k + 1) % 10) for k in range(10)]          # decagon ring
    edges += [(10 + k, 10 + (k + 1) % 5) for k in range(5)]  # pentagon ring
    edges += [(10 + k, 2 * k) for k in range(5)]              # top k → bottom 2k
    edges += [(10 + k, 2 * k + 1) for k in range(5)]          # top k → bottom 2k+1

    return verts, edges, list(range(10))  # bottom_face_idx = decagon vertices 0..9


def geodesic_v5_elongated_cupola_vertices_and_edges(edge_nm: float):
    """Elongated pentagonal cupola (J20 Johnson solid) — V5 geodesic cap (20V, 35E).

    J20 = J5 (pentagonal cupola) + pentagonal prism glued at the top pentagon.
    Uses the same 10-fold decagonal base interface as V3/V4, with 35 structural
    edges (between V4's 25 and V3's 50).

    Layers:
      Layer 0: decagon base (z=0)  — 10 vertices, circumradius = L * DECAGON_CIRCUMRADIUS_FACTOR
      Layer 1: pentagon (z=h_cup) — 5 vertices, circumradius = L * PENTAGON_CIRCUMRADIUS_FACTOR
      Layer 2: pentagon (z=h_cup + L) — 5 vertices, same angles as layer 1 (prism top)

    Edges (35 total):
      10 decagon ring + 10 cupola lateral (10+k → 2k, 2k+1) + 5 layer-1 ring
      + 5 prism lateral (10+k → 15+k) + 5 layer-2 ring

    Vertex degrees:
      Bottom decagon (10V) → degree 3 (odd)
      Layer-1 pentagon (5V) → degree 5 (odd)
      Layer-2 pentagon (5V) → degree 3 (odd)
    → 20 odd vertices → 10 Chinese-Postman extra traversals → 45 total traversals.

    Topology: 20V, 35E.
    """
    R_dec = edge_nm * DECAGON_CIRCUMRADIUS_FACTOR
    R_pent = edge_nm * PENTAGON_CIRCUMRADIUS_FACTOR

    # Cupola height (same formula as V4): lateral edge from decagon vertex k to
    # layer-1 vertex (10 + k//2) must have length edge_nm.
    h_cup = math.sqrt(max(0.0,
        edge_nm ** 2
        - (R_dec - R_pent * math.cos(math.pi / 10)) ** 2
        - (R_pent * math.sin(math.pi / 10)) ** 2
    ))

    # Layer-2 sits exactly L above layer-1 (prism lateral edge = edge_nm,
    # and both pentagons have the same circumradius → horizontal offset = 0).
    h_prism = h_cup + edge_nm

    verts = []
    # Layer 0: decagon
    for k in range(10):
        theta = 2.0 * math.pi * k / 10
        verts.append([R_dec * math.cos(theta), R_dec * math.sin(theta), 0.0])
    # Layer 1: pentagon (rotated π/10 above decagon, cupola geometry)
    for k in range(5):
        theta = 2.0 * math.pi * k / 5 + math.pi / 10
        verts.append([R_pent * math.cos(theta), R_pent * math.sin(theta), h_cup])
    # Layer 2: pentagon (same angles as layer 1, prism top)
    for k in range(5):
        theta = 2.0 * math.pi * k / 5 + math.pi / 10
        verts.append([R_pent * math.cos(theta), R_pent * math.sin(theta), h_prism])
    verts = np.array(verts)

    edges = []
    edges += [(k, (k + 1) % 10) for k in range(10)]          # decagon ring
    edges += [(10 + k, 2 * k) for k in range(5)]              # cupola: top k → bottom 2k
    edges += [(10 + k, 2 * k + 1) for k in range(5)]          # cupola: top k → bottom 2k+1
    edges += [(10 + k, 10 + (k + 1) % 5) for k in range(5)]  # layer-1 pentagon ring
    edges += [(10 + k, 15 + k) for k in range(5)]             # prism laterals
    edges += [(15 + k, 15 + (k + 1) % 5) for k in range(5)]  # layer-2 pentagon ring

    return verts, edges, list(range(10))  # bottom_face_idx = decagon vertices 0..9


def geodesic_v6_rotunda_vertices_and_edges(edge_nm: float):
    """Pentagonal rotunda (J6 Johnson solid) — V6 geodesic cap (20V, 35E).

    J6 = bottom half of icosidodecahedron, cut at the equatorial decagon.
    Three vertex layers above the decagonal base:

      Layer 0: decagon base (z=0)  — 10V, circumradius = L × DECAGON_CIRCUMRADIUS_FACTOR
      Layer 1: middle pentagon (z=h_M) — 5V, circumradius ≈ 1.376L
      Layer 2: top pentagon (z=h_T)   — 5V, circumradius = L × PENTAGON_CIRCUMRADIUS_FACTOR

    Geometry derived from the icosidodecahedron (all 30 ID vertices at circumradius L×φ).
    All 35 edges have length edge_nm.

    Vertex degrees:
      Decagon base (10V) → degree 3 (odd)
      Middle ring  ( 5V) → degree 4 (even)
      Top ring     ( 5V) → degree 4 (even)
    → 10 odd vertices → 5 Chinese-Postman extra traversals → 40 total.

    Advantages over V5 (J20, also 20V/35E):
      - 5 fewer CP traversals (40 vs 45), saving ~one edge-length of scaffold.
      - Rounded dome profile rather than flat-topped prism — better visual chimera match.
    """
    R_dec = edge_nm * DECAGON_CIRCUMRADIUS_FACTOR   # = edge_nm * PHI

    # All icosidodecahedron vertices lie at circumradius = edge_nm * PHI.
    # Use this to solve for the middle-ring geometry analytically.
    PHI_loc = (1.0 + math.sqrt(5.0)) / 2.0
    circ_sq = (edge_nm * PHI_loc) ** 2   # = edge_nm^2 * PHI^2

    # Middle ring (M):  R_M^2 + h_M^2 = circ_sq
    #   D-M edge constraint gives R_M = edge_nm*(2*PHI^2-1)/(2*PHI*cos(pi/10))
    cos18 = math.cos(math.pi / 10.0)
    R_mid = edge_nm * (2.0 * PHI_loc ** 2 - 1.0) / (2.0 * PHI_loc * cos18)
    h_mid = math.sqrt(max(0.0, circ_sq - R_mid ** 2))

    # Top ring (T):  R_T^2 + h_T^2 = circ_sq
    R_top = edge_nm * PENTAGON_CIRCUMRADIUS_FACTOR
    h_top = math.sqrt(max(0.0, circ_sq - R_top ** 2))

    verts = []
    # Layer 0: decagon (10 vertices)
    for k in range(10):
        theta = 2.0 * math.pi * k / 10.0
        verts.append([R_dec * math.cos(theta), R_dec * math.sin(theta), 0.0])
    # Layer 1: middle pentagon (5 vertices, angle offset π/10 above decagon midpoints)
    for k in range(5):
        theta = 2.0 * math.pi * k / 5.0 + math.pi / 10.0
        verts.append([R_mid * math.cos(theta), R_mid * math.sin(theta), h_mid])
    # Layer 2: top pentagon (5 vertices, angle offset 3π/10)
    for k in range(5):
        theta = 2.0 * math.pi * k / 5.0 + 3.0 * math.pi / 10.0
        verts.append([R_top * math.cos(theta), R_top * math.sin(theta), h_top])
    verts = np.array(verts)

    # Indices: decagon = 0..9, middle = 10..14, top = 15..19
    edges = []
    edges += [(k, (k + 1) % 10) for k in range(10)]          # decagon ring
    edges += [(2 * k, 10 + k) for k in range(5)]              # D_{2k} → M_k
    edges += [(2 * k + 1, 10 + k) for k in range(5)]          # D_{2k+1} → M_k
    edges += [(10 + k, 15 + k) for k in range(5)]             # M_k → T_k
    edges += [(10 + k, 15 + (k - 1) % 5) for k in range(5)]  # M_k → T_{k-1}
    edges += [(15 + k, 15 + (k + 1) % 5) for k in range(5)]  # top pentagon ring

    return verts, edges, list(range(10))  # bottom_face_idx = decagon vertices 0..9


def geodesic_v6_extended_1_vertices_and_edges(edge_nm: float):
    """V6 pentagonal rotunda (J6) + pentagonal pyramid apex cap — 21V, 40E.

    Extends V6 by capping the top pentagon (layer 2) with a single apex vertex,
    forming five equilateral triangular faces above the top ring.  The apex sits
    at height h_apex = sqrt(edge_nm^2 - R_top^2) above the top pentagon center.

    Vertex degrees (relative to V6 base):
      Decagon base (10V) → degree 3 (odd)   [unchanged from V6]
      Middle ring  ( 5V) → degree 4 (even)  [unchanged from V6]
      Top ring     ( 5V) → degree 5 (odd)   [was 4 in V6; +1 apex edge each]
      Apex         ( 1V) → degree 5 (odd)
    → 10 + 5 + 1 = 16 odd vertices → 8 Chinese-Postman extra traversals
    → 40 + 8 = 48 total scaffold traversals (vs 40 for V6).

    Adding the apex closes the open top pentagon into a dome, improving visual
    sphericity and providing a fully enclosed polyhedral cap.

    Topology: 21V, 40E.
    """
    verts, edges, bottom_face_idx = geodesic_v6_rotunda_vertices_and_edges(edge_nm)

    R_top = edge_nm * PENTAGON_CIRCUMRADIUS_FACTOR
    h_top = float(verts[15, 2])  # z-coordinate of top pentagon (all 5 share it)
    h_apex = math.sqrt(max(0.0, edge_nm ** 2 - R_top ** 2))

    apex = np.array([[0.0, 0.0, h_top + h_apex]])
    verts_ext = np.vstack([verts, apex])  # apex index = 20

    apex_idx = len(verts)  # 20
    edges_ext = edges + [(15 + k, apex_idx) for k in range(5)]

    return verts_ext, edges_ext, bottom_face_idx


def geodesic_v7_decagonal_antiprism_vertices_and_edges(edge_nm: float):
    """Pure decagonal antiprism band — V7 geodesic cap (20V, 40E, 0 CP extra).

    Two decagonal rings (no apex) connected by lateral antiprism edges.
    Every vertex has degree 4 (even) → the graph is ALREADY EULERIAN.
    This is the only top-structure in V1–V7 with zero Chinese-Postman extra
    traversals; the scaffold threads each DX-tile edge exactly once.

    Layers:
      Layer 0: decagon base (z=0)  — 10V, circumradius = L × DECAGON_CIRCUMRADIUS_FACTOR
      Layer 1: decagon top  (z=h1) — 10V, same radius, rotated π/10 (antiprism)

    Edges (40 total):
      10 bottom ring + 10 lateral (k→10+k) + 10 lateral (k→10+(k-1)%10) + 10 top ring

    Vertex degrees: every vertex degree = 4 (2 ring + 2 lateral) — all even.
    → 0 odd-degree vertices → 0 Chinese-Postman extra traversals.
    → 40 total scaffold traversals (same as V6 J6 rotunda), but NO repeat edges.

    Topology: 20V, 40E.
    """
    R = edge_nm * DECAGON_CIRCUMRADIUS_FACTOR

    # Lateral edge length = edge_nm between bottom_k and top_k (rotated π/10).
    # dist² = 2R²(1 - cos(π/10)) + h1² = edge_nm²  (same geometry as V3 middle ring)
    h1 = math.sqrt(max(0.0, edge_nm ** 2 - 2.0 * R ** 2 * (1.0 - math.cos(math.pi / 10))))

    verts = []
    for k in range(10):
        theta = 2.0 * math.pi * k / 10
        verts.append([R * math.cos(theta), R * math.sin(theta), 0.0])
    for k in range(10):
        theta = 2.0 * math.pi * k / 10 + math.pi / 10  # rotated π/10 (antiprism)
        verts.append([R * math.cos(theta), R * math.sin(theta), h1])
    verts = np.array(verts)

    edges = []
    edges += [(k, (k + 1) % 10) for k in range(10)]               # bottom ring
    edges += [(k, 10 + k) for k in range(10)]                      # lateral k→mid k
    edges += [(k, 10 + (k + 9) % 10) for k in range(10)]          # lateral k→mid k-1
    edges += [(10 + k, 10 + (k + 1) % 10) for k in range(10)]     # top ring

    return verts, edges, list(range(10))  # bottom_face_idx = decagon vertices 0..9


def geodesic_v8_pentagonal_antiprism_vertices_and_edges(edge_nm: float):
    """Pure pentagonal antiprism band — V8 geodesic cap (10V, 20E, 0 CP extra).

    5-fold analogue of V7 (which uses a 10-fold decagonal antiprism band).
    Two pentagonal rings (no apex) connected by lateral antiprism edges.
    Every vertex has degree 4 (even) → the graph is ALREADY EULERIAN.
    Completes the 2×2 matrix: {5-fold, 10-fold} × {with apex, without apex}.

    V2 (5-fold, with apex):    11V, 25E, 3 CP extra → euler_quality = 0.893
    V8 (5-fold, without apex): 10V, 20E, 0 CP extra → euler_quality = 1.000
    V3 (10-fold, with apex):   21V, 50E, 5 CP extra → euler_quality = 0.909
    V7 (10-fold, without apex): 20V, 40E, 0 CP extra → euler_quality = 1.000

    Layers:
      Layer 0: pentagon base (z=0) — 5V, circumradius = L × PENTAGON_CIRCUMRADIUS_FACTOR
      Layer 1: pentagon top  (z=h) — 5V, same radius, rotated π/5 (antiprism geometry)

    Edges (20 total):
      5 bottom ring + 5 lateral (k→5+k) + 5 lateral (k→5+(k-1)%5) + 5 top ring

    Vertex degrees: every vertex degree = 4 (2 ring + 2 lateral) — all even.
    → 0 odd-degree vertices → 0 Chinese-Postman extra traversals.
    → 20 total scaffold traversals (half of V7's 40), NO repeat edges.

    Key advantage over V2: at small R where L_opt ≈ 14.28nm (DAEDALUS minimum),
    V8's euler_quality=1.0 beats V2's 0.893 with lower scaffolding overhead.

    Topology: 10V, 20E.
    """
    R = edge_nm * PENTAGON_CIRCUMRADIUS_FACTOR

    # Lateral edge length = edge_nm between bottom_k and top_k (rotated π/5).
    # dist² = 2R²(1 - cos(π/5)) + h² = edge_nm²  (same geometry as V2 middle ring)
    h = math.sqrt(max(0.0, edge_nm ** 2 - 2.0 * R ** 2 * (1.0 - math.cos(math.pi / 5))))

    verts = []
    for k in range(5):
        theta = 2.0 * math.pi * k / 5
        verts.append([R * math.cos(theta), R * math.sin(theta), 0.0])
    for k in range(5):
        theta = 2.0 * math.pi * k / 5 + math.pi / 5  # rotated π/5 (antiprism)
        verts.append([R * math.cos(theta), R * math.sin(theta), h])
    verts = np.array(verts)

    edges = []
    edges += [(k, (k + 1) % 5) for k in range(5)]              # bottom ring
    edges += [(k, 5 + k) for k in range(5)]                     # lateral k→top k
    edges += [(k, 5 + (k + 4) % 5) for k in range(5)]          # lateral k→top k-1
    edges += [(5 + k, 5 + (k + 1) % 5) for k in range(5)]      # top ring

    return verts, edges, list(range(5))  # bottom_face_idx = pentagon vertices 0..4


def _chinese_postman_augment(edges, verts):
    """Add minimum-weight duplicate edges so every vertex has even degree.

    Uses greedy nearest-neighbour pairing of odd-degree vertices — sufficient
    for small graphs like the V3 decagonal antiprism (21V/50E, 10 odd verts).
    Returns augmented edge list (original + duplicates).
    """
    from collections import Counter
    degree: Counter = Counter()
    for u, v in edges:
        degree[u] += 1
        degree[v] += 1
    odd = [v for v, d in degree.items() if d % 2 == 1]
    aug = list(edges)
    rem = list(odd)
    while len(rem) >= 2:
        u = rem.pop(0)
        dists = [np.linalg.norm(verts[u] - verts[w]) for w in rem]
        j = int(np.argmin(dists))
        v = rem.pop(j)
        aug.append((u, v))
    return aug


def _find_euler_circuit(edges, n_verts):
    """Hierholzer's algorithm for an Euler circuit on an undirected multigraph.

    Requires all vertices to have even degree (call _chinese_postman_augment
    first if needed).  Returns an ordered list of vertex indices.
    """
    from collections import defaultdict, deque
    adj = defaultdict(list)
    n_edges = len(edges)
    edge_used = [False] * n_edges
    for idx, (u, v) in enumerate(edges):
        adj[u].append([v, idx])
        adj[v].append([u, idx])

    ptr = defaultdict(int)
    # Start from a vertex with edges
    start = next((v for v in range(n_verts) if adj[v]), 0)
    stack = [start]
    circuit: deque = deque()

    while stack:
        v = stack[-1]
        advanced = False
        while ptr[v] < len(adj[v]):
            nbr, eidx = adj[v][ptr[v]]
            ptr[v] += 1
            if not edge_used[eidx]:
                edge_used[eidx] = True
                stack.append(nbr)
                advanced = True
                break
        if not advanced:
            circuit.appendleft(stack.pop())

    return list(circuit)


def _draw_euler_scaffold(ax, verts, circuit, n_original_edges, lw=3.0, alpha=0.75):
    """Draw the Euler circuit as a rainbow ribbon on top of the wireframe.

    Edges that are Chinese-Postman repeats (index >= n_original_edges) are
    drawn as dashed red lines to distinguish them from true structural edges.
    """
    cmap = plt.cm.plasma
    n_steps = len(circuit) - 1
    # Track which step used each edge pair so we can detect CP repeats.
    # We infer CP repeats by counting times each unordered pair appears.
    from collections import Counter
    pair_count: Counter = Counter()
    for s in range(n_steps):
        u, v = circuit[s], circuit[s + 1]
        pair_count[tuple(sorted((u, v)))] += 1

    drawn_count: Counter = Counter()
    for step in range(n_steps):
        u, v = circuit[step], circuit[step + 1]
        key = tuple(sorted((u, v)))
        drawn_count[key] += 1
        is_repeat = drawn_count[key] > 1  # second traversal of the same edge
        t = step / max(1, n_steps - 1)
        color = cmap(t)
        ls = "--" if is_repeat else "-"
        ax.plot(
            [verts[u, 0], verts[v, 0]],
            [verts[u, 1], verts[v, 1]],
            [verts[u, 2], verts[v, 2]],
            color=color if not is_repeat else "#cc0000",
            lw=lw, alpha=alpha, linestyle=ls, zorder=8,
        )


def _interface_connector_color(dist_3d_nm: float) -> str:
    """Map 3D helix-to-vertex distance to a connector color.

    < 2 nm  → green  (short ssDNA loop, easily bridgeable)
    2–5 nm  → orange (medium adapter needed)
    > 5 nm  → red    (long adapter, structurally costly)
    """
    if dist_3d_nm < 2.0:
        return "#2ca02c"   # green
    if dist_3d_nm < 5.0:
        return "#ff7f0e"   # orange
    return "#d62728"       # red


def _draw_chimera_panel(ax, hemi_pts, dodec, edges, bottom_face_idx,
                        radius_nm, edge_nm, title_prefix=""):
    """Draw one chimera panel onto ax (shared by render and render_comparison)."""
    pent_circumradius = edge_nm * PENTAGON_CIRCUMRADIUS_FACTOR
    mismatch_nm = abs(radius_nm - pent_circumradius)

    n_iface = len(bottom_face_idx)  # 5-fold or 10-fold depending on variant

    # Split top ring into interface helices (n_iface, connect to wireframe) and orphaned.
    top_z = hemi_pts[:, 2].max()
    top_mask = hemi_pts[:, 2] >= top_z - 0.1
    non_top_mask = ~top_mask
    top_pts = hemi_pts[top_mask]

    base_verts_xy = dodec[list(bottom_face_idx)][:, :2]  # (n_iface, 2)

    # For each wireframe base vertex, find the nearest top-ring helix (by XY proximity).
    assigned = {}  # wireframe vertex index → top-ring helix index
    for vi, pv in enumerate(base_verts_xy):
        dists = np.linalg.norm(top_pts[:, :2] - pv, axis=1)
        assigned[vi] = int(np.argmin(dists))

    iface_hel_indices = list(set(assigned.values()))
    iface_pts = top_pts[iface_hel_indices]
    orphan_mask = np.ones(len(top_pts), dtype=bool)
    for hi in iface_hel_indices:
        orphan_mask[hi] = False
    orphan_pts = top_pts[orphan_mask]
    n_orphan = len(orphan_pts)

    # Non-top hemisphere helices
    ax.scatter(
        hemi_pts[non_top_mask, 0], hemi_pts[non_top_mask, 1], hemi_pts[non_top_mask, 2],
        c="#1f77b4", s=6, alpha=0.55, label=f"Hemisphere ({len(hemi_pts)} sites)",
    )
    # Orphaned top-ring helices (need hairpin caps)
    if len(orphan_pts):
        ax.scatter(
            orphan_pts[:, 0], orphan_pts[:, 1], orphan_pts[:, 2],
            c="#aaaaaa", s=18, alpha=0.8, label=f"Orphaned ({n_orphan}, need cap)",
        )
    # Interface top-ring helices (connect to wireframe base)
    ax.scatter(
        iface_pts[:, 0], iface_pts[:, 1], iface_pts[:, 2],
        c="#d62728", s=50, zorder=6, label=f"Interface helices ({len(iface_hel_indices)})",
    )

    # ── Interface connector lines ──────────────────────────────────────────
    # Draw a stitch from each wireframe base vertex to its matched top-ring helix.
    # Color encodes 3D distance (green < 2 nm, orange 2–5 nm, red > 5 nm).
    # These stitches represent the ssDNA adapter strands at the equator junction.
    connector_dists = []
    base_verts_3d = dodec[list(bottom_face_idx)]  # (n_iface, 3)
    for vi, (bv, hi) in enumerate(assigned.items()):
        hv = top_pts[hi]
        d3d = float(np.linalg.norm(hv - base_verts_3d[vi]))
        connector_dists.append(d3d)
        color = _interface_connector_color(d3d)
        ax.plot(
            [hv[0], base_verts_3d[vi][0]],
            [hv[1], base_verts_3d[vi][1]],
            [hv[2], base_verts_3d[vi][2]],
            color=color, lw=2.5, alpha=0.85, linestyle="--", zorder=7,
        )
    avg_conn_dist = float(np.mean(connector_dists)) if connector_dists else 0.0
    max_conn_dist = float(np.max(connector_dists)) if connector_dists else 0.0

    for i, j in edges:
        ax.plot([dodec[i, 0], dodec[j, 0]], [dodec[i, 1], dodec[j, 1]],
                [dodec[i, 2], dodec[j, 2]], c="#2ca02c", lw=1.5, alpha=0.8)
    ax.scatter(dodec[:, 0], dodec[:, 1], dodec[:, 2],
               c="#2ca02c", s=22, label=f"Wireframe ({len(dodec)}V, {len(edges)}E)")

    # Base polygon interface highlight
    bp = dodec[list(bottom_face_idx)]
    n_base = len(bottom_face_idx)
    for k in range(n_base):
        a, b = bp[k], bp[(k + 1) % n_base]
        ax.plot([a[0], b[0]], [a[1], b[1]], [a[2], b[2]], c="#ff7f0e", lw=3.0)
    ax.scatter(bp[:, 0], bp[:, 1], bp[:, 2], c="#ff7f0e", s=55, zorder=5,
               label=f"Base ring ({n_base}-fold, circumR={np.linalg.norm(bp[0, :2]):.1f}nm)")

    ax.set_xlabel("x (nm)", fontsize=7)
    ax.set_ylabel("y (nm)", fontsize=7)
    ax.set_zlabel("z (nm)", fontsize=7)
    max_z = dodec[:, 2].max()
    ax.set_title(
        f"{title_prefix}R={radius_nm}nm  L={edge_nm}nm\n"
        f"Δ={mismatch_nm:.2f}nm  conn: avg={avg_conn_dist:.1f}nm max={max_conn_dist:.1f}nm",
        fontsize=9,
    )
    ax.legend(loc="upper left", fontsize=6)
    ax.set_box_aspect([1, 1, (max_z + radius_nm) / (2 * radius_nm)])


def render(out_path: Path, radius_nm=30.0, edge_nm=21.0, open_dome=False):
    hemi_pts, rings = hemisphere_helix_positions(radius_nm)
    dodec_raw = dodecahedron_vertices(edge_nm)
    dodec, bottom_face_idx = orient_face_down(dodec_raw, edge_nm)
    if open_dome:
        dodec, keep_mask = filter_open_dome(dodec, edge_nm)
        # Re-map bottom_face_idx to new indices
        new_idx = np.where(keep_mask)[0]
        old_to_new = {old: new for new, old in enumerate(new_idx)}
        bottom_face_idx = [old_to_new[i] for i in bottom_face_idx if i in old_to_new]
    edges = dodecahedron_edges(dodec, edge_nm)

    pent_circumradius = edge_nm * PENTAGON_CIRCUMRADIUS_FACTOR
    mismatch_nm = abs(radius_nm - pent_circumradius)

    fig = plt.figure(figsize=(9, 10))
    ax = fig.add_subplot(111, projection="3d")
    mode_label = "open dome" if open_dome else "full dodecahedron"
    _draw_chimera_panel(ax, hemi_pts, dodec, edges, bottom_face_idx,
                        radius_nm, edge_nm, title_prefix=f"[{mode_label}] ")
    ax.set_title(
        f"Chimeric DNA origami — {mode_label}\n"
        f"Hemisphere R={radius_nm}nm | Dodec edge={edge_nm}nm | "
        f"Interface mismatch={mismatch_nm:.2f}nm"
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=140, bbox_inches="tight")
    plt.close(fig)
    return out_path, len(hemi_pts), len(dodec), len(edges), len(rings)


def render_comparison(out_path: Path, full_params: dict, dome_params: dict):
    """Side-by-side render: left=best full dodecahedron, right=best open dome."""
    fig = plt.figure(figsize=(16, 9))
    fig.suptitle(
        "Chimeric DNA origami — Full dodecahedron vs Open dome (half-dodecahedron)",
        fontsize=12, fontweight="bold",
    )

    for col, (params, open_dome, label) in enumerate([
        (full_params, False, "Full dodecahedron"),
        (dome_params, True, "Open dome (lower half)"),
    ]):
        R, L = params["radius_nm"], params["edge_nm"]
        hemi_pts, rings = hemisphere_helix_positions(R)
        dodec_raw = dodecahedron_vertices(L)
        dodec, bfi = orient_face_down(dodec_raw, L)
        if open_dome:
            dodec, keep_mask = filter_open_dome(dodec, L)
            new_idx = np.where(keep_mask)[0]
            old_to_new = {old: new for new, old in enumerate(new_idx)}
            bfi = [old_to_new[i] for i in bfi if i in old_to_new]
        edges = dodecahedron_edges(dodec, L)

        bp_total = params["total_bp_estimate"]
        score = params["score"]
        ax = fig.add_subplot(1, 2, col + 1, projection="3d")
        _draw_chimera_panel(ax, hemi_pts, dodec, edges, bfi, R, L,
                            title_prefix=f"[{label}] ")
        ang_delta = params.get("vertex_alignment_rms_nm", float("nan"))
        ax.set_title(
            f"{label}\nR={R}nm  L={L}nm  nHel={params.get('top_ring_n_hel', '?')}\n"
            f"radΔ={params['radial_interface_mismatch_nm']:.2f}nm  angΔ={ang_delta:.2f}nm\n"
            f"~{bp_total}bp  score={score:.3f}",
            fontsize=9,
        )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=140, bbox_inches="tight")
    plt.close(fig)
    return out_path


def render_top3(out_path: Path, candidates: list):
    """Multi-panel render of diverse candidates (by score desc).

    For V3 (decagonal antiprism) panels, also draws the Euler scaffold
    circuit as a plasma-colored ribbon — advancing toward Step 2 of the
    STRATEGY (scaffold routing). Chinese-Postman repeat traversals are shown
    as dashed red lines.

    iter 23 addition: 5th panel — score decomposition bar chart showing
    which terms contribute vs the theoretical maximum (1.0) for each candidate.
    Visualises the plateau: the ~0.058-pt "interface-efficiency gap" and the
    smaller utilization/euler gaps are the only remaining headroom.
    """
    from matplotlib.gridspec import GridSpec

    n = min(4, len(candidates))
    fig = plt.figure(figsize=(8 * n, 13))
    fig.suptitle(
        "Chimeric DNA origami — Top candidates "
        "(iter 23: score decomposition panel — plateau analysis, "
        "ifEff gap = {:.3f} pts)".format(
            0.07 * (1.0 - candidates[0].get("interface_helix_efficiency", 0.167))
        ),
        fontsize=12, fontweight="bold",
    )
    gs = GridSpec(2, n, figure=fig, height_ratios=[4, 1.2], hspace=0.40)

    for col, params in enumerate(candidates[:n]):
        R, L = params["radius_nm"], params["edge_nm"]
        open_dome = params.get("open_dome", False)
        top_structure = params.get("top_structure", "open_dome" if open_dome else "dodecahedron")
        opt_tag = " [opt-L]" if params.get("radially_optimal") else ""

        if top_structure == "geodesic_v1":
            mode_label = "Geodesic V1 (pyramid)" + opt_tag
        elif top_structure == "geodesic_v2":
            mode_label = "Geodesic V2 (antiprism)" + opt_tag
        elif top_structure == "geodesic_v3":
            mode_label = "Geodesic V3 (decagonal, 10-fold)" + opt_tag
        elif top_structure == "geodesic_v4":
            mode_label = "Geodesic V4 (cupola/J5, 10-fold)" + opt_tag
        elif top_structure == "geodesic_v5":
            mode_label = "Geodesic V5 (J20 elongated cupola, 10-fold)" + opt_tag
        elif top_structure == "geodesic_v6":
            mode_label = "Geodesic V6 (rotunda/J6, 10-fold, dome)" + opt_tag
        elif top_structure == "geodesic_v7":
            mode_label = "Geodesic V7 (decagonal antiprism band, 0 CP)" + opt_tag
        elif top_structure == "geodesic_v8":
            mode_label = "Geodesic V8 (pentagonal antiprism band, 5-fold, 0 CP)" + opt_tag
        elif top_structure == "geodesic_v6_extended_1":
            mode_label = "Geodesic V6-ext1 (capped rotunda J6+apex, 21V/40E)" + opt_tag
        elif top_structure == "open_dome":
            mode_label = "Open dome" + opt_tag
        else:
            mode_label = "Full dodecahedron" + opt_tag

        hemi_pts, _ = hemisphere_helix_positions(R)

        if top_structure == "geodesic_v1":
            dodec, edges, bfi = geodesic_dome_v1_vertices_and_edges(L)
        elif top_structure == "geodesic_v2":
            dodec, edges, bfi = geodesic_v2_dome_vertices_and_edges(L)
        elif top_structure == "geodesic_v3":
            dodec, edges, bfi = geodesic_v3_decagonal_vertices_and_edges(L)
        elif top_structure == "geodesic_v4":
            dodec, edges, bfi = geodesic_v4_cupola_vertices_and_edges(L)
        elif top_structure == "geodesic_v5":
            dodec, edges, bfi = geodesic_v5_elongated_cupola_vertices_and_edges(L)
        elif top_structure == "geodesic_v6":
            dodec, edges, bfi = geodesic_v6_rotunda_vertices_and_edges(L)
        elif top_structure == "geodesic_v7":
            dodec, edges, bfi = geodesic_v7_decagonal_antiprism_vertices_and_edges(L)
        elif top_structure == "geodesic_v8":
            dodec, edges, bfi = geodesic_v8_pentagonal_antiprism_vertices_and_edges(L)
        elif top_structure == "geodesic_v6_extended_1":
            dodec, edges, bfi = geodesic_v6_extended_1_vertices_and_edges(L)
        else:
            dodec_raw = dodecahedron_vertices(L)
            dodec, bfi = orient_face_down(dodec_raw, L)
            if open_dome:
                dodec, keep_mask = filter_open_dome(dodec, L)
                new_idx = np.where(keep_mask)[0]
                old_to_new = {old: new for new, old in enumerate(new_idx)}
                bfi = [old_to_new[i] for i in bfi if i in old_to_new]
            edges = dodecahedron_edges(dodec, L)

        ax = fig.add_subplot(gs[0, col], projection="3d")
        _draw_chimera_panel(ax, hemi_pts, dodec, edges, bfi, R, L,
                            title_prefix=f"#{col + 1} [{mode_label}] ")

        # For V3–V8 + extended panels: overlay the Euler scaffold circuit.
        if top_structure in ("geodesic_v3", "geodesic_v4", "geodesic_v5", "geodesic_v6",
                             "geodesic_v7", "geodesic_v8", "geodesic_v6_extended_1"):
            aug_edges = _chinese_postman_augment(list(edges), dodec)
            circuit = _find_euler_circuit(aug_edges, len(dodec))
            _draw_euler_scaffold(ax, dodec, circuit, len(edges))

        ang_delta = params.get("vertex_alignment_rms_nm", float("nan"))
        z_gap = params.get("z_gap_to_pentagon_nm", float("nan"))
        euler_extra = params.get("dodecahedron_euler_extra", "?")
        dodec_edges = params.get("dodecahedron_edges", "?")
        n_hel = params.get("top_ring_n_hel", 0)
        gap = params.get("helix_connection_gap", n_hel / 5.0 - 1.0)
        iface_eff = params.get("interface_helix_efficiency", 5.0 / max(5, n_hel))
        edge_viable = params.get("edge_bp_viable", params.get("edge_viability", 1.0) >= 1.0)
        edge_v = params.get("edge_viability", 1.0)
        util = params.get("scaffold_utilization", params["total_bp_estimate"] / 7249)
        euler_note = (f"  Euler: {len(aug_edges)} traversals"
                      if top_structure in ("geodesic_v3", "geodesic_v4", "geodesic_v5",
                                           "geodesic_v6", "geodesic_v7", "geodesic_v8",
                                           "geodesic_v6_extended_1") else "")
        ax.set_title(
            f"#{col + 1}: {mode_label}\n"
            f"R={R}nm  L={L:.2f}nm  nHel={n_hel}\n"
            f"radΔ={params['radial_interface_mismatch_nm']:.3f}nm  "
            f"angΔ={ang_delta:.2f}nm  zGap={z_gap:.2f}nm\n"
            f"gap={gap:.1f}  ifEff={iface_eff:.3f}  edgeV={edge_v:.3f}{'✓' if edge_viable else '✗'}\n"
            f"~{params['total_bp_estimate']}bp  util={util:.0%}  score={params['score']:.3f}"
            + euler_note,
            fontsize=9,
        )

    # ── Score decomposition bar chart (5th panel, spanning bottom row) ────────
    ax_bar = fig.add_subplot(gs[1, :])

    # Each component: (display_label, max_weight, extractor_fn)
    _M13 = 7249

    def _scaffold_score(p):
        if p["scaffold_fits_m13"]:
            return 0.28
        return 0.28 * 0.5 * (_M13 / p["total_bp_estimate"])

    score_components = [
        ("radial\n(0.12)",  0.12, lambda p: 0.12 / (1.0 + p["radial_interface_mismatch_nm"])),
        ("angular\n(0.12)", 0.12, lambda p: 0.12 / (1.0 + p["vertex_alignment_rms_nm"])),
        ("z_gap\n(0.03)",   0.03, lambda p: 0.03 / (1.0 + p.get("z_gap_to_pentagon_nm", 0.0))),
        ("scaffold\n(0.28)",0.28, _scaffold_score),
        ("topology\n(0.20)",0.20, lambda p: 0.20 if p["topology_correct"] else 0.0),
        ("ifEff\n(0.07)",   0.07, lambda p: 0.07 * p["interface_helix_efficiency"]),
        ("edgeViab\n(0.10)",0.10, lambda p: 0.10 * p["edge_viability"]),
        ("util\n(0.05)",    0.05, lambda p: 0.05 * p["scaffold_utilization"]),
        ("euler\n(0.03)",   0.03, lambda p: 0.03 * p["euler_quality"]),
    ]
    comp_colors = [
        "#1f77b4", "#aec7e8", "#17becf",
        "#2ca02c", "#9467bd",
        "#ff7f0e", "#ffbb78",
        "#d62728", "#f7b6d2",
    ]
    max_score = sum(w for _, w, _ in score_components)  # should be 1.0

    bar_labels = []
    for p in candidates[:n]:
        ts = p.get("top_structure", "open_dome" if p.get("open_dome") else "dodec")
        bar_labels.append(
            f"#{candidates.index(p)+1} {ts}\n"
            f"R={p['radius_nm']}nm L={p['edge_nm']:.1f}nm  score={p['score']:.3f}"
        )

    y_pos = np.arange(n)
    bar_height = 0.55
    lefts = np.zeros(n)

    for (comp_label, max_w, extractor), color in zip(score_components, comp_colors):
        vals = np.array([extractor(p) for p in candidates[:n]])
        ax_bar.barh(y_pos, vals, bar_height, left=lefts, color=color, label=comp_label, edgecolor="white", lw=0.5)
        lefts += vals

    # Grey bar = unused bandwidth to max_score (1.0)
    gap = max_score - lefts
    ax_bar.barh(y_pos, gap, bar_height, left=lefts, color="#dddddd", alpha=0.6, label="unused\nbandwidth")

    # Dashed vertical line at best score
    best_score = candidates[0]["score"]
    ax_bar.axvline(x=best_score, color="#333333", lw=1.5, ls="--", alpha=0.8,
                   label=f"best={best_score:.3f}")

    ax_bar.set_yticks(y_pos)
    ax_bar.set_yticklabels(bar_labels, fontsize=8)
    ax_bar.set_xlabel("Cumulative score contribution", fontsize=9)
    ax_bar.set_xlim(0.0, 1.02)
    ax_bar.set_title(
        "Score decomposition — where are we leaving points?  "
        f"Max possible: {max_score:.2f}  |  ifEff gap: "
        f"{0.07*(1.0 - candidates[0].get('interface_helix_efficiency', 0.167)):.4f} pts  |  "
        f"util gap: {0.05*(1.0 - candidates[0].get('scaffold_utilization', 0.85)):.4f} pts  |  "
        f"euler gap: {0.03*(1.0 - candidates[0].get('euler_quality', 0.909)):.4f} pts",
        fontsize=9,
    )
    ax_bar.legend(loc="lower right", fontsize=7, ncol=5, framealpha=0.85)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=140, bbox_inches="tight")
    plt.close(fig)
    return out_path


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--radius", type=float, default=30.0)
    p.add_argument("--edge", type=float, default=21.0)
    p.add_argument("--out", type=Path, default=None)
    args = p.parse_args()

    if args.out is None:
        ts = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
        args.out = Path("renders") / f"chimera_v0_{ts}.png"

    out, n_hel, n_v, n_e, n_r = render(args.out, args.radius, args.edge)
    print(f"Rendered: {out}")
    print(f"  Hemisphere: {n_hel} helix sites in {n_r} rings (R={args.radius} nm)")
    print(f"  Dodecahedron: {n_v} vertices, {n_e} edges (edge={args.edge} nm)")


if __name__ == "__main__":
    main()
