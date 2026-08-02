"""Shape-agnostic fidelity — score a built DNA structure against a target geometry RECONSTRUCTED
from the resolved design intent, with NO per-shape lookup.

The old gate compared a design's convex-hull side-silhouette to `hull_fidelity.target_unit(shape,
aspect)` — a per-shape if/elif of hardcoded ideal silhouettes (sphere/ellipsoid/... ). That does not
generalize: a novel r(z) or a mesh has no entry. Here the target is BUILT from the intent instead:

  - SoR intent  -> revolve the emitter's OWN full_profile(shape, R, aspect, exponent) r(z) into a
                   surface cloud. Any surface of revolution works with zero new code (the emitter's
                   profile IS the target). Scored with the VALIDATED single-view revolution-axis
                   silhouette comparator (hull_fidelity primitives), so existing SoR numbers hold.
  - mesh intent -> sample the ACTUAL routed .ply the mesh backend produced, into a surface cloud.
                   Scored with a general multi-view, PCA-aligned silhouette IoU (a cube/octahedron
                   has no revolution axis).
  - neither     -> build_target returns None; score() returns LOW_CONFIDENCE (fail-closed) with
                   target-free descriptors of the BUILT structure. Never a fake OK, never a hardcoded
                   known-shape target.

The verdict RECORDS the resolved intent and what the metric is blind_to — it verifies ROUTING
fidelity (did the method faithfully discretize the intended geometry), not that we read the words
right. That honest scoping is disclosed, not hidden.
"""
import os, sys, math
import numpy as np

# validated comparator primitives (in-package port of scripts/hull_fidelity.py — identical numerics)
from .hull_iou import load, side_silhouette, design_norm, hull_poly, iou_sym

THRESHOLD = 0.72                       # the committed shape-IoU gate (fail-closed)
# surface-of-revolution families the emitter's full_profile can revolve (a CLASS test, not a shape
# lookup — any new r(z) added to full_profile is covered here with no change).
SOR_FAMILIES = {"sphere", "hemisphere", "ellipsoid", "capsule", "cylinder", "tube",
                "cone", "paraboloid", "superquadric", "vase", "dome"}


class TargetSpec:
    """A reconstructed target geometry + how to score against it. kind: 'sor' | 'mesh'."""
    def __init__(self, kind, cloud, threshold=THRESHOLD, blind_to="", intent=None):
        self.kind = kind
        self.cloud = cloud                 # Nx3 target surface points
        self.threshold = threshold
        self.blind_to = blind_to
        self.intent = intent or {}


# ---------------------------------------------------------------- target clouds
def _sor_target_cloud(shape, aspect=1.0, exponent=2.0, n_z=90, n_th=54):
    """Revolve the emitter's OWN full_profile r(z) into a dense surface cloud (unit radius; the
    silhouette comparator is scale-free). This is the exact surface the DNAxiS rings approximate —
    no per-shape target math lives here."""
    from .geom_profiles import full_profile      # in-package r(z) engine (no repo dependency)
    r_of_z, z_hi, z_lo = full_profile(shape, 1.0, aspect, exponent)
    zs = np.linspace(z_lo, z_hi, n_z)
    th = np.linspace(0, 2 * math.pi, n_th, endpoint=False)
    ct, st = np.cos(th), np.sin(th)
    pts = []
    for z in zs:
        r = max(float(r_of_z(z)), 0.0)
        pts.extend(np.c_[r * ct, r * st, np.full_like(ct, z)])
    return np.asarray(pts)


def _parse_ply(path):
    """Minimal ASCII-PLY reader -> (verts Nx3, faces list[list[int]]). Handles the header + the
    'element vertex/face' counts. (trimesh is not installed; this covers the emitters' PLYs.)"""
    with open(path) as f:
        lines = f.read().splitlines()
    nv = nf = 0
    i = 0
    while i < len(lines):
        t = lines[i].split()
        if t and t[0] == "element" and t[1] == "vertex":
            nv = int(t[2])
        elif t and t[0] == "element" and t[1] == "face":
            nf = int(t[2])
        if lines[i].strip() == "end_header":
            i += 1
            break
        i += 1
    verts = [[float(x) for x in lines[i + k].split()[:3]] for k in range(nv)]
    faces = []
    for k in range(nf):
        p = [int(x) for x in lines[i + nv + k].split()]
        faces.append(p[1:1 + p[0]])
    return np.asarray(verts), faces


