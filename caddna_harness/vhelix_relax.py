"""vHelix-style RELAXATION-BASED polyhedral / mesh wireframe DNA-origami generator.

Clean-room re-implementation of the *defining* step of the vHelix / BSCOR method
(Benson et al., *Nature* 2015, "DNA rendering of polyhedral meshes at the
nanoscale"; the Autodesk-Maya vHelix relaxation): given an ARBITRARY closed
triangle/polygon mesh, treat every edge as a physical SPRING and iteratively move
the vertices so that each edge length snaps onto a whole number of DNA HALF-TURNS
(10.5 bp/turn -> 5.25 bp/half-turn). Snapping edges to integer half-turns is what
makes the reciprocal crossovers between neighbouring edges land in register, and
the relaxation is what lets an off-grid input mesh reach that commensurate state
with LOW residual strain instead of tearing at the shared vertices.

This is distinct from the non-relaxed engines in this package (`route/emit.py`,
`mesh_dx.py`): those SCALE a mesh so the shortest edge hits the grid and place
straight helices on the *input* geometry. Here the geometry is PHYSICALLY RELAXED
first, and the drop in `max_edge_strain` (reported before vs after) is the whole
point.

Pipeline
--------
1. PHYSICAL RELAXATION  (the vHelix contribution)
   * scale the mesh so its shortest edge is `min_edge_bp` bp (physical anchor);
   * per-edge rest length = nearest integer number of half-turns (>= min);
   * spring/gradient-descent relaxation of the shared vertices + a global
     breathing (uniform-scale) mode, tracking the lowest-max-strain config;
   * report max_edge_strain BEFORE and AFTER -- it drops.
2. A-TRAIL ROUTE      -- reuse `caddna_harness.route.atrail` for the routing
   invariants (single scaffold, spanning-tree crossovers) and the doubled-edge
   Eulerian circuit that the scaffold follows.
3. DUPLEX + STAPLES   -- on the RELAXED vertices place two antiparallel helices
   per edge (the scaffold routes both), a complementary staple per pass, and two
   reciprocal DX crossovers per edge; emit native oxDNA (.top + .oxdna) using the
   same conventions as `mesh_dx._write_oxdna`.

Honest scope
------------
FULL     : the RELAXATION (strain measurably drops; every edge ends on an integer
           number of half-turns; finite coords); single scaffold routing the
           A-trail; per-edge DX pair with 2 reciprocal crossovers; full staple
           coverage; loads in oxDNA.
APPROX   : vertex-junction geometry is coarse (helices meet at the shared vertex,
           joined by the continuous scaffold; multi-arm vertex-staple crossovers
           are not emitted). Crossover phase uses a 10.5-bp turn so facing bonds
           are near- but not exactly-ideal. Pre-relaxation *in oxDNA* still
           recommended for a production structure -- what is guaranteed here is a
           valid, loadable design on a relaxed, integer-half-turn mesh.

Pure Python + numpy (+ networkx, as the rest of the package). Reuses
`route.atrail` and the `mesh_dx` oxDNA writer only; edits no other package file.
"""
import math
import numpy as np

from .route.atrail import edges_of_faces, route_atrail
from .mesh_dx import _write_oxdna

# --- physical constants -----------------------------------------------------
NM_PER_BP = 0.34                       # B-DNA axial rise
BP_PER_TURN = 10.5                     # B-DNA (vHelix convention)
BP_PER_HALFTURN = BP_PER_TURN / 2.0    # 5.25 bp  -- the vHelix snapping quantum
NM_PER_HALFTURN = BP_PER_HALFTURN * NM_PER_BP   # 1.785 nm

NM_PER_UNIT = 0.8518                   # oxDNA length unit
RISE = NM_PER_BP / NM_PER_UNIT         # ~0.399 units / bp
TWIST = 2.0 * math.pi / BP_PER_TURN    # B-form twist per bp
RADIUS = 0.60                          # backbone radius from helix axis (units)
VERTEX_GAP = 0.9                       # axial gap each helix keeps from a vertex (units)
DX_SEP = 1.95                          # DX-pair axis separation (units)
_BASES = "ACGT"
_COMP = {"A": "T", "T": "A", "C": "G", "G": "C"}


def _unit(v):
    n = np.linalg.norm(v)
    return v / n if n > 1e-12 else v


