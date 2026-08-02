"""perdix2d.py — clean-room PERDIX-style 2D planar wireframe DNA origami (self-contained).

PERDIX (Jun et al., Sci. Adv. 2019, GPL-3) designs a FLAT/planar DNA-origami wireframe from a 2D
polygon outline: the polygon's EDGES become DNA duplex members, its vertices become multi-arm
junctions, and a single scaffold routes an A-trail (Eulerian double-cover) around the whole figure
with complementary staples. This module reimplements that published *method* from scratch — PERDIX's
source is read only as a black-box oracle, no code is copied.

Pipeline (pure Python + numpy; the A-trail topology mirrors ``caddna_harness.route.atrail``):

  outline (list of [x,y] vertices, OR a named glyph/letter)
    -> planar polygon loop(s)  (glyphs are flattened + arc-length resampled to near-uniform edges)
    -> wireframe edge graph     (each polygon edge = one member; holes/letters = extra loops,
                                 disconnected loops bridged so ONE scaffold can cover everything)
    -> A-trail scaffold routing (double every edge -> every vertex even-degree -> Eulerian circuit;
                                 the scaffold traverses each edge twice, out one helix / back the other)
    -> per-edge complementary staple
    -> native oxDNA .top + .oxdna  (helix AXES pinned to z=0 -> a planar, one-duplex-thick sheet)

DX upgrade (this module): each wireframe edge is now a DX MEMBER — TWO antiparallel duplexes running
side by side at the physical honeycomb DX separation (2.25 nm center-to-center = one cylinder diameter,
the PERDIX ``n_sec=2`` cross-section), joined by reciprocal staple CROSSOVERS between the two helices
(the double-crossover junction) and by scaffold crossovers between edges at each vertex. The A-trail's
two passes of an edge ARE the two antiparallel helices of that edge's DX (offset to opposite sides of
the edge midline); the staples zigzag A<->B so the pair is physically tied together as a DX tile.

Honest scope: a COARSE planar DX wireframe (straight B-form edges, pre-relaxation, uniform sequence).
It is a valid, loadable oxDNA structure whose DX members reproduce the input outline; crossover spacing
is regular (~2 turns) but not yet melt-optimized, and it is not relaxed. The backbone winds at the
physical helix radius, so z spans ~+/-0.6 oxDNA units (~0.5 nm = one duplex radius); the helix axes
themselves are exactly planar (z=0).
"""
import math
import os

import numpy as np

NM_PER_UNIT = 0.8518             # 1 oxDNA length unit
RISE = 0.34 / NM_PER_UNIT        # ~0.40 units per bp (B-form axial rise)
TWIST = math.radians(360.0 / 10.5)
RADIUS = 0.60                    # backbone radius (units)
INSET_BP = 2                     # small vertex-junction gap so arms don't overlap at a vertex
RAD_HELIX_NM = 1.0               # PERDIX para_rad_helix
GAP_HELIX_NM = 0.25              # PERDIX para_gap_helix
DX_SEP_NM = 2.0 * RAD_HELIX_NM + GAP_HELIX_NM   # 2.25 nm honeycomb DX cylinder pitch (center-to-center)
DX_SEP = DX_SEP_NM / NM_PER_UNIT                # in-plane separation of the two DX helices (units)
XOVER_BP = 21                    # target staple-crossover spacing along an edge (~2 helical turns)
_BASES = "ACGT"
_COMP = {"A": "T", "T": "A", "C": "G", "G": "C"}

# A few named primitive outlines (regular polygons + a couple of concave shapes), so callers can pass
# a name instead of coordinates. Anything not here is treated as a glyph/letter string.
_NAMED = {
    "triangle": 3, "square": 4, "pentagon": 5, "hexagon": 6, "heptagon": 7, "octagon": 8,
}


# --------------------------------------------------------------------------- outline normalization
def _regular_polygon(n):
    a = np.linspace(0.0, 2 * np.pi, n, endpoint=False) + np.pi / 2.0
    return [[float(np.cos(t)), float(np.sin(t))] for t in a]


