"""DNAxiS-style RING-BASED surface-of-revolution generation (self-contained).

This is the "sphere from concentric rings" path -- DISTINCT from the native icosphere
MESH engine in ``caddna_harness.route.emit`` (which routes an A-trail over a triangle
mesh). Here the object is built the way DNAxiS builds a surface of revolution: given a
profile r(z), stack coaxial circular DNA duplex rings along z (each ring a closed circle
of DNA at radius r(z)), thread one scaffold strand through the whole stack, complete each
ring's duplex with an antiparallel complementary strand, and WEAVE that complement between
adjacent rings with double-crossover (DX) staples. Then emit native oxDNA (.top + .oxdna).

Clean-room note
---------------
The reference DNAxiS source under ``.repos/dnaxis`` is GPL-v3 (copyleft). NONE of its code
is used or copied here. The geometry below is derived from first principles: a ring is a
circle of radius r(z); a B-DNA duplex twists ~34.3 deg/bp (10.5 bp/turn) about its own axis;
adjacent rings sit ~2 nm apart and are stitched by staple crossovers. We independently
re-derived, from the DNAxiS *paper concepts* (Ring bp/turn, bases-between-crossovers,
inter-helical spacing), the invariants used here -- no lines of the GPL implementation are
reproduced. The oxDNA writer follows the same in-package conventions as ``route/emit.py``
(a1 points from the backbone toward the helix axis, a3 is the local helix axis;
1 oxDNA length unit = 0.8518 nm; topology line ``strand base neighbor_3 neighbor_5``;
strands stored 5'->3').

Geometry model (upgraded to full fidelity)
------------------------------------------
* Ring spacing along z is the DNA inter-helical distance (~2 nm).
* Ring circumference = 2*pi*r(z); nucleotides at ~0.34 nm arc spacing -> n_bp per ring.
* PER-BASE HELICAL TWIST: each ring is a real B-DNA duplex whose two backbones spiral around
  the ring centerline. The base vector a1 ROTATES by ~34.3 deg per base about the local
  tangent (a3), instead of pointing at a fixed radial direction. The twist is quantized to an
  integer number of turns per ring so the duplex closes on itself with no seam.
* SCAFFOLD: one continuous strand spiraling through every ring (ring 0 -> 1 -> ...). The
  backbone jump from the end of ring i to the start of ring i+1 is an inter-ring scaffold
  crossover.
* INTER-RING DX CROSSOVERS: the complementary (staple) strand is broken into arcs at a fixed
  set of azimuthal crossover columns and WOVEN between adjacent rings in a brick pattern --
  each staple runs along an arc of ring i, crosses to ring i+1 at a column, and runs back
  along ring i+1. Adjacent rings are therefore physically stitched by staple crossovers, not
  by the scaffold spiral alone.
* Every scaffold base is paired by exactly one staple base (a partition of the arcs), so the
  duplex is complete and the structure loads in oxDNA.

Honest scope: this is still a COARSE, pre-relaxation model (idealized circular rings, uniform
arc spacing, crossover backbone jumps of ~inter-helical length rather than relaxed junction
geometry). It is a valid, loadable oxDNA structure with correct helical twist and real
inter-ring crossover topology -- not a molecular-dynamics-relaxed design.

Public entry point
------------------
    rings_to_oxdna(shape, out_dir, radius=12, aspect=1.0, exponent=2.0)
        -> {"top", "oxdna", "n_nt", "scaffold_nt", "n_rings", "n_crossovers"}
"""
import math
import os

import numpy as np

from caddna_harness.geom_profiles import full_profile

