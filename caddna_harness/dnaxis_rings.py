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

Minimised inter-ring crossover jumps
------------------------------------
Rings sit ~2 nm apart along z, so a NAIVE inter-ring crossover that connects fixed base indices
jumps the whole ~2 nm gap and over-stretches the backbone bond (bond p99 ~2.0 nm -- fails the
physical-integrity gate). Real DX crossovers instead connect the two nucleotides whose BACKBONE
SITES are closest. Because each base's backbone spirals off-axis by BACKBONE_RADIUS along a1
(whose z-component is +-BACKBONE_RADIUS*sin(phi)), one ring's base can lean UP toward the ring
above while the neighbour's base leans DOWN -- shrinking the jump from ~2 nm to ~1 nm. We apply
that same "minimise the crossover backbone bond" technique ``caddna_harness.cadnano_staples``
uses for the honeycomb lattice, on BOTH inter-ring crossover kinds:
  * the SCAFFOLD seam (ring i -> i+1): each ring's entry base (a cyclic rotation of its traversal)
    is chosen so the seam connects the closest pair of scaffold backbone sites across the gap;
  * each STAPLE reciprocal double-crossover: the crossover location is searched over a small
    azimuthal window on each ring and placed at the pair minimising the worse of its two
    half-crossover backbone bonds.
Geometry (ring shape/coords/twist) is UNCHANGED -- only crossover PARTNER SELECTION moves. A hard
floor remains at the POLES, where adjacent rings differ in radius by >2 nm and no phase choice can
close the gap; those few polar crossovers stay long (this is real geometry, not a bug).