def _named_outline(name):
    key = name.strip().lower()
    if key in _NAMED:
        return [_regular_polygon(_NAMED[key])]
    if key == "star":
        pts = []
        for k in range(10):
            r = 1.0 if k % 2 == 0 else 0.42
            t = np.pi / 2.0 + k * np.pi / 5.0
            pts.append([float(r * np.cos(t)), float(r * np.sin(t))])
        return [pts]
    if key in ("l", "l-shape", "lshape"):
        return [[[0, 0], [2, 0], [2, 1], [1, 1], [1, 3], [0, 3]]]
    return None


def glyph_outline(text, resolution=26):
    """A character/word -> planar polygon loop(s) tracing its font outline (DejaVu Sans bold).

    Uses matplotlib's bundled font (no font files, no external tool). Bezier curves are flattened by
    ``TextPath.to_polygons`` then each loop is arc-length RESAMPLED to near-uniform edges — the raw
    flattened path has many tiny/uneven segments that would blow up the physical scale."""
    from matplotlib.font_manager import FontProperties
    from matplotlib.textpath import TextPath
    tp = TextPath((0, 0), str(text), size=1.0, prop=FontProperties(family="DejaVu Sans", weight="bold"))
    loops = []
    perims = []
    raw = []
    for poly in tp.to_polygons():
        p = np.asarray(poly, float)
        if len(p) >= 2 and np.allclose(p[0], p[-1]):
            p = p[:-1]                                    # drop the repeated closing vertex
        if len(p) < 3:
            continue
        seg = np.linalg.norm(np.diff(np.vstack([p, p[:1]]), axis=0), axis=1)
        raw.append(p)
        perims.append(float(seg.sum()))
    if not raw:
        raise ValueError("glyph %r produced no closed loops" % (text,))
    big = max(perims)
    for p, per in zip(raw, perims):
        n = max(3, int(round(resolution * per / big)))
        loops.append(_resample_loop(p, n))
    return loops


def _resample_loop(loop, n):
    """Resample a closed polygon to n vertices equally spaced by arc length (near-uniform edges)."""
    P = np.asarray(loop, float)
    ring = np.vstack([P, P[:1]])
    seg = np.linalg.norm(np.diff(ring, axis=0), axis=1)
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    total = cum[-1]
    targets = np.linspace(0.0, total, n, endpoint=False)
    out = []
    for t in targets:
        k = int(np.searchsorted(cum, t, side="right") - 1)
        k = min(max(k, 0), len(seg) - 1)
        f = (t - cum[k]) / (seg[k] or 1.0)
        out.append((ring[k] * (1 - f) + ring[k + 1] * f).tolist())
    return out


def _normalize_outline(outline):
    """Coerce the many accepted inputs to a list-of-loops, each loop a list of [x,y]."""
    if isinstance(outline, str):
        named = _named_outline(outline)
        return named if named is not None else glyph_outline(outline)
    arr = np.asarray(outline, float)
    if arr.ndim == 3:                                     # already list of loops
        return [np.asarray(l, float).tolist() for l in outline]
    if arr.ndim == 2 and arr.shape[1] == 2:               # a single polygon
        if len(arr) >= 2 and np.allclose(arr[0], arr[-1]):
            arr = arr[:-1]
        if len(arr) < 3:
            raise ValueError("polygon outline needs >= 3 vertices, got %d" % len(arr))
        return [arr.tolist()]
    raise ValueError("unrecognized outline of shape %r" % (arr.shape,))


# ------------------------------------------------------------------------------- wireframe assembly
def _dedup_vertices(loops, tol=1e-6):
    """Merge coincident loop vertices into one global vertex list; return (V2d, edge list)."""
    V = []
    key = {}
    edges = []

    def vid(pt):
        k = (round(pt[0] / tol), round(pt[1] / tol))
        if k not in key:
            key[k] = len(V)
            V.append([float(pt[0]), float(pt[1])])
        return key[k]

    for loop in loops:
        ids = [vid(p) for p in loop]
        # de-dup consecutive repeats that can arise from merging
        clean = [ids[i] for i in range(len(ids)) if ids[i] != ids[i - 1]]
        m = len(clean)
        if m < 3:
            continue
        for i in range(m):
            a, b = clean[i], clean[(i + 1) % m]
            if a != b:
                edges.append(tuple(sorted((a, b))))
    edges = sorted(set(edges))
    return np.asarray(V, float), edges