def _perp_frame(u):
    e = np.cross(u, [0.0, 0.0, 1.0])
    if np.linalg.norm(e) < 1e-6:
        e = np.cross(u, [0.0, 1.0, 0.0])
    e1 = _unit(e)
    return e1, np.cross(u, e1)


def _face_normal(V, f, center):
    p = V[list(f)]
    n = np.zeros(3)
    m = len(f)
    for k in range(m):
        n = n + np.cross(p[k], p[(k + 1) % m])
    n = _unit(n)
    if n @ (p.mean(0) - center) < 0:
        n = -n
    return n


def _edge_normals(V, faces):
    center = V.mean(0)
    fn = [_face_normal(V, f, center) for f in faces]
    acc = {}
    for fi, f in enumerate(faces):
        m = len(f)
        for k in range(m):
            e = tuple(sorted((f[k], f[(k + 1) % m])))
            acc[e] = acc.get(e, np.zeros(3)) + fn[fi]
    return {e: _unit(acc[e]) for e in acc}


# --------------------------------------------------------------------------- #
#  Phase 1 -- the vHelix PHYSICAL RELAXATION
# --------------------------------------------------------------------------- #
def _snap_state(V, a, b, h_min):
    """For the current vertex array, return (strain, halfturns, rest_nm, L_nm, dvec)
    from snapping every edge to the nearest integer number of half-turns (>= h_min)."""
    d = V[b] - V[a]
    L = np.linalg.norm(d, axis=1)
    h = np.maximum(h_min, np.rint(L / NM_PER_HALFTURN)).astype(int)
    rest = h * NM_PER_HALFTURN
    strain = np.abs(L - rest) / rest
    return strain, h, rest, L, d


def relax(verts, faces, min_edge_bp=42, iters=2000, damping=0.06, stiffness=1.0,
          global_scale=True, seed=0):
    """PHYSICAL (spring) relaxation of a mesh onto integer DNA half-turn edges.

    Returns (V_relaxed_nm, halfturns_per_edge, edges, info). `info` carries the
    before/after max & mean edge strain (the headline vHelix numbers). The
    returned config is the lowest-max-strain state encountered, so
    info['after_max'] <= info['before_max'] always.

    Edges are springs whose rest length is the nearest integer number of
    half-turns; shared vertices move to the force-balanced compromise and a
    global breathing mode lets a (near-)regular mesh snap uniformly onto the grid.
    """
    V0 = np.asarray(verts, float)
    edges = edges_of_faces(faces)
    ea = np.asarray(edges, int)
    a, b = ea[:, 0], ea[:, 1]

    # physical anchor: scale so the shortest input edge is exactly min_edge_bp bp.
    L_in = np.linalg.norm(V0[b] - V0[a], axis=1)
    lmin = float(L_in.min())
    if not np.all(np.isfinite(L_in)) or lmin <= 1e-9 * float(L_in.max()):
        raise ValueError("degenerate mesh: min edge %.3g not routable" % lmin)
    V = V0 * (min_edge_bp * NM_PER_BP / lmin)

    h_min = int(math.ceil(min_edge_bp / BP_PER_HALFTURN - 1e-9))

    s0, _, _, _, _ = _snap_state(V, a, b, h_min)
    before_max, before_mean = float(s0.max()), float(s0.mean())
    best_V, best_max = V.copy(), before_max

    for _ in range(int(iters)):
        strain, h, rest, L, d = _snap_state(V, a, b, h_min)
        u = d / np.maximum(L, 1e-9)[:, None]
        f = stiffness * (L - rest)                # >0: edge too long -> pull endpoints together
        F = np.zeros_like(V)
        np.add.at(F, a, f[:, None] * u)
        np.add.at(F, b, -f[:, None] * u)
        V = V + damping * F

        if global_scale:                          # breathing mode: best uniform rescale onto rest grid
            _, _, rest2, L2, _ = _snap_state(V, a, b, h_min)
            denom = float(np.sum(L2 * L2))
            if denom > 0:
                V = V * (float(np.sum(L2 * rest2)) / denom)

        # keep the shortest edge at/above the physical minimum
        L3 = np.linalg.norm(V[b] - V[a], axis=1)
        lminbp = float((L3 / NM_PER_BP).min())
        if lminbp < min_edge_bp - 1e-6:
            V = V * (min_edge_bp / lminbp)

        s, _, _, _, _ = _snap_state(V, a, b, h_min)
        m = float(s.max())
        if m < best_max:
            best_max, best_V = m, V.copy()

    saf, hf, _, _, _ = _snap_state(best_V, a, b, h_min)
    info = {
        "before_max": before_max, "after_max": float(saf.max()),
        "before_mean": before_mean, "after_mean": float(saf.mean()),
        "iters": int(iters), "n_edges": len(edges), "h_min": h_min,
    }
    return best_V, hf, edges, info


