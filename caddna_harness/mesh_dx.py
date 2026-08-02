"""DX (double-crossover) wireframe geometry for mesh DNA origami — pyDAEDALUS-fidelity upgrade.

Clean-room re-implementation of the DAEDALUS/pyDAEDALUS DX construction from its PUBLISHED principles
(Veneziano et al., *Science* 2016; the pyDAEDALUS source in `.repos/pyDAEDALUS` is GPL and was read only
to understand the construction — NO code was copied). This module is self-contained (pure Python + numpy),
reusing only `caddna_harness.route.atrail` for the (already oracle-validated) A-trail routing TOPOLOGY.

Upgrade over `route/emit.py` (a coarse single-duplex wireframe):

  * each mesh EDGE is a proper DX MEMBER — two antiparallel B-DNA helices side by side (a duplex pair),
    offset TANGENTIALLY to the local surface so the wireframe still hugs the true polyhedron facets;
  * the two helices of every edge are bound by TWO reciprocal DX CROSSOVERS (the "double crossover"),
    placed a whole number of helical turns apart and PHASE-ALIGNED so the crossing backbones face each
    other (short, near-physical crossover bonds);
  * each edge carries a COMPLEMENTARY STAPLE set base-paired to the scaffold along both helices;
  * one scaffold routes the A-trail — each edge twice, once per helix — so the scaffold length is EXACTLY
    the oracle value  scaffold_nt = sum_edges 2 * edge_bp  (octahedron @ min_edge_bp=44 -> 1056);
  * adjacent edges are joined at each VERTEX by the continuous scaffold (a scaffold crossover in the
    routing sense) and the incident helices terminate at the shared vertex.

Honest scope (full vs approximate):
  FULL      — scaffold length == A-trail oracle; 2 antiparallel helices/edge; 2 phase-aligned reciprocal
              DX crossovers/edge with facing (short) crossover bonds; full complementary staple coverage;
              finite coordinates; A-form 11 bp/turn consistent with the router.
  APPROX    — vertex JUNCTION geometry is coarse: helices meet at the shared vertex point and are joined
              by the continuous scaffold, but the multi-arm vertex STAPLE crossovers that wrap adjacent
              edges (pyDAEDALUS `split_vert` / vertex-staple routing) are NOT emitted — only the per-edge
              DX crossovers and the scaffold junction are. Long edges get their 2 end crossovers but no
              additional interior crossovers (pyDAEDALUS adds more every ~turn). Pre-relaxation straight
              B-helices (no built-in nick-gap minimization); intended to be relaxed in oxDNA.
"""
import math
import numpy as np

from .route.atrail import route_atrail, edges_of_faces

NM_PER_UNIT = 0.8518
RISE = 0.34 / NM_PER_UNIT          # ~0.399 units/bp (B-form axial rise)
BP_PER_TURN = 11                   # A-form, consistent with route.atrail (edge_bp are multiples of 11)
TWIST = 2 * math.pi / BP_PER_TURN
RADIUS = 0.60                      # backbone radius from helix axis (units)
VERTEX_GAP = 0.9                   # axial gap each helix keeps from its two vertices (units), so
                                   # helices of edges meeting at a vertex do not overlap and the
                                   # scaffold junction bond is a finite (relaxable) crossover, not 0.
DX_SEP = 1.95                      # inter-helix AXIS separation of the DX pair (units, ~1.66 nm).
                                   # Chosen with RADIUS so facing backbones are |2*RADIUS - DX_SEP| ~ 0.75
                                   # units apart at a phase-aligned crossover (near a physical FENE bond).
_BASES = "ACGT"
_COMP = {"A": "T", "T": "A", "C": "G", "G": "C"}


# ----------------------------------------------------------------------- geometry helpers
def _unit(v):
    n = np.linalg.norm(v)
    return v / n if n > 1e-12 else v


def _perp_frame(u):
    """Orthonormal (e1, e2) spanning the plane perpendicular to unit vector u."""
    e = np.cross(u, [0.0, 0.0, 1.0])
    if np.linalg.norm(e) < 1e-6:
        e = np.cross(u, [0.0, 1.0, 0.0])
    e1 = _unit(e)
    return e1, np.cross(u, e1)


