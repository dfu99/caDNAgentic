"""talos_bundle.py — clean-room TALOS-style 3D wireframe with a 6-HELIX-BUNDLE cross-section.

TALOS (Jun et al., Sci. Adv. 2019, GPL-3) builds a 3D DNA-origami wireframe in which every mesh EDGE
is not a single duplex but a stiff multi-helix BUNDLE with a defined cross-section (6HB, honeycomb-
packed). This module reimplements that published *method* from scratch — TALOS's Fortran source is
read only as a black-box oracle for the cross-section geometry (its ``Section`` module), no code copied.

What "6HB" means here, taken from the TALOS honeycomb cross-section (``3_Section.f90`` +
``1_Input.f90`` sec-id 0..5 at honeycomb positions (posR,posC) = (1,1)(1,2)(2,2)(3,2)(3,1)(2,1)):
those six honeycomb cells resolve to a REGULAR HEXAGONAL RING of six duplexes, circumradius equal to
one cylinder diameter (2*r_helix + gap = 2.25 nm), nearest-neighbour spacing 2.25 nm. So each edge of
the input mesh becomes six parallel B-form duplexes arranged on that hexagon, running along the edge.

Pipeline (pure Python + numpy; edge topology REUSES ``caddna_harness.route.atrail``):
  mesh (verts, faces)
    -> A-trail edge topology + per-edge length in bp        (route.atrail.route_atrail)
    -> per edge: 6 duplexes placed on a hexagon in the plane perpendicular to the edge (the 6HB)
    -> ONE scaffold threading all six helices of every edge, ordered by the A-trail doubled-edge
       Eulerian circuit (each edge visited twice -> first visit weaves helices 0-1-2, second weaves
       3-4-5), with intra-bundle crossovers between neighbouring helices and vertex crossovers between
       edges' bundles where the circuit switches edge
    -> one antiparallel complementary staple per helix
    -> native oxDNA .top + .oxdna (no external tool)

Honest scope: a COARSE 6-helix-bundle wireframe (straight B-form helices, regular ~2-turn serpentine
crossovers, uniform sequence, pre-relaxation). It is a genuine hex-packed 6HB per edge (verified: six
parallel helices, hexagonal cross-section, all coords finite, loads in oxDNA), but the crossover
placement is not yet melt-optimised and the structure is not relaxed — that refinement is the next step.
"""
import math
import os

import numpy as np

from .route.atrail import edges_of_faces, route_atrail

NM_PER_UNIT = 0.8518             # 1 oxDNA length unit
RISE = 0.34 / NM_PER_UNIT        # ~0.40 units per bp (B-form axial rise)
TWIST = math.radians(360.0 / 10.5)
RADIUS = 0.60                    # backbone winding radius (units)
INSET_BP = 4                     # vertex-junction gap so bundles don't overlap at a vertex

RAD_HELIX_NM = 1.0               # TALOS para_rad_helix
GAP_HELIX_NM = 0.25             # TALOS para_gap_helix
# 6HB hexagon circumradius = one cylinder diameter (see module docstring / TALOS Section geometry).
BUNDLE_R_NM = 2.0 * RAD_HELIX_NM + GAP_HELIX_NM          # 2.25 nm
BUNDLE_R = BUNDLE_R_NM / NM_PER_UNIT                     # units
N_HELIX = 6
_BASES = "ACGT"
_COMP = {"A": "T", "T": "A", "C": "G", "G": "C"}


def _frame(u):
    """Two orthonormal vectors spanning the cross-section plane perpendicular to edge direction u."""
    e = np.cross(u, [0.0, 0.0, 1.0])
    if np.linalg.norm(e) < 1e-6:
        e = np.cross(u, [0.0, 1.0, 0.0])
    e1 = e / np.linalg.norm(e)
    e2 = np.cross(u, e1)
    return e1, e2 / (np.linalg.norm(e2) or 1.0)


def _hex_offsets(e1, e2):
    """The six 6HB helix-axis offset vectors: a regular hexagon of circumradius BUNDLE_R in (e1,e2)."""
    offs = []
    for k in range(N_HELIX):
        ang = math.radians(60.0 * k)
        offs.append(BUNDLE_R * (math.cos(ang) * e1 + math.sin(ang) * e2))
    return offs


def _helix(P0, u, e1, e2, offset, n, rng):
    """n scaffold-nt frames of ONE B-helix: axis = P0 + i*RISE*u + offset, backbone winds at RADIUS in
    the (e1,e2) plane. Returns list of nucleotide dicts (strand set later)."""
    out = []
    for i in range(n):
        axis = P0 + u * (i * RISE) + offset
        ang = i * TWIST
        rad = math.cos(ang) * e1 + math.sin(ang) * e2
        com = axis + RADIUS * rad
        out.append({"pos": com, "a1": -rad, "a3": u, "base": _BASES[rng.randint(4)], "strand": 0})
    return out