def _components(n, edges):
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for a, b in edges:
        parent[find(a)] = find(b)
    comp = {}
    for v in range(n):
        comp.setdefault(find(v), []).append(v)
    return list(comp.values())


def _bridge_edges(V, comps):
    """Connect disconnected loops (e.g. a letter's hole) with the shortest inter-component links so a
    single scaffold can cover the whole figure. Returns the added edges."""
    bridges = []
    base = comps[0]
    for other in comps[1:]:
        best = None
        for a in base:
            for b in other:
                d = float(np.linalg.norm(V[a] - V[b]))
                if best is None or d < best[0]:
                    best = (d, a, b)
        bridges.append(tuple(sorted((best[1], best[2]))))
        base = base + other
    return bridges


def _eulerian_circuit(n, arcs):
    """Hierholzer's algorithm on a directed graph given as a list of (u,v) arcs. Returns the circuit
    as an ordered list of arc indices. Requires every node balanced (in==out) and the used nodes
    connected — guaranteed here because each undirected edge contributes both (u,v) and (v,u)."""
    adj = [[] for _ in range(n)]
    for idx, (u, v) in enumerate(arcs):
        adj[u].append(idx)
    ptr = [0] * n
    start = arcs[0][0]
    stack = [start]
    edge_stack = []
    circuit = []
    while stack:
        v = stack[-1]
        if ptr[v] < len(adj[v]):
            e = adj[v][ptr[v]]
            ptr[v] += 1
            edge_stack.append(e)
            stack.append(arcs[e][1])
        else:
            stack.pop()
            if edge_stack:
                circuit.append(edge_stack.pop())
    circuit.reverse()
    return circuit


def _perp_inplane(u):
    """An in-plane unit vector perpendicular to in-plane direction u (rotate 90 deg in xy)."""
    e = np.array([-u[1], u[0], 0.0])
    nrm = np.linalg.norm(e)
    return e / (nrm or 1.0)


def _helix(P0, direction, n, phase=0.0):
    """n nucleotide frames of ONE strand of a B-helix, axis from P0 along `direction` (unit), length
    n*RISE. Axis stays on z=0; the backbone winds at RADIUS (this is the only source of z-thickness)."""
    u = direction
    e1 = _perp_inplane(u)
    e2 = np.cross(u, e1)                                   # completes the frame (has a z-component)
    out = []
    for i in range(n):
        axis = P0 + u * (i * RISE)
        ang = phase + i * TWIST
        rad = math.cos(ang) * e1 + math.sin(ang) * e2
        out.append((axis + RADIUS * rad, -rad, u))        # (com, a1 inward, a3 = axis)
    return out


