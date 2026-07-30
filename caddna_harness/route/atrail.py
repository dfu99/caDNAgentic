"""Clean-room A-trail scaffold-routing TOPOLOGY for wireframe DNA origami.

The published principle (DAEDALUS/PERDIX/TALOS), reimplemented from scratch:
  - a mesh's EDGES become DNA duplex members, its VERTICES become multi-arm junctions;
  - ONE scaffold routes a single circuit that traverses every edge TWICE — out one helix of the
    duplex, back the other — so  scaffold_nt = sum_edges 2 * edge_bp;
  - a SPANNING TREE splits edges into scaffold-crossover-free (tree) and single-crossover (non-tree).

This module computes that routing topology with plain graph theory (networkx) — my own code, using
pyDAEDALUS only as a numeric oracle to check against. 3D coordinate placement, staple breaking,
sequence assignment, and .cndo/oxDNA emission are subsequent phases; the non-crossing A-trail
refinement (vertex rotation system) is noted where it enters. Boundary='closed' is DAEDALUS;
boundary='open' is the PERDIX-2D delta (next).
"""
import numpy as np
import networkx as nx

AXIAL_RISE_NM = 0.34            # ~nm per bp
BP_PER_TURN_AFORM = 11         # A-form: min_edge = turns * 11 (matches DAEDALUS/PERDIX A-form)
BP_PER_TURN_BFORM = 10         # B-form: turns * 10


def edges_of_faces(faces):
    """Undirected edge set from a face list (each face = ordered vertex indices)."""
    E = set()
    for f in faces:
        n = len(f)
        for k in range(n):
            E.add(tuple(sorted((f[k], f[(k + 1) % n]))))
    return sorted(E)


def edge_lengths_bp(verts, edges, min_edge_bp, aform=True):
    """Edge lengths in bp: the SHORTEST edge == min_edge_bp exactly; longer edges scaled and snapped
    to a whole number of TURNS (so crossovers land on the helix, as the wireframe tools require).
    A-form snaps to multiples of 11 bp/turn, B-form to 10 — matching min_edge = turns*(11|10)."""
    bpt = BP_PER_TURN_AFORM if aform else BP_PER_TURN_BFORM
    V = np.asarray(verts, float)
    L = np.array([np.linalg.norm(V[a] - V[b]) for a, b in edges])
    lmin = L.min() or 1.0
    turns_min = max(1, int(round(min_edge_bp / bpt)))
    turns = [max(turns_min, int(round(turns_min * (l / lmin)))) for l in L]
    return [t * bpt for t in turns], [int(round(min_edge_bp * (l / lmin))) for l in L]


def route_atrail(verts, faces, min_edge_bp=44, boundary="closed"):
    """Compute the A-trail scaffold routing topology for a mesh (verts, faces).

    Returns a dict of the routing invariants — the pieces a downstream geometry/sequence phase needs,
    and the numbers we validate against the oracle."""
    edges = edges_of_faces(faces)
    G = nx.Graph()
    G.add_nodes_from(range(len(verts)))
    G.add_edges_from(edges)

    # spanning tree -> scaffold-crossover placement (tree edge = 0 xover, non-tree = 1 xover)
    T = nx.minimum_spanning_tree(G)
    tree = set(tuple(sorted(e)) for e in T.edges())
    n_tree = len(tree)
    n_xover = len(edges) - n_tree

    # scaffold double-covers each edge: doubled-edge multigraph -> every degree even -> Eulerian.
    # The Eulerian circuit is the scaffold's edge-traversal sequence (each mesh edge visited twice).
    M = nx.MultiGraph()
    M.add_nodes_from(range(len(verts)))
    for (a, b) in edges:
        M.add_edge(a, b)
        M.add_edge(a, b)
    connected = nx.is_connected(G)
    eulerian = connected and nx.is_eulerian(M)
    circuit = list(nx.eulerian_circuit(M)) if eulerian else None

    bp, raw_bp = edge_lengths_bp(verts, edges, min_edge_bp)
    edge_bp = dict(zip(edges, bp))
    scaffold_nt = sum(2 * b for b in bp)   # the defining A-trail invariant

    return {
        "boundary": boundary,
        "n_vertices": len(verts), "n_edges": len(edges), "n_faces": len(faces),
        "euler_chi": len(verts) - len(edges) + len(faces),
        "n_tree_edges": n_tree, "n_scaffold_crossovers": n_xover,
        "single_scaffold_circuit": bool(circuit is not None),
        "scaffold_edge_visits": (len(circuit) if circuit else 0),   # == 2*n_edges for a valid A-trail
        "scaffold_nt": scaffold_nt,
        "min_edge_bp": min_edge_bp, "edge_bp": edge_bp,
        # A-trail refinement (non-crossing, via the vertex rotation system) + 3D geometry / staples /
        # .cndo emission are the next phases; topology above is what we validate now.
        "phase": "topology",
    }


def validate_against(verts, faces, oracle_scaffold_nt, min_edge_bp=44, tol=0):
    """Compare our clean-room routing to an oracle's scaffold length. Returns (ok, report)."""
    r = route_atrail(verts, faces, min_edge_bp=min_edge_bp)
    expect_visits = 2 * r["n_edges"]
    checks = {
        "single_scaffold_circuit": r["single_scaffold_circuit"] is True,
        "each_edge_visited_twice": r["scaffold_edge_visits"] == expect_visits,
        "spanning_tree_count": r["n_tree_edges"] == r["n_vertices"] - 1,
        "crossover_count": r["n_scaffold_crossovers"] == r["n_edges"] - (r["n_vertices"] - 1),
        "scaffold_nt_matches_oracle": abs(r["scaffold_nt"] - oracle_scaffold_nt) <= tol,
    }
    r["oracle_scaffold_nt"] = oracle_scaffold_nt
    r["checks"] = checks
    r["ok"] = all(checks.values())
    return r["ok"], r