def _mesh_target_cloud(ply, per_edge=12):
    """Sample a mesh surface into a point cloud: vertices + points along every edge (edges are the
    DNA in a wireframe, so edge sampling matches the built structure's occupancy best)."""
    V, faces = _parse_ply(ply)
    pts = [V]
    seen = set()
    for f in faces:
        for a, b in zip(f, f[1:] + f[:1]):
            key = (min(a, b), max(a, b))
            if key in seen:
                continue
            seen.add(key)
            ts = np.linspace(0, 1, per_edge)[:, None]
            pts.append(V[a] * (1 - ts) + V[b] * ts)
    return np.vstack(pts)


# ---------------------------------------------------------------- comparators
def _sor_iou(design_oxdna, target_cloud):
    """Single-view revolution-axis silhouette IoU — the VALIDATED SoR comparator, with the target
    supplied as a revolved cloud instead of hull_fidelity.target_unit."""
    d = design_norm(side_silhouette(load(design_oxdna)))
    t = design_norm(side_silhouette(target_cloud))       # same normalization on the target surface
    iou, sym = iou_sym(hull_poly(d), hull_poly(t))
    return float(iou), float(sym)


def _fib_dirs(k=12):
    """k roughly-uniform viewing directions on the sphere (Fibonacci)."""
    out = []
    ga = math.pi * (3 - math.sqrt(5))
    for i in range(k):
        z = 1 - 2 * (i + 0.5) / k
        r = math.sqrt(max(1 - z * z, 0))
        a = ga * i
        out.append([r * math.cos(a), r * math.sin(a), z])
    return np.asarray(out)


def _pca_unit(C):
    """Center, rotate to principal axes, scale to unit RMS radius. Returns the aligned cloud."""
    with np.errstate(divide="ignore", over="ignore", invalid="ignore"):
        C = C - C.mean(0)
        cov = np.cov(C.T)
        Vt = np.linalg.eigh(cov)[1]
        C = C @ Vt                                    # rotate into principal frame
        s = np.sqrt((C ** 2).sum(1).mean()) or 1.0
        return C / s


def _view_iou(A2, B2):
    try:
        return iou_sym(hull_poly(A2), hull_poly(B2))[0]
    except Exception:
        return 0.0


def _view_bases(k=12):
    bases = []
    for d in _fib_dirs(k):
        e1 = np.cross(d, [0, 0, 1.0])
        if np.linalg.norm(e1) < 1e-6:
            e1 = np.cross(d, [0, 1.0, 0])
        e1 = e1 / np.linalg.norm(e1)
        bases.append(np.c_[e1, np.cross(d, e1)])
    return bases


# Coarse mesh gate. Provisional single-corpus calibration (pyDAEDALUS platonic/Archimedean set):
# a correct-or-near wireframe sits at symmetric-Chamfer ~0.25-0.37; a GROSS mismatch (a tetrahedron
# for an octahedron request) is >=0.48. So this bound catches gross wrongness only.
MESH_CHAMFER_COARSE = 0.45


# --- facet-normal (Extended Gaussian Image) gate — the discriminator hull/voxel/Chamfer lacked ----
# The three envelope/distance metrics all discard facet ORIENTATION, so they cannot tell an octahedron
# from an icosahedron (verified). The EGI — the area-weighted distribution of surface-facet normals — is
# a classical faceted-shape signature: a tetrahedron collapses to 4 normal directions, cube 6, octa 8,
# dodeca 12, icosa 20, independent of sampling. A DNA design is a wireframe (no faces), so we take the
# CONVEX HULL's face normals as the facet proxy (rounded vertices add spurious facets, so we compare the
# smoothed area-weighted DISTRIBUTION, not a raw count). Verified: octahedron design correlates 0.79 with
# an octahedron target, 0.69 with icosahedron (its nearest confuser), <0.3 with tetra/cube — the correct
# ranking, where Chamfer put icosahedron first. LIMIT: convex-hull based, so it reads facets of CONVEX
# shapes; concave/stellated targets (whose hull hides the concavity) still need the deferred gate.
EGI_BOUND = 0.72          # provisional single-corpus cut: correct octa 0.786 passes, nearest confuser
                          # (icosahedron) 0.687 fails. Needs a calibration corpus of correct builds to firm up.

_EGI_GRID = None
def _egi_grid(k=200):
    global _EGI_GRID
    if _EGI_GRID is None:
        i = np.arange(k) + 0.5
        z = 1 - 2 * i / k
        r = np.sqrt(np.maximum(1 - z * z, 0))
        a = math.pi * (3 - math.sqrt(5)) * i
        _EGI_GRID = np.c_[r * np.cos(a), r * np.sin(a), z]
    return _EGI_GRID