def build_wireframe(outline, edge_bp=44, seed=1):
    """Outline -> (nucleotides, strands, report). Strand 0 is the scaffold routing the A-trail; the
    remaining strands are per-edge-pass complementary staples. Geometry is planar (z=0 axes)."""
    rng = np.random.RandomState(seed)
    loops = _normalize_outline(outline)
    V2, outline_edges = _dedup_vertices(loops)
    if len(outline_edges) == 0:
        raise ValueError("outline produced no edges")

    comps = _components(len(V2), outline_edges)
    bridges = _bridge_edges(V2, comps) if len(comps) > 1 else []
    all_edges = list(outline_edges) + list(bridges)

    # scale so the SHORTEST edge spans exactly edge_bp nucleotides -> helices meet their vertices.
    L = np.array([np.linalg.norm(V2[a] - V2[b]) for a, b in all_edges])
    lmin = float(L.min())
    if not np.all(np.isfinite(L)) or lmin <= 1e-9:
        raise ValueError("degenerate outline: min edge length %.3g" % lmin)
    scale = (edge_bp * RISE) / lmin                       # world units per outline unit
    V = np.c_[V2 * scale, np.zeros(len(V2))]              # planar 3D, z = 0
    edge_nt = {}
    for (a, b) in all_edges:
        d = float(np.linalg.norm(V[a] - V[b]))
        edge_nt[(a, b)] = max(edge_bp, int(round(d / RISE)))

    # A-trail: double every edge (out + back) -> directed arcs -> single Eulerian circuit.
    arcs = []
    for (a, b) in all_edges:
        arcs.append((a, b))
        arcs.append((b, a))
    circuit = _eulerian_circuit(len(V), arcs)

    nts = []
    scaffold = []
    pass_count = {}
    edge_scaf = {}                # (key, p) -> {"idxs": [...], "fwd": bool} ; p in {0,1} = the DX's 2 helices
    vertex_xovers = 0
    prev_key = None
    for ei in circuit:
        a, b = arcs[ei]
        key = tuple(sorted((a, b)))
        p = pass_count.get(key, 0)
        pass_count[key] = p + 1
        n = max(2, edge_nt[key] - INSET_BP)
        Pa, Pb = V[a], V[b]
        u = Pb - Pa
        u = u / (np.linalg.norm(u) or 1.0)
        # Offset the two passes to OPPOSITE sides of a CANONICAL edge frame (key[0]->key[1]) so pass 0
        # and pass 1 become the two parallel helices of one DX (separated by DX_SEP), not colocated.
        ck = V[key[1]] - V[key[0]]
        cperp = _perp_inplane(ck / (np.linalg.norm(ck) or 1.0))
        side = (DX_SEP * 0.5) * (1.0 if p == 0 else -1.0) * cperp
        P0 = Pa + u * (INSET_BP * RISE) + side
        idxs = []
        for (com, a1, a3) in _helix(P0, u, n):
            i = len(nts)
            nts.append({"pos": com, "a1": a1, "a3": a3, "base": _BASES[rng.randint(4)], "strand": 0})
            scaffold.append(i)
            idxs.append(i)
        # a scaffold vertex crossover: the join between the previous edge's last nt and this edge's
        # first nt lands at a shared vertex whenever the circuit switches to a different edge.
        if prev_key is not None and prev_key != key:
            vertex_xovers += 1
        prev_key = key
        edge_scaf[(key, p)] = {"idxs": idxs, "fwd": (a, b) == key}

    # --------- DX staple crossovers: tie each edge's two antiparallel helices into a DX tile ----------
    # Per edge we have helix-0 and helix-1 (the two A-trail passes). Index both by a common CANONICAL
    # axial coordinate x = 0..n-1 (key[0]->key[1]); then split the edge into ~2-turn windows and, per
    # window, lay ONE staple that covers helix 0 over the window (antiparallel) and crosses over to
    # helix 1 for the same window — a reciprocal A<->B crossover at every window boundary (the DX
    # junction). Consecutive windows put their crossover on alternating helices, matching a DX tile.
    strands = [scaffold]
    dx_members = 0
    staple_xovers = 0

    def _axget(rec, x):                                   # scaffold nt index at canonical axial x
        idxs = rec["idxs"]
        return idxs[x] if rec["fwd"] else idxs[len(idxs) - 1 - x]

    def _stap_nt(scaf_i, sid):                            # complement placed across the duplex
        s = nts[scaf_i]
        com = s["pos"] + 2 * RADIUS * s["a1"]
        j = len(nts)
        nts.append({"pos": com, "a1": -s["a1"], "a3": -s["a3"],
                    "base": _COMP[s["base"]], "strand": sid})
        return j

    edge_keys = sorted(set(k for (k, _p) in edge_scaf))
    for key in edge_keys:
        r0 = edge_scaf.get((key, 0))
        r1 = edge_scaf.get((key, 1))
        if r0 is None or r1 is None:                      # a non-doubled edge can't form a DX; skip
            continue
        dx_members += 1
        n = min(len(r0["idxs"]), len(r1["idxs"]))
        nwin = max(2, int(round(n / float(XOVER_BP))))
        bounds = [int(round(w * n / nwin)) for w in range(nwin + 1)]
        for w in range(nwin):
            lo, hi = bounds[w], bounds[w + 1]
            if hi - lo < 1:
                continue
            hA, hB = (r0, r1) if (w % 2 == 0) else (r1, r0)   # alternate leading helix per window
            sid = len(strands)
            stap = []
            for x in range(hi - 1, lo - 1, -1):           # arm on helix A, antiparallel (hi-1 -> lo)
                stap.append(_stap_nt(_axget(hA, x), sid))
            for x in range(lo, hi):                       # crossover, arm on helix B (lo -> hi-1)
                stap.append(_stap_nt(_axget(hB, x), sid))
            staple_xovers += 1                            # the A->B crossover inside this staple
            strands.append(stap)

    report = {
        "n_loops": len(loops),
        "n_vertices": int(len(V)),
        "n_edges": int(len(outline_edges)),             # polygon members (excludes connectivity bridges)
        "n_bridge_edges": int(len(bridges)),
        "n_components": len(comps),
        "single_scaffold": True,                         # bridges guarantee one Eulerian circuit
        "scaffold_edge_visits": len(circuit),            # == 2*(outline+bridge) edges
        "scaffold_nt": len(scaffold),
        "edge_bp": int(edge_bp),
        # DX cross-section
        "dx_members": int(dx_members),                   # edges realized as a 2-duplex DX
        "helices_per_edge": 2,
        "dx_separation_nm": float(DX_SEP_NM),
        "staple_crossovers": int(staple_xovers),         # A<->B reciprocal crossovers (DX junctions)
        "vertex_scaffold_crossovers": int(vertex_xovers),
        "edge_scaf": edge_scaf,                          # for antiparallel/geometry checks
    }
    return nts, strands, report


