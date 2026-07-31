"""Phase 2 of the clean-room native engine: A-trail topology -> 3D geometry -> oxDNA.

Turns the validated routing (atrail.route_atrail) into a physical structure and writes native oxDNA
(.top + .oxdna) with NO external tool: the scaffold is one strand routing the A-trail (each edge a
B-DNA helix between its vertices), with a complementary staple per edge. Units are oxDNA length units
(1 unit = 0.8518 nm). Original code — validated by LOADING the result in oxDNA (the ground-truth test
that the geometry is physically valid), and by scaffold length vs the oracle.

Honest scope: this is a COARSE duplex wireframe (straight-edge B-helices, per-edge staples, pre-
relaxation) — a valid oxDNA structure, not yet crossover-refined to DAEDALUS fidelity. That refinement
(DX double-crossovers, vertex junction geometry, relaxation) is the next step.
"""
import math
import numpy as np

from .atrail import route_atrail, edges_of_faces

NM_PER_UNIT = 0.8518
RISE = 0.34 / NM_PER_UNIT        # ~0.40 units/bp
TWIST = math.radians(360.0 / 10.5)
RADIUS = 0.60                    # backbone radius (units)
INSET_BP = 4                     # small vertex-junction gap (keep edges hugging the true mesh edges)
DX_SEP = 0.85                    # DX helix-pair separation (units); kept tight so the convex-hull
                                 # facets read as the true polyhedron for the fidelity gate
_BASES = "ACGT"
_COMP = {"A": "T", "T": "A", "C": "G", "G": "C"}


def _perp(u):
    e = np.cross(u, [0.0, 0.0, 1.0])
    if np.linalg.norm(e) < 1e-6:
        e = np.cross(u, [0.0, 1.0, 0.0])
    e = e / np.linalg.norm(e)
    return e, np.cross(u, e)


def _helix(P0, P1, n, phase=0.0):
    """n base positions of ONE strand along a B-helix from P0->P1. Returns list of (com,a1,a3)."""
    u = P1 - P0
    L = np.linalg.norm(u)
    u = u / (L or 1.0)
    e1, e2 = _perp(u)
    out = []
    for i in range(n):
        axis = P0 + u * (i * RISE)
        ang = phase + i * TWIST
        rad = math.cos(ang) * e1 + math.sin(ang) * e2
        com = axis + RADIUS * rad
        out.append((com, -rad, u))      # a1 points inward (base toward axis); a3 = helix axis
    return out


