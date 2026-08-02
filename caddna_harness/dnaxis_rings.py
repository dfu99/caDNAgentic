"""DNAxiS-style RING-BASED surface-of-revolution generation (self-contained).

This is the "sphere from concentric rings" path -- DISTINCT from the native icosphere
MESH engine in ``caddna_harness.route.emit`` (which routes an A-trail over a triangle
mesh). Here the object is built the way DNAxiS builds a surface of revolution: given a
profile r(z), stack coaxial circular DNA duplex rings along z (each ring a closed circle
of DNA at radius r(z)), thread one scaffold strand through the whole stack, and complete
each ring's duplex with a complementary staple. Then emit native oxDNA (.top + .oxdna).

Clean-room note
---------------
The reference DNAxiS source under ``.repos/dnaxis`` is GPL-v3 (copyleft). NONE of its code
is used or copied here. The geometry below is derived from first principles (a ring is a
circle of radius r(z); nucleotides sit at ~0.34 nm arc spacing; rings sit ~2 nm apart along
z). The oxDNA writer follows the same in-package conventions as ``route/emit.py`` (a1 points
from backbone toward the base/axis, a3 is the local helix axis; 1 oxDNA length unit = 0.8518
nm; topology line ``strand base neighbor_3 neighbor_5``; strands stored 5'->3').

Geometry model & honest limitations
-----------------------------------
* Ring spacing along z is the DNA helix diameter (~2 nm).
* Ring circumference = 2*pi*r(z); nucleotides at ~0.34 nm arc spacing -> n_bp per ring.
* The scaffold is ONE continuous strand that spirals through every ring (ring 0 -> ring 1
  -> ... ). The backbone jump from the end of ring i to the start of ring i+1 IS the
  inter-ring scaffold crossover -- adjacent rings are physically connected by the scaffold.
* Each ring is completed into a duplex by ONE antiparallel complementary staple strand,
  offset across the duplex from the scaffold backbone.
* SIMPLIFICATIONS (coarse, pre-relaxation): rings are modeled as flat circular duplexes with
  the bases pointing radially inward -- there is no per-bp helical twist about the ring
  centerline, and staple-mediated inter-ring double-crossovers are NOT modeled (inter-ring
  connectivity is carried by the scaffold spiral alone). This produces a valid, loadable
  oxDNA structure whose point cloud follows the profile; it is not a relaxed, twist-correct
  design.

Public entry point
------------------
    rings_to_oxdna(shape, out_dir, radius=12, aspect=1.0, exponent=2.0, rise_nm=0.34)
        -> {"top": path, "oxdna": path, "n_nt": int, "scaffold_nt": int, "n_rings": int}
"""
import math
import os

import numpy as np

from caddna_harness.geom_profiles import full_profile

NM_PER_UNIT = 0.8518          # 1 oxDNA length unit = 0.8518 nm
HELIX_DIAM_NM = 2.0           # ring-to-ring spacing along z (DNA duplex diameter)
BACKBONE_RADIUS = 0.60        # backbone offset from base axis (oxDNA units); matches route/emit.py
MIN_RING_NT = 8               # drop polar rings too small to be a real circle
_BASES = "ACGT"
_COMP = {"A": "T", "T": "A", "C": "G", "G": "C"}


def _ring_z_positions(z_lo, z_hi, spacing):
    """z heights for the ring stack, spaced `spacing` nm, anchored at the equator (z=0 if the
    profile straddles it, else the midpoint). Returns a sorted ascending list."""
    if z_lo <= 0.0 <= z_hi:
        zc = 0.0
    else:
        zc = 0.5 * (z_lo + z_hi)
    zs = []
    z = zc
    while z <= z_hi + 1e-9:
        zs.append(z)
        z += spacing
    z = zc - spacing
    while z >= z_lo - 1e-9:
        zs.append(z)
        z -= spacing
    zs.sort()
    return zs


