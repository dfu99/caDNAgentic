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

_ROOT = os.environ.get("CADDNA_REPO") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_SCRIPTS = os.path.join(_ROOT, "scripts")
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

# validated primitives (see scripts/hull_fidelity.py)
import hull_fidelity as _hf   # noqa: E402

VERDICT_THRESHOLD = 0.72   # shape-IoU > 0.72 == correct silhouette (the committed gate)

# curved surface-of-revolution families the hull silhouette target is defined for
SOR_SHAPES = {"sphere", "ellipsoid", "capsule", "cylinder", "cone", "paraboloid"}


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


def evaluate(design_dir, shape="sphere", aspect=2.0, conf="design.oxdna"):
    """Fidelity of a design directory. Returns the hull_iou dict for SoR families, or a
    'not_applicable' note for faceted/rectilinear classes (whose fidelity is checked by their
    own class scripts — icosa_fidelity.py, dodeca_fidelity.py, cuboct_fidelity.py, etc.)."""
    path = os.path.join(design_dir, conf)
    if not os.path.exists(path):
        # tolerate the study's chimera.oxdna filename too
        alt = os.path.join(design_dir, "chimera.oxdna")
        path = alt if os.path.exists(alt) else path
    if not os.path.exists(path):
        return {"iou": None, "verdict": "NO_DESIGN", "note": "no oxdna in %s" % design_dir}
    fam = shape.lower().split("_")[0]
    if fam not in SOR_SHAPES:
        return {"iou": None, "verdict": "n/a",
                "note": "hull-IoU target defined for surface-of-revolution shapes; "
                        "%s uses a class-specific fidelity script" % shape}
    m = hull_iou(path, shape=fam, aspect=aspect)
    m["note"] = "convex-hull side-silhouette IoU vs %s (aspect %.2f)" % (fam, aspect)
    return m
