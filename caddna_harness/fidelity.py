"""Objective shape-fidelity evaluation — the PI's convex-hull silhouette method.

This is the fidelity gate the A/B and shape-fidelity passes actually use: project a design's
3D oxDNA coordinates to a 2D side view, take the convex hull, and IoU it against the target
shape's silhouette (fitted to the design's own measured height/radius, so proportion — not
absolute size — is what is judged). A half-dome sphere scores low against a full circle; a
correct cylinder of any length matches its rectangle.

We reuse the VALIDATED geometry primitives in scripts/hull_fidelity.py (the reference
implementation, committed 2026-07-13) rather than re-deriving them — this module just makes
them callable on the A/B layout (design.oxdna) as installable software.
"""
import os, sys

from .paths import REPO as _ROOT
_SCRIPTS = os.path.join(_ROOT, "scripts")
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

# validated primitives (see scripts/hull_fidelity.py)
import hull_fidelity as _hf   # noqa: E402

VERDICT_THRESHOLD = 0.72   # shape-IoU > 0.72 == correct silhouette (the committed SoR gate)

# curved surface-of-revolution families the hull silhouette target is defined for
SOR_SHAPES = {"sphere", "ellipsoid", "capsule", "cylinder", "cone", "paraboloid"}


def _facet_bound():
    """The Extended-Gaussian-Image facet-normal bound used for faceted shapes (single source in
    fidelity_target). Imported lazily so this SoR module has no hard scipy/mesh dependency."""
    from . import fidelity_target as _ft
    return _ft.EGI_BOUND


def facet_gate(oxdna_path, shape, target_ply=None):
    """Facet-normal (Extended Gaussian Image, bound = EGI_BOUND) + Chamfer gate for a FACETED shape
    (polyhedron / mesh) — the discriminator hull-silhouette IoU lacks. Builds a target mesh from the
    shape name (proc_mesh library) unless an explicit target_ply is given, then scores the design's
    convex-hull facet normals against it. Returns {egi_corr, chamfer, verdict, confidence, ...}."""
    import os as _os
    from . import fidelity_target as _ft
    ply = target_ply if (target_ply and _os.path.exists(target_ply)) else None
    if ply is None:
        import tempfile
        from . import proc_mesh
        try:
            ply = proc_mesh.polyhedron_ply(shape, _os.path.join(
                tempfile.gettempdir(), "fid_target_%s.ply" % shape.lower().replace("/", "_")))
        except Exception as e:
            return {"iou": None, "verdict": "LOW_CONFIDENCE", "confidence": "low",
                    "note": "facet gate needs a target mesh; none for %r (%s)" % (shape, type(e).__name__)}
    tgt = _ft.build_target({"kind": "mesh", "ply": ply})
    if tgt is None:
        return {"iou": None, "verdict": "LOW_CONFIDENCE", "confidence": "low",
                "note": "no constructible target for %r" % shape}
    r = _ft.score(oxdna_path, tgt)
    r["note"] = "facet-normal EGI (bound %.2f) + Chamfer gate vs %s" % (_ft.EGI_BOUND, shape)
    return r


def hull_iou(oxdna_path, shape="sphere", aspect=2.0):
    """Convex-hull side-silhouette IoU of one design vs its target shape.

    oxdna_path  path to a design .oxdna (any filename; A/B uses design.oxdna)
    shape       target family (sphere/ellipsoid/capsule/cylinder/cone/paraboloid)
    aspect      intended elongation (height/diameter); ignored for cone (measured from design)

    Returns {n_points, iou, symmetry, verdict}. Pure geometry, no model call.
    """
    dS = _hf.side_silhouette(_hf.load(oxdna_path))
    d = _hf.design_norm(dS)
    base_sign = -1
    a = aspect
    if "cone" in shape.lower():
        import numpy as np
        a = max((d[:, 1].max() - d[:, 1].min()) / (np.abs(d[:, 0]).max() or 1.0), 0.5)
        pos = np.abs(d[d[:, 1] > 0][:, 0]).max() if (d[:, 1] > 0).any() else 0
        neg = np.abs(d[d[:, 1] <= 0][:, 0]).max() if (d[:, 1] <= 0).any() else 0
        base_sign = 1 if pos >= neg else -1
    t = _hf.target_unit(shape, a, base_sign=base_sign)
    dP, tP = _hf.hull_poly(d), _hf.hull_poly(t)
    iou, sym = _hf.iou_sym(dP, tP)
    return {"n_points": len(dS), "iou": round(float(iou), 4),
            "symmetry": round(float(sym), 4),
            "verdict": "OK" if iou > VERDICT_THRESHOLD else "WRONG"}


def evaluate(design_dir, shape="sphere", aspect=2.0, conf="design.oxdna", target_ply=None):
    """Fidelity of a design directory — the canonical pipeline gate. SoR families are scored by the
    convex-hull side-silhouette IoU; FACETED shapes (polyhedra/meshes) are scored by the facet-normal
    EGI gate (EGI_BOUND) + Chamfer — replacing the old 'n/a, use a per-class script' punt so the
    standard eval returns a real facet verdict. A design that matches no target -> LOW_CONFIDENCE."""
    path = os.path.join(design_dir, conf)
    if not os.path.exists(path):
        # tolerate the study's chimera.oxdna filename too
        alt = os.path.join(design_dir, "chimera.oxdna")
        path = alt if os.path.exists(alt) else path
    if not os.path.exists(path):
        return {"iou": None, "verdict": "NO_DESIGN", "note": "no oxdna in %s" % design_dir}
    fam = shape.lower().split("_")[0]
    if fam in SOR_SHAPES:
        m = hull_iou(path, shape=fam, aspect=aspect)
        m["note"] = "convex-hull side-silhouette IoU vs %s (aspect %.2f)" % (fam, aspect)
        return m
    # faceted / mesh shape -> facet-normal (EGI, bound EGI_BOUND) + Chamfer gate
    return facet_gate(path, shape, target_ply=target_ply)