def build_rings(shape, radius=12.0, aspect=1.0, exponent=2.0, rise_nm=0.34,
                ring_spacing_nm=HELIX_DIAM_NM, seed=1):
    """Build the stacked-ring nucleotide model for a surface of revolution.

    Returns (nts, strands, rings) where:
      nts     : list of dict(pos, a1, a3, base, strand)  -- pos/a1/a3 are 3-vectors in oxDNA units
      strands : list of nucleotide-index lists, each 5'->3'.  strands[0] is the scaffold.
      rings   : list of dict(z_nm, r_nm, n_nt, scaffold_idxs) -- one per kept ring, for reporting.
    """
    r_of_z, z_hi, z_lo = full_profile(shape, radius, aspect, exponent)
    rng = np.random.RandomState(seed)

    zs = _ring_z_positions(z_lo, z_hi, ring_spacing_nm)
    rise_u = rise_nm / NM_PER_UNIT

    nts = []
    scaffold = []
    rings = []
    dir_sign = 1.0  # alternate ring winding direction (zig-zag stack, DNAxiS-style dirbit)

    for z_nm in zs:
        r_nm = float(r_of_z(z_nm))
        if r_nm <= 0.0:
            continue
        circ_nm = 2.0 * math.pi * r_nm
        n = int(round(circ_nm / rise_nm))
        if n < MIN_RING_NT:
            continue
        r_u = r_nm / NM_PER_UNIT
        z_u = z_nm / NM_PER_UNIT
        idxs = []
        for k in range(n):
            theta = dir_sign * (2.0 * math.pi * k / n)
            ct, st = math.cos(theta), math.sin(theta)
            pos = np.array([r_u * ct, r_u * st, z_u])
            # a3 = local helix axis = tangent in the direction of increasing k (backbone dir)
            a3 = np.array([-dir_sign * st, dir_sign * ct, 0.0])
            # a1 = base vector: points from backbone toward the ring's central axis (radially in)
            a1 = np.array([-ct, -st, 0.0])
            i = len(nts)
            nts.append({"pos": pos, "a1": a1, "a3": a3,
                        "base": _BASES[rng.randint(4)], "strand": 0})
            scaffold.append(i)
            idxs.append(i)
        rings.append({"z_nm": z_nm, "r_nm": r_nm, "n_nt": n, "scaffold_idxs": idxs})
        dir_sign = -dir_sign

    strands = [scaffold]
    # one antiparallel complementary staple per ring, offset across the duplex from the scaffold
    for ring in rings:
        stap = []
        sid = len(strands)
        for i in reversed(ring["scaffold_idxs"]):
            s = nts[i]
            com = s["pos"] + 2.0 * BACKBONE_RADIUS * s["a1"]  # across duplex, toward the axis
            j = len(nts)
            nts.append({"pos": com, "a1": -s["a1"], "a3": -s["a3"],
                        "base": _COMP[s["base"]], "strand": sid})
            stap.append(j)
        strands.append(stap)

    return nts, strands, rings


def _write_oxdna(nts, strands, out_dir, box):
    """Write native oxDNA design.top + design.oxdna (same conventions as route/emit.py)."""
    os.makedirs(out_dir, exist_ok=True)
    N = len(nts)
    nb3 = [-1] * N
    nb5 = [-1] * N
    sid = [0] * N
    for s, strand in enumerate(strands):
        for k, idx in enumerate(strand):
            sid[idx] = s + 1
            nb5[idx] = strand[k - 1] if k > 0 else -1
            nb3[idx] = strand[k + 1] if k < len(strand) - 1 else -1
    top = os.path.join(out_dir, "design.top")
    with open(top, "w") as f:
        f.write("%d %d\n" % (N, len(strands)))
        for i in range(N):
            f.write("%d %s %d %d\n" % (sid[i], nts[i]["base"], nb3[i], nb5[i]))
    conf = os.path.join(out_dir, "design.oxdna")
    with open(conf, "w") as f:
        f.write("t = 0\nb = %.1f %.1f %.1f\nE = 0 0 0\n" % (box, box, box))
        for nt in nts:
            p, a1, a3 = nt["pos"], nt["a1"], nt["a3"]
            f.write("%.4f %.4f %.4f %.4f %.4f %.4f %.4f %.4f %.4f 0 0 0 0 0 0\n"
                    % (p[0], p[1], p[2], a1[0], a1[1], a1[2], a3[0], a3[1], a3[2]))
    return conf, top


def rings_to_oxdna(shape, out_dir, radius=12, aspect=1.0, exponent=2.0, rise_nm=0.34):
    """Generate a DNAxiS-style stacked-ring surface of revolution and emit native oxDNA.

    Args:
        shape: one of sphere/hemisphere, ellipsoid, capsule, cylinder/tube, cone, paraboloid,
               superquadric, vase (any family in caddna_harness.geom_profiles.full_profile).
        out_dir: directory to write design.top / design.oxdna into (created if needed).
        radius: equatorial radius R in nm.
        aspect: axial knob (e.g. ellipsoid polar/equatorial ratio c/R).
        exponent: superquadric exponent (ignored by most shapes).
        rise_nm: nucleotide arc spacing along a ring (~0.34 nm).

    Returns dict: {"top", "oxdna", "n_nt", "scaffold_nt", "n_rings"}.
    """
    nts, strands, rings = build_rings(shape, radius=radius, aspect=aspect,
                                      exponent=exponent, rise_nm=rise_nm)
    if not nts:
        raise ValueError("no rings produced for shape=%r R=%s (profile too small?)" % (shape, radius))
    # cubic box comfortably larger than the structure's extent
    P = np.array([nt["pos"] for nt in nts])
    ext = float(np.abs(P).max())
    box = 2.0 * ext + 20.0
    conf, top = _write_oxdna(nts, strands, out_dir, box)
    return {"top": top, "oxdna": conf,
            "n_nt": len(nts),
            "scaffold_nt": len(strands[0]) if strands else 0,
            "n_rings": len(rings)}