NM_PER_UNIT = 0.8518          # 1 oxDNA length unit = 0.8518 nm
INTERHELICAL_NM = 2.0         # ring-to-ring spacing along z (DNA duplex inter-helical distance)
BACKBONE_RADIUS = 0.60        # backbone offset from the duplex axis (oxDNA units); matches route/emit.py
BP_PER_TURN = 10.5            # B-DNA helical period -> 360/10.5 = 34.29 deg per base
TWIST_DEG_PER_BP = 360.0 / BP_PER_TURN
BASES_BETWEEN_XOVERS = 21     # ~2 helical turns between inter-ring crossovers (DNAxiS-like spacing)
MAX_XOVER_COLS = 12           # cap on crossover columns per ring stack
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
                ring_spacing_nm=INTERHELICAL_NM, seed=1):
    """Build the stacked-ring nucleotide model for a surface of revolution.

    Returns (nts, strands, rings, meta) where:
      nts     : list of dict(pos, a1, a3, base, strand) -- pos/a1/a3 are 3-vectors in oxDNA units
      strands : list of nucleotide-index lists, each 5'->3'.  strands[0] is the scaffold.
      rings   : list of dict(z_nm, r_nm, n_nt, twist_deg, scaffold_idxs) -- one per kept ring
      meta    : dict(n_crossovers, n_xover_cols) -- inter-ring DX crossover bookkeeping
    """
    r_of_z, z_hi, z_lo = full_profile(shape, radius, aspect, exponent)
    rng = np.random.RandomState(seed)

    zs = _ring_z_positions(z_lo, z_hi, ring_spacing_nm)
    z_hat = np.array([0.0, 0.0, 1.0])

    nts = []
    scaffold = []
    rings = []
    dir_sign = 1.0  # alternate ring winding direction (zig-zag stack) so the inter-ring scaffold
                    # jump stays short and neighboring rings twist-match at the seam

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
        # Quantize the total helical twist to an INTEGER number of turns so the duplex closes on
        # itself (a1 at base 0 == a1 after n bases) with no seam. twist_eff stays close to B-DNA's
        # 34.29 deg/bp; report it for evidence.
        turns = max(1, int(round(n / BP_PER_TURN)))
        twist_eff = 2.0 * math.pi * turns / n           # radians per base, ~ 34.3 deg
        idxs = []
        for k in range(n):
            theta = dir_sign * (2.0 * math.pi * k / n)
            ct, st = math.cos(theta), math.sin(theta)
            axis_pos = np.array([r_u * ct, r_u * st, z_u])   # duplex axis point on the ring
            # local orthonormal frame at this base: a3 = tangent (helix axis direction),
            # radial_in and z_hat span the plane the backbones spiral in.
            a3 = np.array([-dir_sign * st, dir_sign * ct, 0.0])
            radial_in = np.array([-ct, -st, 0.0])
            phi = k * twist_eff                              # PER-BASE helical phase
            # a1 = base vector = from backbone toward the duplex axis; it ROTATES about a3 per base.
            a1 = math.cos(phi) * radial_in + math.sin(phi) * z_hat
            backbone = axis_pos + BACKBONE_RADIUS * a1       # scaffold backbone spirals off-axis
            i = len(nts)
            nts.append({"pos": backbone, "a1": a1, "a3": a3, "axis": axis_pos,
                        "base": _BASES[rng.randint(4)], "strand": 0})
            scaffold.append(i)
            idxs.append(i)
        rings.append({"z_nm": z_nm, "r_nm": r_nm, "n_nt": n,
                      "twist_deg": math.degrees(twist_eff), "scaffold_idxs": idxs})
        dir_sign = -dir_sign

    strands = [scaffold]

    # ---- build the antiparallel complementary (staple) nt for every scaffold base -------------
    # The staple backbone sits on the OPPOSITE side of the duplex axis from the scaffold backbone,
    # so the two strands spiral around the same axis -> a proper twisted B-DNA duplex.
    partner = {}
    for ring in rings:
        for i in ring["scaffold_idxs"]:
            s = nts[i]
            j = len(nts)
            nts.append({"pos": s["axis"] - BACKBONE_RADIUS * s["a1"],
                        "a1": -s["a1"], "a3": -s["a3"], "axis": s["axis"],
                        "base": _COMP[s["base"]], "strand": -1})   # strand assigned below
            partner[i] = j

    n_rings = len(rings)
    if n_rings == 0:
        return nts, strands, rings, {"n_crossovers": 0, "n_xover_cols": 0}

    # ---- crossover columns: a fixed set of azimuths shared by every ring ----------------------
    min_n = min(ring["n_nt"] for ring in rings)
    equator_n = max(ring["n_nt"] for ring in rings)
    K = max(2, min(int(round(equator_n / BASES_BETWEEN_XOVERS)), min_n // 2, MAX_XOVER_COLS))

    def _azimuth(idx):
        p = nts[idx]["axis"]
        return math.atan2(p[1], p[0]) % (2.0 * math.pi)

    # group each ring's staple partners into K azimuthal arcs (columns)
    ring_arcs = []                     # ring_arcs[i][j] = list of staple nt indices (col j of ring i)
    for ring in rings:
        arcs = [[] for _ in range(K)]
        for i in ring["scaffold_idxs"]:
            col = int(_azimuth(i) / (2.0 * math.pi / K)) % K
            arcs[col].append(partner[i])
        # order each arc by azimuth for a clean run
        for j in range(K):
            arcs[j].sort(key=_azimuth)
        ring_arcs.append(arcs)

    # ---- weave the staple arcs into DX crossover strands (brick pattern) ----------------------
    # arc(i,j) crosses UPWARD to ring i+1 when (i+j) is even; the reciprocal arc(i+1,j) then wants
    # to cross DOWN to ring i (verified reciprocal), so exactly one crossover forms per (i,i+1,j)
    # with (i+j) even. Each arc is consumed once -> a partition of the complement.
    consumed = [[False] * K for _ in range(n_rings)]
    strands_out = []
    n_crossovers = 0

    def _dist(a, b):
        return float(np.linalg.norm(nts[a]["pos"] - nts[b]["pos"]))

    def _join(seqA, seqB):
        """Concatenate two arcs into one strand, choosing arc orientations that MINIMIZE the
        crossover backbone jump (|last(seqA) - first(seqB)|). Returns the merged index list."""
        best, out = None, None
        for A in (seqA, seqA[::-1]):
            for B in (seqB, seqB[::-1]):
                d = _dist(A[-1], B[0])
                if best is None or d < best:
                    best, out = d, A + B
        return out

    for i in range(n_rings - 1):
        for j in range(K):
            if (i + j) % 2 != 0:
                continue
            a, b = ring_arcs[i][j], ring_arcs[i + 1][j]
            if not a and not b:
                continue
            if a and b:
                strands_out.append(_join(a, b))
                consumed[i][j] = consumed[i + 1][j] = True
                n_crossovers += 1
            elif a:
                strands_out.append(list(a)); consumed[i][j] = True
            else:
                strands_out.append(list(b)); consumed[i + 1][j] = True

    # any arc not consumed by a crossover (stack boundaries / empty neighbor) -> single-ring staple
    for i in range(n_rings):
        for j in range(K):
            if not consumed[i][j] and ring_arcs[i][j]:
                strands_out.append(list(ring_arcs[i][j]))

    # register staple strands + their strand ids
    for stap in strands_out:
        sid = len(strands)
        for idx in stap:
            nts[idx]["strand"] = sid
        strands.append(stap)

    return nts, strands, rings, {"n_crossovers": n_crossovers, "n_xover_cols": K}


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

    Each ring is a B-DNA duplex with proper per-base helical twist about its own centerline, and
    adjacent rings are stitched by inter-ring double-crossover (DX) staples.

    Args:
        shape: one of sphere/hemisphere, ellipsoid, capsule, cylinder/tube, cone, paraboloid,
               superquadric, vase (any family in caddna_harness.geom_profiles.full_profile).
        out_dir: directory to write design.top / design.oxdna into (created if needed).
        radius: equatorial radius R in nm.
        aspect: axial knob (e.g. ellipsoid polar/equatorial ratio c/R).
        exponent: superquadric exponent (ignored by most shapes).
        rise_nm: nucleotide arc spacing along a ring (~0.34 nm).

    Returns dict: {"top", "oxdna", "n_nt", "scaffold_nt", "n_rings", "n_crossovers"}.
    """
    nts, strands, rings, meta = build_rings(shape, radius=radius, aspect=aspect,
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
            "n_rings": len(rings),
            "n_crossovers": meta["n_crossovers"]}