def _egi_vec(N, W, kappa=40.0):
    """Smoothed area-weighted EGI on the sphere grid (von Mises-Fisher kernel), L2-normalized."""
    with np.errstate(divide="ignore", over="ignore", invalid="ignore"):
        M = N @ _egi_grid().T
        v = (W[:, None] * np.exp(kappa * (M - 1))).sum(0)
        nrm = np.linalg.norm(v)
        return v / nrm if nrm > 0 else v


def _hull_face_normals(cloud):
    """Outward convex-hull face normals + area weights (the design's facet proxy)."""
    from scipy.spatial import ConvexHull
    C = _pca_unit(cloud)
    h = ConvexHull(C)
    cen = C.mean(0)
    N, W = [], []
    for s in h.simplices:
        a, b, c = C[s]
        n = np.cross(b - a, c - a)
        L = np.linalg.norm(n)
        if L < 1e-9:
            continue
        n = n / L
        if n @ (a - cen) < 0:
            n = -n
        N.append(n); W.append(L / 2)
    W = np.asarray(W)
    return np.asarray(N), W / max(W.sum(), 1e-9)


def _ply_face_normals(ply):
    V, faces = _parse_ply(ply)
    V = _pca_unit(V)
    N, W = [], []
    for f in faces:
        p = V[f]
        n = np.zeros(3)
        for k in range(len(f)):
            n = n + np.cross(p[k], p[(k + 1) % len(f)])
        L = np.linalg.norm(n)
        if L < 1e-9:
            continue
        N.append(n / L); W.append(L / 2)
    W = np.asarray(W)
    return np.asarray(N), W / max(W.sum(), 1e-9)


_ROT_GRID = None
def _rot_grid(n=768, seed=0):
    """A deterministic, near-uniform set of SO(3) rotation matrices (seeded unit quaternions). The EGI
    alignment maximizes over these FULL rotations, not just the 48 signed axis permutations: a symmetric
    polyhedron has a degenerate inertia tensor, so PCA (_pca_unit) returns an ARBITRARY in-eigenspace
    rotation that varies with the numpy/scipy build — and a 45°-offset frame is not an axis permutation,
    so the old gate collapsed (an octahedron self-correlated 0.40 and mis-ranked under numpy 2.0). A full
    rotation search realigns design to target regardless of the PCA frame, making the facet gate
    reproducible across environments while keeping correct/confuser cleanly separated (verified: correct
    solids >=0.93, nearest confuser <=0.69)."""
    global _ROT_GRID
    if _ROT_GRID is None or len(_ROT_GRID) != n:
        rng = np.random.RandomState(seed)
        q = rng.randn(n, 4); q /= np.linalg.norm(q, axis=1, keepdims=True)
        w, x, y, z = q[:, 0], q[:, 1], q[:, 2], q[:, 3]
        R = np.empty((n, 3, 3))
        R[:, 0, 0] = 1 - 2*(y*y + z*z); R[:, 0, 1] = 2*(x*y - z*w);   R[:, 0, 2] = 2*(x*z + y*w)
        R[:, 1, 0] = 2*(x*y + z*w);     R[:, 1, 1] = 1 - 2*(x*x + z*z); R[:, 1, 2] = 2*(y*z - x*w)
        R[:, 2, 0] = 2*(x*z - y*w);     R[:, 2, 1] = 2*(y*z + x*w);   R[:, 2, 2] = 1 - 2*(x*x + y*y)
        _ROT_GRID = R
    return _ROT_GRID


def _egi_corr(design_oxdna, ply):
    """Max over a full SO(3) rotation grid of cosine(EGI_design_hull, EGI_target_faces). Rotation
    search (see _rot_grid) — not the 48 signed axis permutations — is what makes the facet gate robust
    to PCA registration degeneracy on symmetric solids and reproducible across numpy/scipy versions."""
    Nd, Wd = _hull_face_normals(load(design_oxdna))
    Nt, Wt = _ply_face_normals(ply)
    Vt = _egi_vec(Nt, Wt)
    best = -1.0
    with np.errstate(divide="ignore", over="ignore", invalid="ignore"):
        for R in _rot_grid():
            best = max(best, float(_egi_vec(Nd @ R.T, Wd) @ Vt))
    return best


