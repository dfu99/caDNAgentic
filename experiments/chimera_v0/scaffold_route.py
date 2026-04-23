"""
scaffold_route.py — Build a SINGLE Eulerian scaffold path through the
combined chimera (hemisphere rings + dome wireframe + interface bridges).

Step 2 of the original 3-pronged plan ("Eulerian-circuit on combined graph").

Graph construction:
- Hemisphere ring vertices: each helix endpoint at (helix_id, end={0,L}).
  Ring k has n_hel[k] helices; each helix has 2 endpoints.
- Hemisphere ring edges: each helix is one duplex edge (low → high).
- Inter-ring edges: between adjacent rings, k↔k+1, at consecutive helices
  that share angular position — adds (n_hel[min]) crossover bridges per
  ring boundary.
- Top-ring → dome interface edges: 5 connections from selected top-ring
  helix endpoints to the 5 base-pentagon vertices of the dome.
- Dome edges: from `geom_v0.geodesic_v3_decagonal_vertices_and_edges` etc.

The combined multigraph is augmented (Chinese Postman) if not Eulerian,
then traversed with Hierholzer to yield ONE closed scaffold circuit.

Output: ordered list of vertex IDs forming the closed circuit, plus a
breakdown of bp consumed per segment, validating against M13's 7249 bp.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections import Counter, defaultdict, deque
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "experiments" / "chimera_v0"))

from geom_v0 import (  # noqa
    DECAGON_CIRCUMRADIUS_FACTOR,
    PENTAGON_CIRCUMRADIUS_FACTOR,
    _chinese_postman_augment,
    _find_euler_circuit,
    geodesic_v3_decagonal_vertices_and_edges,
    geodesic_v7_decagonal_antiprism_vertices_and_edges,
    hemisphere_helix_positions,
    orient_face_down,
    dodecahedron_edges,
    dodecahedron_vertices,
    filter_open_dome,
)


M13_BP = 7249
BP_PER_NM = 1.0 / 0.34
INTER_RING_LINKER_BP = 7
INTERFACE_VERTEX_BP = 15
HELIX_CAP_BP = 6


@dataclass
class CombinedGraph:
    """Vertex-tagged multigraph for the chimera.

    Vertices are tagged by namespace:
      - ('hemi', ring_k, helix_i, end)  end ∈ {0,1}
      - ('dome', dome_v_idx)
    Edges are unordered pairs of vertex tags.
    """
    vertices: list = field(default_factory=list)
    edges: list = field(default_factory=list)  # list of (u_idx, v_idx, kind, length_nm)
    vid: dict = field(default_factory=dict)    # tag → idx

    def add_vertex(self, tag) -> int:
        if tag in self.vid:
            return self.vid[tag]
        idx = len(self.vertices)
        self.vertices.append(tag)
        self.vid[tag] = idx
        return idx

    def add_edge(self, u_tag, v_tag, kind, length_nm):
        u = self.add_vertex(u_tag)
        v = self.add_vertex(v_tag)
        self.edges.append((u, v, kind, length_nm))


def build_combined_graph(
    radius_nm: float = 25.0,
    edge_nm: float = 14.28,
    dome_variant: str = "v3_decagonal",
    hemisphere_helix_length_nm: float = None,
) -> CombinedGraph:
    """Build the combined hemisphere+dome multigraph.

    Args:
        radius_nm: hemisphere radius
        edge_nm:   dome wireframe edge length
        dome_variant: which top cap to use ('v3_decagonal', 'v7_antiprism', 'open_dome')
        hemisphere_helix_length_nm: if given, override per-helix length;
            otherwise use a fraction of ring perimeter as the helix duplex length.

    Returns: CombinedGraph
    """
    g = CombinedGraph()

    # ── Hemisphere rings ────────────────────────────────────────────────
    _, rings = hemisphere_helix_positions(radius_nm)
    # rings: list of (z, r, n_hel)

    # Each helix in each ring is one duplex edge between its two endpoints.
    # Helix length ≈ ring_arc_per_helix (1 helix per arc segment of length 2πr/n_hel)
    # For axisymmetric DNAxiS rings, the helix runs along the ring direction.
    for k, (z, r, n_hel) in enumerate(rings):
        if n_hel < 1:
            continue
        arc = 2 * math.pi * r / n_hel if n_hel > 0 else 0.0
        for i in range(n_hel):
            u_tag = ("hemi", k, i, 0)
            v_tag = ("hemi", k, i, 1)
            g.add_edge(u_tag, v_tag, "hemi_helix", arc)

    # Inter-ring crossovers: ring k <-> ring k+1.
    # EVERY helix needs at least one inter-ring connection or it becomes orphaned.
    # Strategy: for each helix in the LARGER ring, connect to the nearest helix
    # in the SMALLER ring (by angle). Then for each helix in the SMALLER ring
    # that wasn't reached, add an extra crossover to its nearest LARGER-ring helix.
    for k in range(len(rings) - 1):
        n_lo = rings[k][2]
        n_hi = rings[k + 1][2]
        if n_lo < 1 or n_hi < 1:
            continue
        smaller, larger = (n_hi, n_lo) if n_hi <= n_lo else (n_lo, n_hi)
        is_lower_larger = n_lo >= n_hi
        smaller_reached = set()
        for i_large in range(larger):
            angle_l = 2 * math.pi * i_large / larger
            i_small = round(angle_l * smaller / (2 * math.pi)) % smaller
            smaller_reached.add(i_small)
            i_lo = i_large if is_lower_larger else i_small
            i_hi = i_small if is_lower_larger else i_large
            u = ("hemi", k, i_lo, 1)
            v = ("hemi", k + 1, i_hi, 0)
            g.add_edge(u, v, "inter_ring", INTER_RING_LINKER_BP / BP_PER_NM)
        for i_small in range(smaller):
            if i_small in smaller_reached:
                continue
            angle_s = 2 * math.pi * i_small / smaller
            i_large = round(angle_s * larger / (2 * math.pi)) % larger
            i_lo = i_large if is_lower_larger else i_small
            i_hi = i_small if is_lower_larger else i_large
            u = ("hemi", k, i_lo, 1)
            v = ("hemi", k + 1, i_hi, 0)
            g.add_edge(u, v, "inter_ring", INTER_RING_LINKER_BP / BP_PER_NM)

    # ── Dome wireframe ──────────────────────────────────────────────────
    if dome_variant == "v3_decagonal":
        dome_verts, dome_edges, base_idx = geodesic_v3_decagonal_vertices_and_edges(edge_nm)
    elif dome_variant == "v7_antiprism":
        dome_verts, dome_edges, base_idx = geodesic_v7_decagonal_antiprism_vertices_and_edges(edge_nm)
    elif dome_variant == "open_dome":
        d_raw = dodecahedron_vertices(edge_nm)
        d_raw, _face = orient_face_down(d_raw, edge_nm)
        d_filt, _keep = filter_open_dome(d_raw, edge_nm)
        dome_verts = d_filt
        dome_edges = dodecahedron_edges(d_filt, edge_nm)
        # bottom layer is the 5 vertices at z≈0
        z = d_filt[:, 2]
        base_idx = [i for i in range(len(d_filt)) if z[i] < 0.05 * edge_nm]
    else:
        raise ValueError(f"unknown dome_variant: {dome_variant}")

    # Add dome edges to combined graph
    for (i, j) in dome_edges:
        g.add_edge(("dome", i), ("dome", j), "dome_edge", edge_nm)

    # ── Interface bridges: top-ring helix → dome base vertex ───────────
    # Pick K = len(base_idx) evenly-spaced top-ring helices to connect.
    n_base = len(base_idx)
    top_z, top_r, top_n = rings[-1]
    if top_n >= n_base:
        # Use n_base evenly-spaced helices
        for k_link in range(n_base):
            i_top = round(k_link * top_n / n_base) % top_n
            dome_v = base_idx[k_link]
            u = ("hemi", len(rings) - 1, i_top, 1)  # top-ring helix end
            v = ("dome", dome_v)
            g.add_edge(u, v, "interface", INTERFACE_VERTEX_BP / BP_PER_NM)

    return g


def degree_sequence(g: CombinedGraph) -> Counter:
    deg: Counter = Counter()
    for u, v, _, _ in g.edges:
        deg[u] += 1
        deg[v] += 1
    return deg


def make_eulerian(g: CombinedGraph) -> tuple[CombinedGraph, int]:
    """Augment graph with Chinese Postman pairing of odd-degree vertices.

    Returns (augmented_graph, n_extra_edges).
    """
    deg = degree_sequence(g)
    odd = [v for v, d in deg.items() if d % 2 == 1]
    if not odd:
        return g, 0

    # Greedy pairing — pair odd vertices in adjacent order. Better would be
    # min-weight matching but for prototyping greedy suffices.
    aug = CombinedGraph(
        vertices=g.vertices.copy(),
        edges=g.edges.copy(),
        vid=g.vid.copy(),
    )
    # Median edge length as a stand-in for the duplicated traversal cost
    edge_lens = [e[3] for e in g.edges]
    median_len = sorted(edge_lens)[len(edge_lens) // 2] if edge_lens else 1.0
    n_extra = 0
    for i in range(0, len(odd), 2):
        if i + 1 >= len(odd):
            break
        u_idx = odd[i]
        v_idx = odd[i + 1]
        u_tag = aug.vertices[u_idx]
        v_tag = aug.vertices[v_idx]
        aug.add_edge(u_tag, v_tag, "cp_extra", median_len)
        n_extra += 1
    return aug, n_extra


def hierholzer(g: CombinedGraph) -> list[int]:
    """Find Euler circuit on g (must be Eulerian). Returns vertex idx sequence."""
    adj = defaultdict(list)
    edge_used = [False] * len(g.edges)
    for idx, (u, v, _, _) in enumerate(g.edges):
        adj[u].append([v, idx])
        adj[v].append([u, idx])

    ptr = defaultdict(int)
    start = next((v for v in range(len(g.vertices)) if adj[v]), 0)
    stack = [start]
    circuit: deque = deque()

    while stack:
        v = stack[-1]
        advanced = False
        while ptr[v] < len(adj[v]):
            nbr, eidx = adj[v][ptr[v]]
            ptr[v] += 1
            if not edge_used[eidx]:
                edge_used[eidx] = True
                stack.append(nbr)
                advanced = True
                break
        if not advanced:
            circuit.appendleft(stack.pop())

    if not all(edge_used):
        # graph disconnected — return what we have plus warning
        n_unused = sum(1 for u in edge_used if not u)
        sys.stderr.write(
            f"warning: hierholzer left {n_unused}/{len(edge_used)} edges unused — "
            f"graph not connected\n"
        )

    return list(circuit)


def scaffold_summary(g_orig: CombinedGraph, g_aug: CombinedGraph, circuit: list[int]) -> dict:
    """Compute bp-budget breakdown of the Euler scaffold circuit.

    g_orig is the original (un-augmented) graph; g_aug includes CP extras.
    The bp budget uses the augmented graph since extras are real scaffold cost.
    """
    edge_lens_by_kind: defaultdict = defaultdict(float)
    n_edges_by_kind: defaultdict = defaultdict(int)
    for u, v, kind, length in g_aug.edges:
        edge_lens_by_kind[kind] += length
        n_edges_by_kind[kind] += 1

    total_nm = sum(edge_lens_by_kind.values())
    total_bp = int(round(total_nm * BP_PER_NM))

    # Count odd-degree vertices BEFORE augmentation (the meaningful number)
    deg = degree_sequence(g_orig)
    n_odd = sum(1 for d in deg.values() if d % 2 == 1)

    # Count unique edges traversed in the circuit
    n_steps = len(circuit) - 1

    # Connectivity check
    visited = set([circuit[0]] if circuit else [])
    for i in range(1, len(circuit)):
        visited.add(circuit[i])
    n_connected_verts = len(visited)

    return {
        "n_vertices_original": len(g_orig.vertices),
        "n_edges_original": len(g_orig.edges),
        "n_edges_after_augmentation": len(g_aug.edges),
        "n_steps_in_circuit": n_steps,
        "n_connected_vertices": n_connected_verts,
        "is_closed_circuit": (
            len(circuit) > 1 and circuit[0] == circuit[-1]
        ),
        "n_odd_degree_before_augmentation": n_odd,
        "edges_by_kind": {k: int(n) for k, n in n_edges_by_kind.items()},
        "nm_by_kind": {k: round(v, 2) for k, v in edge_lens_by_kind.items()},
        "total_scaffold_nm": round(total_nm, 2),
        "total_scaffold_bp": total_bp,
        "m13_capacity_bp": M13_BP,
        "fits_m13": total_bp <= M13_BP,
        "scaffold_utilization": round(total_bp / M13_BP, 3),
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--radius", type=float, default=25.0)
    p.add_argument("--edge", type=float, default=14.28)
    p.add_argument("--dome", type=str, default="v3_decagonal",
                   choices=["v3_decagonal", "v7_antiprism", "open_dome"])
    p.add_argument("--out", type=Path, default=None)
    args = p.parse_args()

    g = build_combined_graph(args.radius, args.edge, args.dome)
    aug, n_extra = make_eulerian(g)
    circuit = hierholzer(aug)
    summary = scaffold_summary(g, aug, circuit)
    summary["params"] = {
        "radius_nm": args.radius, "edge_nm": args.edge, "dome": args.dome,
        "chinese_postman_extra_edges": n_extra,
    }
    print(json.dumps(summary, indent=2))
    if args.out:
        args.out.write_text(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