Honest scope: this is still a COARSE, pre-relaxation model (idealized circular rings, uniform
arc spacing). It is a valid, loadable oxDNA structure with correct helical twist and real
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
POS_BACK = -0.4               # oxDNA backbone-site offset along a1 (structure_evals uses the SAME):
                              # the loaded backbone site = com + POS_BACK*a1. We emit com so that
                              # this reconstructs the intended backbone `pos` (see _write_oxdna).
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
    rings = []
    dir_sign = 1.0  # alternate ring winding direction (zig-zag stack) so neighboring rings
                    # twist-match at the seam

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
            idxs.append(i)
        rings.append({"z_nm": z_nm, "r_nm": r_nm, "n_nt": n,
                      "twist_deg": math.degrees(twist_eff), "scaffold_idxs": idxs})
        dir_sign = -dir_sign

    n_rings = len(rings)

    def _dist(a, b):
        return float(np.linalg.norm(nts[a]["pos"] - nts[b]["pos"]))

    # ---- SCAFFOLD: one continuous strand through the whole stack. Each ring's ENTRY base (a
    # cyclic rotation of its azimuthal traversal) is chosen to MINIMISE the inter-ring scaffold
    # seam backbone jump: connect the pair of scaffold backbone sites that sit closest across the
    # ~2 nm ring gap. Ring geometry is unchanged -- only WHERE the spiral crosses moves. -------
    scaffold = []
    prev_exit = None
    for ring in rings:
        idxs = ring["scaffold_idxs"]
        n = len(idxs)
        if prev_exit is None:
            s = 0
        else:
            s = min(range(n), key=lambda t: _dist(prev_exit, idxs[t]))
        order = [idxs[(s + k) % n] for k in range(n)]       # full ring, rotated start
        scaffold.extend(order)
        prev_exit = order[-1]                                # exit is azimuth-adjacent to entry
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

    if n_rings == 0:
        return nts, strands, rings, {"n_crossovers": 0, "n_xover_cols": 0}

    # ---- inter-ring DX crossovers, placed to MINIMISE the crossover backbone jump -------------
    def _azimuth(idx):
        p = nts[idx]["axis"]
        return math.atan2(p[1], p[0]) % (2.0 * math.pi)

    def _angdist(a, b):
        d = abs(a - b) % (2.0 * math.pi)
        return min(d, 2.0 * math.pi - d)

    # staple bases per ring, ordered by azimuth (a cyclic run around the ring)
    ring_stap = []
    ring_pos = []                      # ring_pos[i][idx] -> position of idx within ring_stap[i]
    for ring in rings:
        sl = sorted((partner[i] for i in ring["scaffold_idxs"]), key=_azimuth)
        ring_stap.append(sl)
        ring_pos.append({b: k for k, b in enumerate(sl)})

    min_n = min(ring["n_nt"] for ring in rings)
    equator_n = max(ring["n_nt"] for ring in rings)
    K = max(2, min(int(round(equator_n / BASES_BETWEEN_XOVERS)), min_n // 2, MAX_XOVER_COLS))

    # Undirected staple adjacency. Seed each ring as its full azimuth CYCLE (the ~0.34 nm
    # along-ring backbone bonds); then reciprocal double-crossovers rewire it between rings.
    adj = {}

    def _add(a, b):
        adj.setdefault(a, set()).add(b)
        adj.setdefault(b, set()).add(a)

    def _rem(a, b):
        adj.get(a, set()).discard(b)
        adj.get(b, set()).discard(a)

    for sl in ring_stap:
        m = len(sl)
        for k in range(m):
            _add(sl[k], sl[(k + 1) % m])

    def _nbr(i, b, step):
        sl = ring_stap[i]
        return sl[(ring_pos[i][b] + step) % len(sl)]

    # Per seam (ring i -> i+1) place ~XPS inter-ring crossovers (same count the fixed-column brick
    # pattern gave: the number of columns with (i+j) even). Each crossover is a SINGLE bond between
    # the pair (p on ring i, q on ring i+1) whose backbone sites are closest -- but only ~10% of
    # bases are "good-lean" partners (one backbone leaning up toward ring i+1 meeting one leaning
    # down), so we do NOT anchor crossovers to fixed azimuth columns (a column window usually holds
    # NO good-lean base). Instead we pick the globally-lowest-distance pairs, greedily spread around
    # the ring (min azimuthal separation) so coverage stays uniform. This drives every reducible
    # seam to its geometric floor; only the pole seams (adjacent-ring radius gap > 2 nm) stay long.
    # The crossover reroutes the weave (p crosses to q; freed ends pn,qn become termini); a
    # `touched` guard keeps every base's degree valid so the complement stays a full single-cover.
    touched = set()
    n_crossovers = 0
    for i in range(n_rings - 1):
        sl_i, sl_j = ring_stap[i], ring_stap[i + 1]
        if len(sl_i) < 3 or len(sl_j) < 3:
            continue
        xps = sum(1 for j in range(K) if (i + j) % 2 == 0)   # crossovers this seam (unchanged count)
        Bpos = np.array([nts[b]["pos"] for b in sl_j])
        # best partner q (and its distance) for every base p on ring i
        cands = []
        for p in sl_i:
            dd = np.linalg.norm(Bpos - nts[p]["pos"], axis=1)
            k = int(dd.argmin())
            cands.append((float(dd[k]), p, sl_j[k]))
        cands.sort(key=lambda t: t[0])
        sep = 0.85 * (2.0 * math.pi / max(1, xps))           # min azimuthal spacing between xovers
        placed_az = []
        placed = 0
        for d, p, q in cands:
            if placed >= xps:
                break
            pn, qn = _nbr(i, p, +1), _nbr(i + 1, q, +1)
            quad = {p, pn, q, qn}
            if len(quad) < 4 or quad & touched:
                continue
            ap = _azimuth(p)
            if any(_angdist(ap, a) < sep for a in placed_az):
                continue
            _rem(p, pn); _rem(q, qn)          # open both rings just past the crossover point
            _add(p, q)                         # single short inter-ring crossover bond
            touched |= quad
            placed_az.append(ap)
            placed += 1
            n_crossovers += 1

    # Nick the woven cycles into finite staples (~NICK_EVERY bases) by opening spare along-ring
    # edges -- gives many antiparallel staple strands (n_strands >> 1) rather than one giant loop.
    NICK_EVERY = 32
    for i, sl in enumerate(ring_stap):
        m = len(sl)
        run = 0
        for k in range(m):
            a, b = sl[k], sl[(k + 1) % m]
            run += 1
            if run >= NICK_EVERY and b in adj.get(a, ()) \
                    and len(adj[a]) > 1 and len(adj[b]) > 1:
                _rem(a, b)                          # a strand terminus -- no bond here
                run = 0

    # ---- trace the staple adjacency into strands (open paths first, then any residual cycles) --
    staple_nodes = [partner[i] for ring in rings for i in ring["scaffold_idxs"]]
    seen = set()

    def _trace(start):
        chain = [start]
        seen.add(start)
        prev, cur = None, start
        while True:
            nxt = None
            for x in adj.get(cur, ()):
                if x != prev and x not in seen:
                    nxt = x
                    break
            if nxt is None:
                break
            chain.append(nxt); seen.add(nxt); prev, cur = cur, nxt
        return chain

    strands_out = []
    for b in staple_nodes:                          # path endpoints (degree <= 1) first
        if b not in seen and len(adj.get(b, ())) <= 1:
            strands_out.append(_trace(b))
    for b in staple_nodes:                           # remaining nodes lie on closed loops
        if b not in seen:
            strands_out.append(_trace(b))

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
            a1, a3 = nt["a1"], nt["a3"]
            # A conf's first 3 numbers are the oxDNA CENTRE (com), and a reader reconstructs the
            # backbone site as com + POS_BACK*a1 (structure_evals does exactly this). Our model's
            # backbone site is nt["pos"] = axis + BACKBONE_RADIUS*a1, so we must emit
            #     com = pos - POS_BACK*a1
            # for the loaded backbone to land back on `pos` (its full off-axis lean). The previous
            # writer emitted `pos` directly as com, which the POS_BACK step then pulled back to
            # axis + (BACKBONE_RADIUS+POS_BACK)*a1 -- only a THIRD of the lean -- inflating every
            # inter-ring crossover bond by ~0.7 nm. This restores the intended backbone geometry.
            p = nt["pos"] - POS_BACK * a1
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