def _mesh_chamfer(design_oxdna, target_cloud, n_rot=256):
    """Symmetric Chamfer distance (density-invariant, structure-aware) between the built cloud and the
    target surface, minimized over a full SO(3) ROTATION GRID (not the 48 signed axis permutations).
    Lower = closer. The rotation search matters for the SAME reason it does in the EGI gate: a
    symmetric solid's inertia tensor is degenerate, so PCA hands back an arbitrary numpy-version-
    dependent frame the axis perms can't undo — under numpy 2.x that FALSE-REJECTED correct solids
    (tetrahedron chamfer 0.71, cube 0.45, both > the 0.45 floor). With rotation alignment correct
    solids land at ~0.09-0.28. This stays a COARSE gross-error floor; the EGI facet-normal correlation
    is the actual discriminator, so relaxing chamfer's alignment can only remove false rejections
    (a wrong solid still fails the EGI gate)."""
    from scipy.spatial import cKDTree
    D = _pca_unit(load(design_oxdna))
    T = _pca_unit(target_cloud)
    tt = cKDTree(T)
    best = 1e9
    with np.errstate(divide="ignore", over="ignore", invalid="ignore"):
        for R in _rot_grid()[:n_rot]:
            Df = D @ R.T
            d1, _ = tt.query(Df)
            d2, _ = cKDTree(Df).query(T)
            best = min(best, float(d1.mean() + d2.mean()))
    return best


# --- 2D planar-glyph (PERDIX) gate: footprint occupancy IoU vs the filled glyph ------------------
# A flat wireframe letter passes iff its 2D FOOTPRINT reproduces the glyph. The design is projected to
# its own plane by PCA (reliable — the out-of-plane thickness is small), then aligned to the target by a
# full in-plane ROTATION search: PCA cannot orient a near-square glyph (N/T) up to a stable axis frame
# (the same degeneracy the EGI gate hits), so a rotation max is required — with it correct letters score
# ~0.76-0.89 and the nearest wrong-letter confuser <=0.73.
PLANAR2D_BOUND = 0.62


def _raster_pts(P2, n=56, dil=1):
    ix = np.clip(((P2[:, 0] + 1) / 2 * (n - 1)).astype(int), 0, n - 1)
    iy = np.clip(((P2[:, 1] + 1) / 2 * (n - 1)).astype(int), 0, n - 1)
    g = np.zeros((n, n), bool); g[iy, ix] = True
    for _ in range(dil):
        g = g | np.roll(g, 1, 0) | np.roll(g, -1, 0) | np.roll(g, 1, 1) | np.roll(g, -1, 1)
    return g


def _glyph_footprint_iou(design_oxdna, char, n=56):
    """IoU of the design's 2D footprint vs the filled glyph. The design is FILLED (the area enclosed by
    its outline) before comparison, so this works whether the design is a filled slab OR a hollow PERDIX-
    style outline wireframe — both should enclose the glyph's area."""
    from . import glyph2d
    try:
        from scipy.ndimage import binary_fill_holes
    except Exception:
        binary_fill_holes = None
    with np.errstate(divide="ignore", over="ignore", invalid="ignore"):
        C = load(design_oxdna); C = C - C.mean(0)
        w, V = np.linalg.eigh(np.cov(C.T)); order = np.argsort(w)[::-1]
        P2 = C @ V[:, order[:2]]                              # PCA -> the letter plane (reliable)
        P2 = P2 - P2.mean(0); P2 = P2 / (np.linalg.norm(P2, axis=1).max() or 1.0)  # rotation-invariant scale
        tgt = glyph2d.glyph_raster(char, n)
        best = 0.0
        for ang in np.linspace(0, 2 * math.pi, 60, endpoint=False):
            ca, sa = math.cos(ang), math.sin(ang); Rm = np.array([[ca, -sa], [sa, ca]])
            for flip in (1.0, -1.0):
                g = _raster_pts((P2 * np.array([flip, 1.0])) @ Rm.T, n, dil=2)
                if binary_fill_holes is not None:            # fill the enclosed area (hollow -> solid)
                    g = g | binary_fill_holes(g)
                inter = (g & tgt).sum(); union = (g | tgt).sum()
                best = max(best, inter / max(union, 1))
    return float(best)


# ---------------------------------------------------------------- public API
def build_target(intent):
    """intent: {'kind': 'sor'|'mesh'|'wireframe2d', ...}. Returns a TargetSpec or None."""
    kind = (intent or {}).get("kind")
    if kind == "wireframe2d":
        if not intent.get("glyph"):
            return None
        return TargetSpec("planar2d", None, float(intent.get("threshold", PLANAR2D_BOUND)),
                          blind_to="2D footprint occupancy — ignores strand routing / crossover detail",
                          intent=intent)
    if kind == "sor":
        shape = intent.get("shape", "sphere")
        fam = shape.lower().split("_")[0]
        if fam not in SOR_FAMILIES:
            return None
        cloud = _sor_target_cloud(fam, float(intent.get("aspect", 1.0)),
                                  float(intent.get("exponent", 2.0)))
        return TargetSpec("sor", cloud, float(intent.get("threshold", THRESHOLD)),
                          blind_to="hull silhouette ignores surface holes/concavity/fill",
                          intent=intent)
    if kind == "mesh":
        ply = intent.get("ply")
        if not (ply and os.path.exists(ply)):
            return None
        return TargetSpec("mesh", _mesh_target_cloud(ply), float(intent.get("threshold", THRESHOLD)),
                          blind_to="multi-view hull ignores interior fill; near-spherical polyhedra "
                                   "(icosa vs dodeca) not separable by silhouette",
                          intent=intent)
    return None


