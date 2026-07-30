"""Surface-of-revolution profile engine.

Self-contained port of the ``full_profile`` shape engine from the caDNAgentic
DNAxiS hemisphere emitter. Every shape is a surface of revolution described by
a radius profile ``r(z)`` and axial bounds ``(z_hi, z_lo)``.

The public contract callers depend on:

    full_profile(shape, R, aspect, exponent) -> (r_of_z, z_hi, z_lo)
        r_of_z : callable float z -> float radius
        z_hi, z_lo : float axial bounds

Supported ``shape`` values: hemisphere/sphere, ellipsoid, capsule, cylinder/tube,
cone, paraboloid, superquadric, vase.

Pure Python (stdlib ``math`` only); no numpy/scipy and no repo-layout dependency.
"""

import math

__all__ = [
    "sphere_profile",
    "ellipsoid_profile",
    "paraboloid_profile",
    "cone_profile",
    "capsule_profile",
    "cylinder_profile",
    "superquadric_profile",
    "vase_profile",
    "full_profile",
]


# ---------------------------------------------------------------------------
# Surface-of-revolution shape families. Each returns a closure r(z) giving the
# ring radius at axial height z.
# ---------------------------------------------------------------------------

def sphere_profile(R):
    """Hemisphere / sphere cap. r(z)=sqrt(R^2-z^2)."""
    return lambda z: math.sqrt(max(R * R - z * z, 0.0))


def ellipsoid_profile(R, aspect):
    """Oblate (aspect<1, squashed dome) / prolate (aspect>1, tall dome).
    Equatorial radius R; polar semi-axis c=aspect*R. r(z)=R*sqrt(1-(z/c)^2)."""
    c = aspect * R
    return lambda z: R * math.sqrt(max(1.0 - (z / c) ** 2, 0.0))


def paraboloid_profile(R, height):
    """Rounded bullet/nose. r(z)=R*sqrt(1-z/H)."""
    return lambda z: R * math.sqrt(max(1.0 - z / height, 0.0))


def cone_profile(R, height):
    """Funnel / straight taper. r(z)=R*(1-z/H)."""
    return lambda z: R * max(1.0 - z / height, 0.0)


def capsule_profile(R, cyl_height):
    """Tube of radius R for z<cyl_height, then a hemispherical cap."""
    return lambda z: R if z <= cyl_height else math.sqrt(max(R * R - (z - cyl_height) ** 2, 0.0))


def cylinder_profile(R):
    """Open-ended hollow tube of constant radius R (no caps). r(z)=R.
    This is the cleanest SoR case for DNAxiS: adjacent rings share the same
    radius, so the inter-ring horizontal jump is 0 and auto_connections never
    drops a crossover link. Genus-1 hollow tube."""
    return lambda z: R


def superquadric_profile(R, height, n):
    """Superellipsoid-of-revolution: r(z)=R*(1-(z/H)^n)^(1/n).
    n=2 -> ellipse, n->inf -> flat-topped cylinder, n<1 -> pinched/concave."""
    return lambda z: R * max(1.0 - (z / height) ** n, 0.0) ** (1.0 / n)


def vase_profile(R, height, amp=0.4):
    """Classic vase silhouette: bulbous belly low, pinched neck high, flared rim.
    r(z) = R*(1 + amp*cos(2*pi*(z/H - 0.25))). Over z in [0,H]:
      z=0    (foot)  -> R
      z=H/4  (belly) -> R*(1+amp)   (widest)
      z=H/2  (mid)   -> R
      z=3H/4 (neck)  -> R*(1-amp)   (narrowest)
      z=H    (rim)   -> R
    amp*R must stay under ~R so the neck never collapses; dr/dz is gentle
    (amp*R*2*pi/H) so adjacent DNAxiS rings stay within the crossover threshold."""
    return lambda z: R * (1.0 + amp * math.cos(2.0 * math.pi * (z / height - 0.25)))


def full_profile(shape, R, aspect, exponent):
    """FULL (non-half) surface of revolution: returns (r_of_z, z_hi, z_lo). Symmetric families
    are mirrored about z=0 so the emitter builds the WHOLE object, not just a dome. Opt-in via
    --full; the default half-dome path above is unchanged (the chimera splicer depends on it)."""
    if shape in ("hemisphere", "sphere"):
        return sphere_profile(R), R, -R
    if shape == "ellipsoid":
        c = aspect * R
        return ellipsoid_profile(R, aspect), c, -c
    if shape == "capsule":
        # symmetric capsule: constant-R cylinder for |z|<=half, hemispherical caps beyond both ends
        half = aspect * R / 2.0
        def _cap(z, R=R, half=half):
            az = abs(z)
            return R if az <= half else math.sqrt(max(R * R - (az - half) ** 2, 0.0))
        return _cap, half + R, -(half + R)
    if shape in ("cylinder", "tube"):
        h = aspect * R
        return cylinder_profile(R), h / 2.0, -h / 2.0
    if shape == "cone":                       # one-sided by definition: wide base -> apex
        return cone_profile(R, aspect * R), aspect * R, 0.0
    if shape == "paraboloid":                 # one-sided open bowl
        return paraboloid_profile(R, aspect * R), aspect * R, 0.0
    if shape == "superquadric":
        return superquadric_profile(R, aspect * R, exponent), aspect * R, -aspect * R
    if shape == "vase":
        H = aspect * R
        amp = exponent if 0.0 < exponent < 1.0 else 0.4
        return vase_profile(R, H, amp), H, 0.0
    raise ValueError(f"unknown shape '{shape}'")