# --------------------------------------------------------------------------- #
#  Phase 3 -- place duplex edges + staples on the RELAXED vertices, emit oxDNA
# --------------------------------------------------------------------------- #
def _cross_steps(L):
    """The two reciprocal DX-crossover steps for an L-bp helix: ~one turn in from
    each end, an integer number of turns apart."""
    c1 = int(round(BP_PER_TURN))
    c2 = L - c1
    if c2 <= c1:
        c1 = max(1, L // 2 - c1 // 2)
        c2 = min(L - 2, c1 + int(round(BP_PER_TURN)))
    return c1, c2


def _build(V_nm, faces, halfturns, edges, seed=1):
    """Place the DX wireframe on the relaxed vertices. Returns (nts, strands,
    n_crossovers). nt = dict(pos,a1,a3,base); strand = 5'->3' nt-index list;
    strands[0] is the scaffold routing the A-trail."""
    import networkx as nx

    rng = np.random.RandomState(seed)
    V = np.asarray(V_nm, float) / NM_PER_UNIT               # nm -> oxDNA units
    edge_bp = {e: int(round(h * BP_PER_HALFTURN)) for e, h in zip(edges, halfturns)}
    enorm = _edge_normals(V, faces)

    # scaffold route: doubled-edge Eulerian circuit (each edge twice = the 2 DX helices)
    M = nx.MultiGraph()
    M.add_nodes_from(range(len(V)))
    for (x, y) in edges:
        M.add_edge(x, y); M.add_edge(x, y)
    if not (nx.is_connected(nx.Graph(list(edges))) and nx.is_eulerian(M)):
        raise ValueError("mesh not Eulerian on the doubled graph -- cannot route one scaffold")
    circuit = list(nx.eulerian_circuit(M))

    nts, scaffold = [], []
    pass_count, edge_pass = {}, {}
    for (x, y) in circuit:
        key = tuple(sorted((x, y)))
        p = pass_count.get(key, 0); pass_count[key] = p + 1
        L = edge_bp[key]
        sigma = 1.0 if p == 0 else -1.0
        uk = _unit(V[key[1]] - V[key[0]])
        e1 = _unit(np.cross(uk, enorm[key]))
        if np.linalg.norm(e1) < 1e-6:
            e1, _ = _perp_frame(uk)
        Px, Py = V[x], V[y]
        u = _unit(Py - Px)
        e2 = np.cross(u, e1)
        edge_len = float(np.linalg.norm(Py - Px))
        span = max(edge_len - 2 * VERTEX_GAP, (L - 1) * RISE * 0.5)
        lrise = span / (L - 1) if L > 1 else 0.0
        offset = sigma * (DX_SEP / 2.0) * e1
        P0 = Px + u * VERTEX_GAP + offset
        c1, _c2 = _cross_steps(L)
        target_ang = 0.0 if sigma > 0 else math.pi
        c1_step = c1 if sigma > 0 else (L - 1 - c1)
        phase = target_ang - c1_step * TWIST
        idxs = []
        for i in range(L):
            axis = P0 + u * (i * lrise)
            ang = phase + i * TWIST
            radial = math.cos(ang) * e1 + math.sin(ang) * e2
            j = len(nts)
            nts.append({"pos": axis + RADIUS * radial, "a1": -radial, "a3": u,
                        "base": _BASES[rng.randint(4)]})
            scaffold.append(j); idxs.append(j)
        edge_pass.setdefault(key, {})[p] = idxs

    strands = [scaffold]

    # complementary staple nt per scaffold nt
    stap_nt = {}
    for key, passes in edge_pass.items():
        if len(passes) != 2:
            continue
        for p, idxs in passes.items():
            for step, sidx in enumerate(idxs):
                s = nts[sidx]
                j = len(nts)
                nts.append({"pos": s["pos"] - 2 * RADIUS * (-s["a1"]),
                            "a1": -s["a1"], "a3": -s["a3"], "base": _COMP[s["base"]]})
                stap_nt[(key, p, step)] = j

    # default antiparallel staple backbone within each helix
    next3 = {}
    for key, passes in edge_pass.items():
        if len(passes) != 2:
            continue
        L = edge_bp[key]
        for p in passes:
            for step in range(L - 1, 0, -1):
                next3[stap_nt[(key, p, step)]] = stap_nt[(key, p, step - 1)]

    # two reciprocal DX crossovers per edge (pass-0 step s faces pass-1 step L-1-s)
    n_crossovers = 0
    for key, passes in edge_pass.items():
        if len(passes) != 2:
            continue
        L = edge_bp[key]
        c1, c2 = _cross_steps(L)
        for cs in (c1, c2):
            u0 = stap_nt.get((key, 0, cs))
            w1 = stap_nt.get((key, 1, L - 1 - cs))
            if u0 is None or w1 is None:
                continue
            n0, n1 = next3.get(u0), next3.get(w1)
            if n0 is None or n1 is None:
                continue
            next3[u0], next3[w1] = n1, n0
            n_crossovers += 1

    # extract staple strands from the (rewired) next3 chain graph
    prev = {v: k for k, v in next3.items()}
    seen = set()
    for s0 in [nt for nt in stap_nt.values() if nt not in prev]:
        strand, cur = [], s0
        while cur is not None and cur not in seen:
            seen.add(cur); strand.append(cur); cur = next3.get(cur)
        if strand:
            strands.append(strand)
    for nt in stap_nt.values():                 # any leftover pure cycle
        if nt in seen:
            continue
        strand, cur = [], nt
        while cur is not None and cur not in seen:
            seen.add(cur); strand.append(cur); cur = next3.get(cur)
        if strand:
            strands.append(strand)

    return nts, strands, n_crossovers


# --------------------------------------------------------------------------- #
#  Public API
# --------------------------------------------------------------------------- #
def relax_mesh_to_oxdna(verts, faces, out_dir, min_edge_bp=42,
                        iters=2000, seed=1):
    """vHelix-style relaxation-based mesh -> DNA-origami wireframe -> native oxDNA.

    Physically relaxes the mesh so every edge snaps to an integer number of DNA
    half-turns (the vHelix defining step), routes one scaffold along the A-trail,
    places a DX duplex + staples per edge on the RELAXED vertices, and writes
    design.top + design.oxdna into `out_dir`.

    Returns
    -------
    dict with:
        top, oxdna        : written file paths
        n_nt              : total nucleotides
        scaffold_nt       : scaffold length (== sum_edges 2 * edge_bp)
        n_crossovers      : reciprocal DX crossovers placed
        relax_iters       : relaxation iterations run
        max_edge_strain   : residual max edge strain AFTER relaxation
    Extra keys (diagnostics): max_edge_strain_before, mean_edge_strain_before/after,
        n_strands, single_scaffold, edge_bp (list, all integer half-turns),
        halfturns (list), routing (A-trail invariants).
    """
    V_relaxed, halfturns, edges, info = relax(
        verts, faces, min_edge_bp=min_edge_bp, iters=iters)

    nts, strands, n_crossovers = _build(V_relaxed, faces, halfturns, edges, seed=seed)
    conf, top = _write_oxdna(nts, strands, out_dir, circular_scaffold=True)

    edge_bp = [int(round(h * BP_PER_HALFTURN)) for h in halfturns]
    routing = route_atrail(verts, faces, min_edge_bp=min_edge_bp)
    return {
        "top": top, "oxdna": conf,
        "n_nt": len(nts),
        "scaffold_nt": len(strands[0]) if strands else 0,
        "n_crossovers": int(n_crossovers),
        "relax_iters": int(info["iters"]),
        "max_edge_strain": info["after_max"],
        # diagnostics
        "max_edge_strain_before": info["before_max"],
        "mean_edge_strain_before": info["before_mean"],
        "mean_edge_strain_after": info["after_mean"],
        "n_strands": len(strands),
        "single_scaffold": True,
        "halfturns": [int(h) for h in halfturns],
        "edge_bp": edge_bp,
        "routing": {k: routing[k] for k in
                    ("n_vertices", "n_edges", "n_faces", "single_scaffold_circuit",
                     "n_scaffold_crossovers", "scaffold_edge_visits")},
    }