def _descriptors(oxdna):
    """Target-free descriptors of the BUILT structure (for the honest LOW_CONFIDENCE path)."""
    try:
        P = load(oxdna)
        C = P - P.mean(0)
        w = np.sort(np.linalg.eigvalsh(np.cov(C.T)))[::-1]
        pca_aspect = float(math.sqrt(w[0] / max(w[2], 1e-9)))
        bbox = (P.max(0) - P.min(0)).tolist()
        return {"n_points": int(len(P)), "pca_aspect": round(pca_aspect, 2),
                "bbox": [round(b, 1) for b in bbox]}
    except Exception:
        return {"n_points": None}


def score(design_oxdna, target):
    """Score a built design against a TargetSpec (or None). Fail-closed: only OK passes the gate.
    Returns {iou, verdict, confidence, threshold, kind, blind_to, intent}."""
    if not (design_oxdna and os.path.exists(design_oxdna)):
        return {"iou": None, "verdict": "NO_DESIGN", "confidence": "n/a",
                "note": "no oxdna at %s" % design_oxdna}
    if target is None:
        return {"iou": None, "verdict": "LOW_CONFIDENCE", "confidence": "low",
                "threshold": THRESHOLD, "kind": None,
                "reason": "no target geometry constructible from intent (novel/unsupported)",
                "descriptors": _descriptors(design_oxdna)}
    try:
        if target.kind == "planar2d":
            # 2D glyph footprint occupancy IoU (rotation-search aligned)
            char = (target.intent or {}).get("glyph", "?")
            iou = _glyph_footprint_iou(design_oxdna, char)
            verdict = "OK" if iou >= target.threshold else "WRONG"
            return {"iou": round(iou, 4), "verdict": verdict, "confidence": "footprint",
                    "threshold": target.threshold, "kind": "planar2d", "glyph": char,
                    "blind_to": target.blind_to, "intent": target.intent}
        if target.kind == "sor":
            # validated crisp gate: single-view revolution-axis silhouette hull-IoU vs 0.72
            iou, sym = _sor_iou(design_oxdna, target.cloud)
            verdict = "OK" if iou >= target.threshold else "WRONG"
            return {"iou": round(iou, 4), "verdict": verdict, "confidence": "ok",
                    "symmetry": round(sym, 4), "threshold": target.threshold, "kind": "sor",
                    "blind_to": target.blind_to, "intent": target.intent}
        else:
            # Two complementary gates: Chamfer (density-invariant gross-error) AND the EGI facet-normal
            # correlation (facet ORIENTATION — separates octa from icosa where Chamfer can't). A build
            # passes only if BOTH agree; the facet gate needs the target .ply faces.
            ch = _mesh_chamfer(design_oxdna, target.cloud)
            ply = (target.intent or {}).get("ply")
            egi = _egi_corr(design_oxdna, ply) if (ply and os.path.exists(ply)) else None
            if egi is not None:
                verdict = "OK" if (ch <= MESH_CHAMFER_COARSE and egi >= EGI_BOUND) else "WRONG"
                conf = "facet"
            else:
                verdict = "OK" if ch <= MESH_CHAMFER_COARSE else "WRONG"
                conf = "coarse"
            return {"chamfer": round(ch, 4), "egi_corr": (round(egi, 4) if egi is not None else None),
                    "verdict": verdict, "confidence": conf, "coarse_bound": MESH_CHAMFER_COARSE,
                    "egi_bound": EGI_BOUND, "kind": "mesh",
                    "blind_to": target.blind_to + "; EGI is convex-hull based (concave/stellated "
                                "facets are hidden — those still need the deferred gate)",
                    "intent": target.intent}
    except Exception as e:
        # fail-CLOSED: a design we cannot score is not waved through
        return {"iou": None, "verdict": "ERR", "confidence": "low", "kind": target.kind,
                "reason": "%s: %s" % (type(e).__name__, str(e)[:120]), "intent": target.intent}