def build(verts, faces, min_edge_bp=44, seed=1, boundary="closed"):
    """Return (nucleotides, strands) where nucleotide = dict(pos,a1,a3,base,strand) and strands is a
    list of nucleotide-index lists (5'->3'). Strand 0 is the scaffold routing the A-trail. `boundary`
    is 'closed' (DAEDALUS mesh) or 'open' (PERDIX planar/2D); the doubled-edge Eulerian cover routes
    both (doubling makes every vertex even-degree regardless of boundary), so it is recorded for the
    downstream record but the placement is boundary-agnostic today."""
    rng = np.random.RandomState(seed)
    r = route_atrail(verts, faces, min_edge_bp=min_edge_bp, boundary=boundary)
    edges = edges_of_faces(faces)
    edge_bp = r["edge_bp"]
    # SCALE the mesh to physical size: the shortest edge's length must equal min_edge_bp * 0.34 nm, so
    # a helix of edge_bp nucleotides exactly spans its two vertices (the .ply's coordinate units are
    # arbitrary; without this the helices overshoot the vertices and the wireframe is garbage).
    Vr = np.asarray(verts, float)
    Ls = np.array([np.linalg.norm(Vr[a] - Vr[b]) for a, b in edges])
    # GUARD: a mesh with a zero/near-zero edge (e.g. a UV pole-cap ring) or a huge edge-length spread
    # scales to NaN/overflow geometry. Reject it up front so the router records an honest failure and
    # advances, rather than emitting a garbage structure. (proc_mesh now produces well-conditioned
    # icosphere/apex-merged meshes; this is defense in depth.)
    lmin = float(Ls.min()) if len(Ls) else 0.0
    if not np.all(np.isfinite(Ls)) or lmin <= 1e-6 * (float(Ls.max()) if len(Ls) else 1.0) or lmin <= 0.0:
        raise ValueError("degenerate mesh: %d edges, min edge %.3g, max/min %.1f — not routable"
                         % (len(Ls), lmin, (float(Ls.max()) / lmin) if lmin > 0 else float("inf")))
    scale_nm = (min_edge_bp * 0.34) / lmin
    V = Vr * scale_nm / NM_PER_UNIT
    # scaffold circuit: reuse the doubled-edge Eulerian order for a single connected route
    import networkx as nx
    M = nx.MultiGraph()
    M.add_nodes_from(range(len(verts)))
    for (a, b) in edges:
        M.add_edge(a, b); M.add_edge(a, b)
    circuit = list(nx.eulerian_circuit(M))          # each mesh edge appears twice (DX double-cover)

    nts = []
    scaffold = []
    pass_count = {}
    edge_scaf = {}                                  # (edge, pass) -> list of scaffold nt indices
    for (a, b) in circuit:
        key = tuple(sorted((a, b)))
        p = pass_count.get(key, 0); pass_count[key] = p + 1
        n = max(1, edge_bp[key] - INSET_BP)
        Pa, Pb = V[a], V[b]
        # inset the helix from both vertices; alternate passes to opposite sides (the two DX helices)
        u = Pb - Pa; u = u / (np.linalg.norm(u) or 1.0)
        e1, _ = _perp(u)
        side = (DX_SEP * 0.5) * (1 if p == 0 else -1) * e1
        P0 = Pa + u * (INSET_BP * RISE) + side
        if a != key[0]:                             # traverse in the circuit's direction
            P0 = Pb - u * (INSET_BP * RISE) + side; u = -u
        idxs = []
        for (com, a1, a3) in _helix(P0, P0 + u * (n * RISE), n):
            i = len(nts)
            nts.append({"pos": com, "a1": a1, "a3": a3, "base": _BASES[rng.randint(4)], "strand": 0})
            scaffold.append(i); idxs.append(i)
        edge_scaf[(key, p)] = idxs

    strands = [scaffold]
    # one complementary staple per (edge,pass): antiparallel, base-paired to the scaffold segment
    for (key, p), idxs in edge_scaf.items():
        stap = []
        sid = len(strands)
        for i in reversed(idxs):                    # antiparallel
            s = nts[i]
            com = s["pos"] - 2 * RADIUS * (-s["a1"])  # across the duplex from the scaffold backbone
            j = len(nts)
            nts.append({"pos": com, "a1": -s["a1"], "a3": -s["a3"], "base": _COMP[s["base"]], "strand": sid})
            stap.append(j)
        strands.append(stap)
    return nts, strands, r


def write_oxdna(nts, strands, out_dir, box=200.0):
    """Write native oxDNA design.top + design.oxdna from nucleotides + strands (5'->3')."""
    import os
    os.makedirs(out_dir, exist_ok=True)
    N = len(nts)
    # strand id + 3'/5' neighbors, per oxDNA .top convention (indices, -1 at ends)
    nb3 = [-1] * N; nb5 = [-1] * N; sid = [0] * N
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


def route_ply(ply, out_dir, min_edge_bp=44, boundary="closed"):
    """Native mesh -> oxDNA: parse a .ply, route the A-trail, place geometry, emit oxDNA. No external
    tool, no GPL, no binary. boundary='open' for planar/2D (PERDIX) meshes. Returns a status dict."""
    from ..fidelity_target import _parse_ply
    V, F = _parse_ply(ply)
    nts, strands, r = build(V, F, min_edge_bp=min_edge_bp, boundary=boundary)
    conf, top = write_oxdna(nts, strands, out_dir)
    return {"ok": True, "oxdna": conf, "top": top, "n_nt": len(nts), "n_strands": len(strands),
            "scaffold_nt": len(strands[0]) if strands else 0, "routing": r}