# ------------------------------------------------------------------------------------ oxDNA writing
def _write_oxdna(nts, strands, out_dir, box=None):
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
    if box is None:
        P = np.array([nt["pos"] for nt in nts])
        box = float(max(20.0, 2.0 * (np.abs(P).max() + 5.0)))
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


def wireframe2d_to_oxdna(outline, out_dir, edge_bp=44):
    """Clean-room PERDIX-2D: a planar polygon outline (list of [x,y] vertices, a list of such loops, or
    a named glyph/letter like 'A' / 'square' / 'star') -> a native, planar oxDNA wireframe.

    Returns {"top", "oxdna", "n_nt", "scaffold_nt", "n_edges"} (plus routing/planarity extras)."""
    nts, strands, report = build_wireframe(outline, edge_bp=edge_bp)
    conf, top = _write_oxdna(nts, strands, out_dir)
    z = np.array([nt["pos"][2] for nt in nts])

    # Verify the two helices of every DX are antiparallel (mean a3 dot ~ -1) and measure their spacing.
    edge_scaf = report.pop("edge_scaf")
    dots, seps = [], []
    for key in sorted(set(k for (k, _p) in edge_scaf)):
        r0, r1 = edge_scaf.get((key, 0)), edge_scaf.get((key, 1))
        if r0 is None or r1 is None:
            continue
        a3_0 = np.mean([nts[i]["a3"] for i in r0["idxs"]], axis=0)
        a3_1 = np.mean([nts[i]["a3"] for i in r1["idxs"]], axis=0)
        dots.append(float(np.dot(a3_0, a3_1) /
                          ((np.linalg.norm(a3_0) * np.linalg.norm(a3_1)) or 1.0)))
        c0 = np.mean([nts[i]["pos"] for i in r0["idxs"]], axis=0)
        c1 = np.mean([nts[i]["pos"] for i in r1["idxs"]], axis=0)
        seps.append(float(np.linalg.norm(c0 - c1)) * NM_PER_UNIT)

    report.update({
        "top": top, "oxdna": conf,
        "n_nt": int(len(nts)), "n_strands": int(len(strands)),
        "z_abs_max": float(np.abs(z).max()), "z_std": float(z.std()),
        "dx_antiparallel_max_dot": (max(dots) if dots else None),   # <0 means every DX pair antiparallel
        "dx_mean_separation_nm": (float(np.mean(seps)) if seps else None),
    })
    return report


if __name__ == "__main__":            # tiny smoke demo
    import tempfile
    for name in ("square", "triangle", "A"):
        d = tempfile.mkdtemp()
        r = wireframe2d_to_oxdna(name, d, edge_bp=44)
        print(name, {k: r[k] for k in ("n_edges", "n_nt", "scaffold_nt", "single_scaffold", "z_abs_max")})