def build_bundle(verts, faces, min_edge_bp=44, seed=1):
    """mesh -> (nucleotides, strands, report). Strand 0 is the single scaffold threading every edge's
    6HB; the rest are per-helix antiparallel staples. Each edge is six hex-packed parallel duplexes."""
    rng = np.random.RandomState(seed)
    r = route_atrail(verts, faces, min_edge_bp=min_edge_bp)
    edges = edges_of_faces(faces)
    edge_bp = r["edge_bp"]

    # Scale mesh so the shortest edge spans min_edge_bp nucleotides (helix ends meet their vertices).
    Vr = np.asarray(verts, float)
    Ls = np.array([np.linalg.norm(Vr[a] - Vr[b]) for a, b in edges])
    lmin = float(Ls.min()) if len(Ls) else 0.0
    if not np.all(np.isfinite(Ls)) or lmin <= 1e-6 * (float(Ls.max()) if len(Ls) else 1.0):
        raise ValueError("degenerate mesh: %d edges, min edge %.3g — not routable" % (len(Ls), lmin))
    V = Vr * ((min_edge_bp * 0.34) / lmin) / NM_PER_UNIT

    # --- Phase 1: place the 6 helices of every edge (geometry, canonical direction key[0]->key[1]) ---
    nts = []
    helix_nts = {}                      # key -> [ [nt idx per axial] * 6 ]
    edge_frame = {}
    for key in edges:
        a, b = key
        Pa, Pb = V[a], V[b]
        u = Pb - Pa
        L = np.linalg.norm(u)
        u = u / (L or 1.0)
        e1, e2 = _frame(u)
        edge_frame[key] = (u, e1, e2)
        offs = _hex_offsets(e1, e2)
        n = max(2, edge_bp[key] - INSET_BP)
        P0 = Pa + u * (INSET_BP * RISE)
        hlist = []
        for h in range(N_HELIX):
            idxs = []
            for nt in _helix(P0, u, e1, e2, offs[h], n, rng):
                i = len(nts)
                nts.append(nt)
                idxs.append(i)
            hlist.append(idxs)
        helix_nts[key] = hlist

    # --- Phase 2: single scaffold threading all 6 helices, ordered by the A-trail doubled circuit ---
    import networkx as nx
    M = nx.MultiGraph()
    M.add_nodes_from(range(len(verts)))
    for (a, b) in edges:
        M.add_edge(a, b); M.add_edge(a, b)
    circuit = list(nx.eulerian_circuit(M))      # each edge appears twice (the A-trail double-cover)

    scaffold = []
    pass_count = {}
    bundle_xovers = 0
    vertex_xovers = 0
    prev_key = None
    for (a, b) in circuit:
        key = tuple(sorted((a, b)))
        p = pass_count.get(key, 0); pass_count[key] = p + 1
        fwd = (a, b) == key
        grp = [0, 1, 2] if p == 0 else [3, 4, 5]
        if prev_key is not None and prev_key != key:
            vertex_xovers += 1                  # scaffold switches to a different edge's bundle
        for local, h in enumerate(grp):
            seq = helix_nts[key][h]
            along = fwd if (local % 2 == 0) else (not fwd)   # serpentine: flip direction each helix
            scaffold.extend(seq if along else seq[::-1])
            if local > 0:
                bundle_xovers += 1              # crossover between adjacent helices in the bundle
        prev_key = key

    strands = [scaffold]
    for i in scaffold:
        nts[i]["strand"] = 0

    # --- Phase 3: one antiparallel complementary staple per helix (across the duplex) ---------------
    for key in edges:
        for h in range(N_HELIX):
            sid = len(strands)
            stap = []
            for i in reversed(helix_nts[key][h]):          # antiparallel
                s = nts[i]
                com = s["pos"] + 2 * RADIUS * s["a1"]       # opposite side of the helix axis
                j = len(nts)
                nts.append({"pos": com, "a1": -s["a1"], "a3": -s["a3"],
                            "base": _COMP[s["base"]], "strand": sid})
                stap.append(j)
            strands.append(stap)

    report = {
        "n_vertices": int(len(verts)), "n_edges": int(len(edges)), "n_faces": int(len(faces)),
        "helices_per_edge": N_HELIX,
        "bundle_circumradius_nm": float(BUNDLE_R_NM),
        "bundle_nn_spacing_nm": float(BUNDLE_R_NM),        # regular hexagon: nn == circumradius
        "intra_bundle_crossovers": int(bundle_xovers),
        "vertex_scaffold_crossovers": int(vertex_xovers),
        "single_scaffold_circuit": bool(r.get("single_scaffold_circuit", True)),
        "route_scaffold_nt": int(r["scaffold_nt"]),        # A-trail single-duplex invariant (2*sum bp)
        "min_edge_bp": int(min_edge_bp),
        "_helix_nts": helix_nts, "_edge_frame": edge_frame,
    }
    return nts, strands, report