def _face_normal(V, f, center):
    """Outward unit normal of a (planar) polygon face, oriented away from the mesh centroid."""
    p = V[f]
    n = np.zeros(3)
    m = len(f)
    for k in range(m):
        n = n + np.cross(p[k], p[(k + 1) % m])
    n = _unit(n)
    if n @ (p.mean(0) - center) < 0:
        n = -n
    return n


def _edge_normals(V, faces):
    """Map each undirected edge -> averaged outward normal of its incident face(s)."""
    center = V.mean(0)
    fn = [_face_normal(V, f, center) for f in faces]
    acc = {}
    for fi, f in enumerate(faces):
        m = len(f)
        for k in range(m):
            e = tuple(sorted((f[k], f[(k + 1) % m])))
            acc[e] = acc.get(e, np.zeros(3)) + fn[fi]
    return {e: _unit(acc[e]) for e in acc}


# ----------------------------------------------------------------------- core build
def _build(verts, faces, min_edge_bp=44, seed=1, boundary="closed", circular_scaffold=True):
    """Return (nts, strands, meta). nt = dict(pos, a1, a3, base); strand = list of nt indices (5'->3');
    strands[0] is the scaffold. meta carries routing + crossover bookkeeping."""
    import networkx as nx

    rng = np.random.RandomState(seed)
    r = route_atrail(verts, faces, min_edge_bp=min_edge_bp, boundary=boundary)
    edges = edges_of_faces(faces)
    edge_bp = r["edge_bp"]

    Vr = np.asarray(verts, float)
    Ls = np.array([np.linalg.norm(Vr[a] - Vr[b]) for a, b in edges])
    lmin = float(Ls.min()) if len(Ls) else 0.0
    lmax = float(Ls.max()) if len(Ls) else 1.0
    if not np.all(np.isfinite(Ls)) or lmin <= 1e-6 * lmax or lmin <= 0.0:
        raise ValueError("degenerate mesh: %d edges, min %.3g, max/min %.1f — not routable"
                         % (len(Ls), lmin, (lmax / lmin) if lmin > 0 else float("inf")))
    # scale so a full edge_bp helix spans its edge (shortest edge == min_edge_bp * 0.34 nm).
    scale_nm = (min_edge_bp * 0.34) / lmin
    V = Vr * scale_nm / NM_PER_UNIT

    enorm = _edge_normals(V, faces)

    # scaffold routing: doubled-edge Eulerian circuit (each mesh edge visited twice = the 2 DX helices)
    M = nx.MultiGraph()
    M.add_nodes_from(range(len(verts)))
    for (a, b) in edges:
        M.add_edge(a, b); M.add_edge(a, b)
    if not (nx.is_connected(nx.Graph(edges)) and nx.is_eulerian(M)):
        raise ValueError("mesh is not Eulerian on the doubled graph — cannot route a single scaffold")
    circuit = list(nx.eulerian_circuit(M))

    nts = []
    scaffold = []                              # scaffold nt indices in 5'->3' (circuit) order
    pass_count = {}                            # undirected edge -> how many of its 2 passes placed
    edge_pass = {}                             # edge -> {pass_idx: {"idx": [nt...], "start": v, "sigma": s}}

    for (x, y) in circuit:
        key = tuple(sorted((x, y)))
        p = pass_count.get(key, 0); pass_count[key] = p + 1
        L = edge_bp[key]
        sigma = 1.0 if p == 0 else -1.0        # the two passes straddle the edge tangentially
        # tangential basis from the UNDIRECTED edge (key order), so both antiparallel passes share the
        # SAME e1 and therefore land on OPPOSITE sides (straddle) — not the same side.
        uk = _unit(V[key[1]] - V[key[0]])
        e1 = _unit(np.cross(uk, enorm[key]))   # tangential (perp to edge, in the surface tangent plane)
        if np.linalg.norm(e1) < 1e-6:          # degenerate normal -> arbitrary perp
            e1, _ = _perp_frame(uk)
        Px, Py = V[x], V[y]
        u = _unit(Py - Px)                     # this pass's 5'->3' direction (may be -uk)
        e2 = np.cross(u, e1)
        edge_len = float(np.linalg.norm(Py - Px))
        span = max(edge_len - 2 * VERTEX_GAP, (L - 1) * RISE * 0.5)
        lrise = span / (L - 1) if L > 1 else 0.0
        offset = sigma * (DX_SEP / 2.0) * e1
        P0 = Px + u * VERTEX_GAP + offset
        # phase: at this pass's crossover step the staple backbone must face the partner helix.
        # partner sits on -sigma*e1; staple backbone points -radial, so we need radial == sigma*e1,
        # i.e. angle 0 when sigma=+1, pi when sigma=-1, fixed at this pass's crossover step.
        target_ang = 0.0 if sigma > 0 else math.pi
        phase = target_ang - _pass_c1_step(L, sigma) * TWIST
        idxs = []
        for i in range(L):
            axis = P0 + u * (i * lrise)
            ang = phase + i * TWIST
            radial = math.cos(ang) * e1 + math.sin(ang) * e2
            com = axis + RADIUS * radial
            j = len(nts)
            nts.append({"pos": com, "a1": -radial, "a3": u, "base": _BASES[rng.randint(4)]})
            scaffold.append(j); idxs.append(j)
        edge_pass.setdefault(key, {})[p] = {"idx": idxs, "start": x, "sigma": sigma}

    strands = [scaffold]

    # ---- staples: one complementary nt per scaffold nt, chained antiparallel, with 2 DX crossovers/edge
    stap_nt = {}                                # (edge, pass, step) -> staple nt global index
    for key, passes in edge_pass.items():
        if len(passes) != 2:
            continue
        for p, info in passes.items():
            for step, sidx in enumerate(info["idx"]):
                s = nts[sidx]
                com = s["pos"] - 2 * RADIUS * (-s["a1"])   # across the duplex from the scaffold backbone
                j = len(nts)
                nts.append({"pos": com, "a1": -s["a1"], "a3": -s["a3"], "base": _COMP[s["base"]]})
                stap_nt[(key, p, step)] = j

    # default staple backbone chain: within a helix, antiparallel to scaffold (decreasing step is 3').
    # next3[nt] = its 3' neighbor. Build per (edge,pass), then apply reciprocal crossovers.
    next3 = {}
    for key, passes in edge_pass.items():
        if len(passes) != 2:
            continue
        L = edge_bp[key]
        for p in passes:
            for step in range(L - 1, 0, -1):
                next3[stap_nt[(key, p, step)]] = stap_nt[(key, p, step - 1)]

    n_crossovers = 0
    for key, passes in edge_pass.items():
        if len(passes) != 2:
            continue
        L = edge_bp[key]
        c1, c2 = _cross_steps(L)                # pass-0 crossover steps (its own indexing)
        # pass 0 and pass 1 are ANTIPARALLEL, so pass-0 step s faces pass-1 step (L-1-s).
        for cs in (c1, c2):
            u0 = stap_nt[(key, 0, cs)]
            w1 = stap_nt[(key, 1, L - 1 - cs)]
            # reciprocal exchange of 3' neighbors == a DX crossover binding the two helices
            n0, n1 = next3.get(u0), next3.get(w1)
            if n0 is None or n1 is None:
                continue
            next3[u0], next3[w1] = n1, n0
            n_crossovers += 1

    # extract staple strands from the (possibly rewired) next3 graph
    prev = {v: k for k, v in next3.items()}
    starts = [nt for nt in stap_nt.values() if nt not in prev]
    seen = set()
    for s0 in starts:
        strand, cur = [], s0
        while cur is not None and cur not in seen:
            seen.add(cur); strand.append(cur); cur = next3.get(cur)
        if strand:
            strands.append(strand)
    # any staple nt left in a pure cycle (no start) -> emit as a circular strand
    for nt in stap_nt.values():
        if nt in seen:
            continue
        strand, cur = [], nt
        while cur is not None and cur not in seen:
            seen.add(cur); strand.append(cur); cur = next3.get(cur)
        if strand:
            strands.append(strand)

    meta = dict(routing=r, n_edges=len(edges), edges=edges,
                circular_scaffold=circular_scaffold, n_crossovers=n_crossovers)
    return nts, strands, meta