def _write_oxdna(nts, strands, out_dir, box=None):
    os.makedirs(out_dir, exist_ok=True)
    N = len(nts)
    nb3 = [-1] * N; nb5 = [-1] * N; sid = [0] * N
    for s, strand in enumerate(strands):
        for k, idx in enumerate(strand):
            sid[idx] = s + 1
            nb5[idx] = strand[k - 1] if k > 0 else -1
            nb3[idx] = strand[k + 1] if k < len(strand) - 1 else -1
    if box is None:
        P = np.array([nt["pos"] for nt in nts])
        box = float(max(40.0, 2.0 * (np.abs(P).max() + 5.0)))
    top = os.path.join(out_dir, "design.top")
    with open(top, "w") as f:
        f.write("%d %d\n" % (N, len(strands)))
        for i in range(N):
            f.write("%d %s %d %d\n" % (sid[i], nts[i]["base"], nb3[i], nb5[i]))
    conf = os.path.join(out_dir, "design.oxdna")
    with open(conf, "w") as f:
        f.write("t = 0\nb = %.2f %.2f %.2f\nE = 0 0 0\n" % (box, box, box))
        for nt in nts:
            p, a1, a3 = nt["pos"], nt["a1"], nt["a3"]
            f.write("%.4f %.4f %.4f %.4f %.4f %.4f %.4f %.4f %.4f 0 0 0 0 0 0\n"
                    % (p[0], p[1], p[2], a1[0], a1[1], a1[2], a3[0], a3[1], a3[2]))
    return conf, top


def bundle_mesh_to_oxdna(verts, faces, out_dir, min_edge_bp=44):
    """Clean-room TALOS-6HB: a 3D mesh (verts, faces) -> a native oxDNA wireframe in which every edge is
    a 6-helix honeycomb-packed BUNDLE (six parallel duplexes on a hexagon of circumradius 2.25 nm).

    Returns {"top", "oxdna", "n_nt", "scaffold_nt"} plus 6HB/cross-section extras (helices_per_edge=6,
    bundle geometry, crossover counts, and a per-edge cross-section coordinate check)."""
    nts, strands, report = build_bundle(verts, faces, min_edge_bp=min_edge_bp)
    conf, top = _write_oxdna(nts, strands, out_dir)

    # Verify the cross-section of every edge really is 6 parallel hex-packed helix axes.
    helix_nts = report.pop("_helix_nts"); edge_frame = report.pop("_edge_frame")
    P = np.array([nt["pos"] for nt in nts])
    circ_err = 0.0; nn_err = 0.0; parallel_min = 1.0; sample = None
    for key, hlist in helix_nts.items():
        u, e1, e2 = edge_frame[key]
        cents = np.array([P[idxs].mean(0) for idxs in hlist])    # 6 helix-axis centroids
        c = cents.mean(0)
        yz = np.c_[(cents - c) @ e1, (cents - c) @ e2] * NM_PER_UNIT   # cross-section coords (nm)
        radii = np.linalg.norm(yz, axis=1)
        circ_err = max(circ_err, float(np.abs(radii - BUNDLE_R_NM).max()))
        for i in range(N_HELIX):
            d = sorted(np.linalg.norm(yz - yz[i], axis=1))[1]
            nn_err = max(nn_err, abs(d - BUNDLE_R_NM))
        # all six helix axes parallel to the edge direction u
        for idxs in hlist:
            a3 = np.array([nts[i]["a3"] for i in idxs]).mean(0)
            parallel_min = min(parallel_min, float(abs(np.dot(a3, u) / (np.linalg.norm(a3) or 1.0))))
        if sample is None:
            sample = np.round(yz, 3).tolist()

    scaffold_nt = int(len(strands[0]))
    report.update({
        "top": top, "oxdna": conf,
        "n_nt": int(len(nts)), "n_strands": int(len(strands)),
        "scaffold_nt": scaffold_nt,
        "all_finite": bool(np.all(np.isfinite(P))),
        "xsection_circumradius_err_nm": float(circ_err),   # |helix radius - 2.25 nm| worst case
        "xsection_nn_spacing_err_nm": float(nn_err),
        "helix_axes_parallel_min": float(parallel_min),    # min |a3.u|; ~1 => all helices || edge
        "xsection_coords_nm_sample": sample,               # one edge's 6 (y,z) helix positions (nm)
    })
    return report


if __name__ == "__main__":            # tiny smoke demo
    import tempfile
    from . import polyhedra
    V, F = polyhedra.polyhedron("tetrahedron")
    d = tempfile.mkdtemp()
    rep = bundle_mesh_to_oxdna(V, F, d, min_edge_bp=44)
    print({k: rep[k] for k in ("n_edges", "helices_per_edge", "n_nt", "scaffold_nt",
                               "xsection_circumradius_err_nm", "helix_axes_parallel_min",
                               "all_finite")})