def _cross_steps(L):
    """The two DX-crossover step indices for a helix of L bp: one turn in from each vertex, spaced a
    whole number of turns apart (so both are phase-aligned). L is a multiple of BP_PER_TURN."""
    c1 = BP_PER_TURN
    c2 = L - BP_PER_TURN
    if c2 <= c1:                                # very short edge: put them a turn apart around the middle
        c1 = max(1, L // 2 - BP_PER_TURN // 2)
        c2 = min(L - 2, c1 + BP_PER_TURN)
    return c1, c2


def _pass_c1_step(L, sigma):
    """The crossover step (in this pass's own indexing) used to fix the pass phase. pass 0 uses c1;
    pass 1 (antiparallel) faces pass-0's c1 at step (L-1-c1)."""
    c1, _ = _cross_steps(L)
    return c1 if sigma > 0 else (L - 1 - c1)


# ----------------------------------------------------------------------- oxDNA writers
def _write_oxdna(nts, strands, out_dir, circular_scaffold=True, box=None):
    import os
    os.makedirs(out_dir, exist_ok=True)
    N = len(nts)
    nb3 = [-1] * N; nb5 = [-1] * N; sid = [0] * N
    for s, strand in enumerate(strands):
        circ = (s == 0 and circular_scaffold and len(strand) > 2)
        for k, idx in enumerate(strand):
            sid[idx] = s + 1
            nb5[idx] = strand[k - 1] if k > 0 else (strand[-1] if circ else -1)
            nb3[idx] = strand[k + 1] if k < len(strand) - 1 else (strand[0] if circ else -1)

    # auto box: 2x the coordinate span, so nothing wraps at load
    P = np.array([nt["pos"] for nt in nts])
    span = float((P.max(0) - P.min(0)).max()) if N else 10.0
    if box is None:
        box = max(2.0 * span, 20.0)
    cen = P.mean(0) if N else np.zeros(3)

    top = os.path.join(out_dir, "design.top")
    with open(top, "w") as f:
        f.write("%d %d\n" % (N, len(strands)))
        for i in range(N):
            f.write("%d %s %d %d\n" % (sid[i], nts[i]["base"], nb3[i], nb5[i]))
    conf = os.path.join(out_dir, "design.oxdna")
    with open(conf, "w") as f:
        f.write("t = 0\nb = %.4f %.4f %.4f\nE = 0 0 0\n" % (box, box, box))
        for nt in nts:
            p = nt["pos"] - cen + box / 2.0                 # center in the box
            a1, a3 = nt["a1"], nt["a3"]
            f.write("%.4f %.4f %.4f %.4f %.4f %.4f %.4f %.4f %.4f 0 0 0 0 0 0\n"
                    % (p[0], p[1], p[2], a1[0], a1[1], a1[2], a3[0], a3[1], a3[2]))
    return conf, top


# ----------------------------------------------------------------------- public API
def mesh_dx_to_oxdna(verts, faces, out_dir, min_edge_bp=44, seed=1, boundary="closed"):
    """Build a DX (double-crossover) wireframe DNA-origami of a mesh and write native oxDNA.

    verts : list/array of [x,y,z]      faces : list of vertex-index lists (polygons)
    Returns {top, oxdna, n_nt, scaffold_nt, n_crossovers}.
    """
    nts, strands, meta = _build(verts, faces, min_edge_bp=min_edge_bp, seed=seed, boundary=boundary)
    conf, top = _write_oxdna(nts, strands, out_dir, circular_scaffold=meta["circular_scaffold"])
    return {"top": top, "oxdna": conf, "n_nt": len(nts),
            "scaffold_nt": len(strands[0]) if strands else 0,
            "n_crossovers": meta["n_crossovers"],
            "n_strands": len(strands), "routing": meta["routing"]}
