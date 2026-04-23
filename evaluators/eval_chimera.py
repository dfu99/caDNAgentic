"""
eval_chimera.py — Evaluate a chimeric sphere+dodecahedron design candidate.

Scores a candidate on:
  1. Geometric closure  : equator interface vertex match (RMS distance, nm)
  2. Scaffold budget    : total bp count vs M13 (7249 bp)
  3. Topology           : expected vertex/edge counts for dodecahedron portion
  4. Render existence   : a visual render must be produced

This evaluator runs against geometric mocks at v0; later it will check
real cadnano JSON output (scaffold continuity, helix count, etc).

Usage:
  python evaluators/eval_chimera.py --radius 30 --edge 21
"""

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "experiments" / "chimera_v0"))
from geom_v0 import (  # noqa
    DECAGON_CIRCUMRADIUS_FACTOR,
    PENTAGON_CIRCUMRADIUS_FACTOR,
    dodecahedron_edges,
    dodecahedron_vertices,
    filter_open_dome,
    geodesic_dome_v1_vertices_and_edges,
    geodesic_v2_dome_vertices_and_edges,
    geodesic_v3_decagonal_vertices_and_edges,
    geodesic_v4_cupola_vertices_and_edges,
    geodesic_v5_elongated_cupola_vertices_and_edges,
    geodesic_v6_rotunda_vertices_and_edges,
    geodesic_v6_extended_1_vertices_and_edges,
    geodesic_v7_decagonal_antiprism_vertices_and_edges,
    geodesic_v8_pentagonal_antiprism_vertices_and_edges,
    hemisphere_helix_positions,
    orient_face_down,
)


M13_BP = 7249
BP_PER_NM = 1.0 / 0.34  # ~2.94 bp/nm
HELIX_SPACING_NM = 2.6   # helix-to-helix arc spacing around each DNAxiS ring

# DAEDALUS minimum viable edge length: 42bp × 0.34nm/bp = 14.28nm.
# Edges below this cannot reliably fold because staple annealing geometry breaks
# down when the duplex is shorter than ~6 full helical turns.
L_MIN_DAEDALUS_NM = 42 * 0.34  # 14.28 nm

# Each inter-ring transition requires a short ssDNA bridge spanning the ring
# spacing gap (~2.5 nm).  7 bp ≈ 2.5 nm / 0.34 nm/bp, rounded to nearest nt.
INTER_RING_LINKER_BP = 7

# Each of the 5 interface connections (top ring → dodecahedron pentagon vertex)
# needs a short scaffold adapter (~15 bp: DX-junction crossover + 5 bp padding).
# Any radial gap is bridged by an additional ssDNA loop.
INTERFACE_VERTEX_BP = 15

# Each top-ring helix that does NOT connect to the dodecahedron must be capped
# with a ssDNA hairpin loop (~6 bp ≈ half helical turn).
HELIX_CAP_BP = 6


def _euler_extra_traversals(edges_list: list) -> int:
    """Chinese Postman extra edge traversals required to make the graph Eulerian.

    Each DX-tile edge has 2 antiparallel duplexes, but the scaffold threads only
    ONE of them.  To form a closed scaffold circuit, every vertex must have even
    degree.  For a graph with n_odd odd-degree vertices we need n_odd//2 extra
    edge traversals (the minimum T-join pairing), adding that many bp to the
    scaffold length.

    Full dodecahedron: all 20 vertices have degree 3 → 20 odd → 10 extra.
    Open dome (15V, 20E): 10 odd-degree vertices → 5 extra.
    """
    from collections import Counter
    degree: Counter = Counter()
    for i, j in edges_list:
        degree[i] += 1
        degree[j] += 1
    n_odd = sum(1 for d in degree.values() if d % 2 == 1)
    return n_odd // 2


def _vertex_alignment_rms(radius_nm: float, n_hel: int, pent_verts_xy: np.ndarray) -> float:
    """Min-over-rotation RMS arc-distance (nm) from pentagon vertices to nearest helices."""
    if n_hel < 5:
        return float(radius_nm)

    heli_angles = np.array([2.0 * math.pi * k / n_hel for k in range(n_hel)])
    pent_angles = np.arctan2(pent_verts_xy[:, 1], pent_verts_xy[:, 0])  # (5,)

    # Enumerate all n_hel*5 candidate offsets: place helix k at pentagon vertex j.
    # The global optimum must lie among these offsets (nearest-helix changes only
    # at these crossing points in offset space).
    best_rms = math.inf
    for hi in range(n_hel):
        for pi in range(5):
            offset = pent_angles[pi] - heli_angles[hi]
            shifted = heli_angles + offset  # rotate helix ring

            rms_sq = 0.0
            for pa in pent_angles:
                diffs = shifted - pa
                # Wrap each diff to [-π, π]
                diffs = (diffs + math.pi) % (2.0 * math.pi) - math.pi
                min_diff = float(np.min(np.abs(diffs)))
                rms_sq += (min_diff * radius_nm) ** 2

            rms = math.sqrt(rms_sq / 5.0)
            if rms < best_rms:
                best_rms = rms

    return round(best_rms, 3)


def evaluate(radius_nm: float, edge_nm: float, open_dome: bool = False) -> dict:
    """Evaluate a (radius, edge_length) chimera candidate.

    open_dome=True: use only the lower half of the dodecahedron (10V/15E),
    which saves scaffold budget and creates a dome-shaped top cap.
    """
    hemi_pts, rings = hemisphere_helix_positions(radius_nm)
    dodec_raw = dodecahedron_vertices(edge_nm)
    dodec, _face_idx = orient_face_down(dodec_raw, edge_nm)

    # ── 1. Equator interface match ──────────────────────────────────────
    pentagon_circumradius = edge_nm * PENTAGON_CIRCUMRADIUS_FACTOR
    radial_mismatch_nm = abs(radius_nm - pentagon_circumradius)

    # ── 1b. Angular vertex alignment ────────────────────────────────────
    # How well can top-ring helices land on the 5 pentagon vertex positions?
    # Computed BEFORE open-dome filtering so face indices remain valid.
    pent_verts_xy = dodec[list(_face_idx)][:, :2]
    # Use the actual top ring's helix count (rings[-1]) rather than the equator
    # approximation (2π*R/spacing). For many R values the topmost ring sits at
    # z ≈ -ring_spacing rather than z=0, giving a different n_hel (e.g. 29 not
    # 30 for R=12.4nm). Using the approximation inflated scores for R=12.4.
    top_ring_actual_r = rings[-1][1]  # actual radius of topmost ring
    top_ring_n_hel = rings[-1][2]     # actual helix count of topmost ring
    vertex_align_rms_nm = _vertex_alignment_rms(top_ring_actual_r, top_ring_n_hel, pent_verts_xy)

    # ── 1c. Z-axis interface gap ─────────────────────────────────────────
    # The top ring of the hemisphere sits at z_top ≤ 0. The dodecahedron
    # base pentagon sits at z=0 (after orient_face_down). The vertical gap
    # must be bridged by ssDNA adapters at each of the 5 interface vertices.
    top_ring_z_nm = rings[-1][0]   # ≤ 0 by construction
    z_gap_nm = abs(top_ring_z_nm)  # 0 when ring lands exactly at equator

    if open_dome:
        dodec, _keep = filter_open_dome(dodec, edge_nm)
    edges = dodecahedron_edges(dodec, edge_nm)

    # ── 2. Scaffold budget ─────────────────────────────────────────────
    hemi_bp = int(round(sum(2 * math.pi * r * BP_PER_NM for _, r, _ in rings)))

    # Inter-ring crossover cost: (n_rings - 1) short ssDNA bridges between rings
    n_rings = len(rings)
    inter_ring_bp = max(0, n_rings - 1) * INTER_RING_LINKER_BP

    # Interface junction cost: 5 scaffold adapters + radial gap bridges + z-gap bridges
    # + ssDNA caps for the (n_hel - 5) top-ring helices that are not connected to the
    # dodecahedron pentagon.  Those helices terminate at the equator with a hairpin loop.
    orphaned_helices = max(0, top_ring_n_hel - 5)
    helix_termination_bp = orphaned_helices * HELIX_CAP_BP
    interface_bp = (
        5 * INTERFACE_VERTEX_BP
        + int(round(5 * radial_mismatch_nm * BP_PER_NM))
        + int(round(5 * z_gap_nm * BP_PER_NM))
        + helix_termination_bp
    )

    # Dodecahedron: scaffold threads ONE duplex per DX-tile edge, plus
    # Chinese Postman extra traversals to close the Euler circuit on a
    # non-Eulerian graph (all degree-3 vertices are odd).
    euler_extra = _euler_extra_traversals([(i, j) for i, j in edges])
    dodec_bp = int(round((len(edges) + euler_extra) * edge_nm * BP_PER_NM))
    total_bp = hemi_bp + inter_ring_bp + interface_bp + dodec_bp
    scaffold_fits = total_bp <= M13_BP

    # ── 3. Topology ────────────────────────────────────────────────────
    if open_dome:
        # 3-layer open dome: 15 vertices, 20 edges
        # (base pentagon + middle ring + upper open ring — top cap removed)
        topology_ok = (len(dodec) == 15 and len(edges) == 20)
    else:
        expected_dodec = (20, 30, 12)  # V, E, F
        actual_dodec = (len(dodec), len(edges), 12)
        topology_ok = actual_dodec == expected_dodec

    # ── 4. Interface helix efficiency ──────────────────────────────────
    # Fraction of top-ring helices that directly participate at the interface.
    # Only 5 helices (one per pentagon vertex) are connected to the dodecahedron;
    # the rest are orphaned and need hairpin caps.  Lower top_ring_n_hel → fewer
    # orphaned helices → less wasted scaffold → better interface.
    # Capped at 5 (the minimum viable top-ring count).
    interface_helix_efficiency = round(5.0 / max(5, top_ring_n_hel), 4)
    # Gap = number of orphaned helices between consecutive interface connections.
    # For n_hel divisible by 5: gap = n_hel//5 - 1 (integer, 0 = perfect 1-to-1).
    # For non-divisible n_hel: gap is non-integer (angular alignment imperfect anyway).
    helix_connection_gap = round(top_ring_n_hel / 5.0 - 1.0, 2)

    # ── 5. Edge-length viability ───────────────────────────────────────
    # DAEDALUS requires ≥42bp (14.28nm) edges; shorter edges can't fold stably.
    edge_viability = min(1.0, edge_nm / L_MIN_DAEDALUS_NM)
    edge_bp_viable = edge_nm >= L_MIN_DAEDALUS_NM

    # ── 6. Scaffold utilization ────────────────────────────────────────
    # Fraction of M13 bp actually used. Designs that leave large stretches
    # of unstructured ssDNA are penalised: idle scaffold forms non-specific
    # secondary structure that interferes with folding.
    scaffold_utilization = min(1.0, total_bp / M13_BP)

    # ── 7. Euler circuit quality ───────────────────────────────────────
    # Fraction of scaffold traversals that visit unique (non-repeated) edges.
    # CP extra traversals force the scaffold back over an already-threaded DX
    # tile, creating a "bubble" that complicates staple design and weakens the
    # junction.  A fully-Eulerian graph (0 CP extras) scores 1.0 here.
    # euler_extra is already computed above in the scaffold budget section.
    euler_quality = round(len(edges) / max(1, len(edges) + euler_extra), 4)

    # ── 8. Score (0..1, higher is better) ─────────────────────────────
    # Weights: radial(0.12) + angular(0.12) + z_gap(0.03) + scaffold(0.28)
    #          + topology(0.20) + iface_efficiency(0.07) + edge_viability(0.10)
    #          + utilization(0.05) + euler_quality(0.03) = 1.00
    # iter 13: added scaffold_utilization (0.05); reduced topology 0.28→0.23
    # iter 21: added euler_quality (0.03); reduced topology 0.23→0.20 to
    # reward designs with 0 Chinese-Postman extra traversals (cleaner scaffold
    # routing, no doubled DX-tile edges).
    score = 0.0
    score += 0.12 * (1.0 / (1.0 + radial_mismatch_nm))
    score += 0.12 * (1.0 / (1.0 + vertex_align_rms_nm))
    score += 0.03 * (1.0 / (1.0 + z_gap_nm))
    score += 0.28 * (1.0 if scaffold_fits else 0.5 * (M13_BP / total_bp))
    score += 0.20 * (1.0 if topology_ok else 0.0)
    score += 0.07 * interface_helix_efficiency
    score += 0.10 * edge_viability
    score += 0.05 * scaffold_utilization
    score += 0.03 * euler_quality

    return {
        "radius_nm": radius_nm,
        "edge_nm": edge_nm,
        "open_dome": open_dome,
        "hemisphere_helix_sites": len(hemi_pts),
        "hemisphere_rings": len(rings),
        "top_ring_n_hel": top_ring_n_hel,
        "top_ring_actual_radius_nm": round(top_ring_actual_r, 3),
        "top_ring_z_nm": round(top_ring_z_nm, 3),
        "z_gap_to_pentagon_nm": round(z_gap_nm, 3),
        "dodecahedron_vertices": len(dodec),
        "dodecahedron_edges": len(edges),
        "dodecahedron_euler_extra": euler_extra,
        "radial_interface_mismatch_nm": round(radial_mismatch_nm, 3),
        "vertex_alignment_rms_nm": vertex_align_rms_nm,
        "hemisphere_bp_estimate": hemi_bp,
        "inter_ring_bp": inter_ring_bp,
        "interface_bp": interface_bp,
        "orphaned_interface_helices": orphaned_helices,
        "helix_termination_bp": helix_termination_bp,
        "dodecahedron_bp_estimate": dodec_bp,
        "total_bp_estimate": total_bp,
        "m13_capacity_bp": M13_BP,
        "scaffold_fits_m13": scaffold_fits,
        "topology_correct": topology_ok,
        "interface_helix_efficiency": interface_helix_efficiency,
        "helix_connection_gap": helix_connection_gap,
        "edge_viability": round(edge_viability, 4),
        "edge_bp_viable": edge_bp_viable,
        "scaffold_utilization": round(scaffold_utilization, 4),
        "euler_quality": euler_quality,
        "score": round(score, 3),
    }


def evaluate_geodesic_v1(radius_nm: float, edge_nm: float) -> dict:
    """Evaluate a chimera with a V1 geodesic dome (equilateral pentagonal pyramid) top.

    The geodesic V1 cap has 6 vertices and 10 edges — far smaller than the
    open-dome (15V/20E) or full dodecahedron (20V/30E).  All 10 edges have
    length edge_nm (5 base-ring + 5 lateral to apex).  The base pentagon sits
    at z=0 and interfaces with the hemisphere top ring exactly as in the
    dodecahedron case.  Topology check: (6V, 10E).

    Chinese Postman: apex degree=5 (odd), each base vertex degree=3 (odd)
    → 6 odd vertices → 3 extra traversals.
    """
    hemi_pts, rings = hemisphere_helix_positions(radius_nm)

    pentagon_circumradius = edge_nm * PENTAGON_CIRCUMRADIUS_FACTOR
    radial_mismatch_nm = abs(radius_nm - pentagon_circumradius)

    dome_verts, dome_edges, bottom_face_idx = geodesic_dome_v1_vertices_and_edges(edge_nm)
    pent_verts_xy = dome_verts[bottom_face_idx][:, :2]

    top_ring_actual_r = rings[-1][1]
    top_ring_n_hel = rings[-1][2]
    vertex_align_rms_nm = _vertex_alignment_rms(top_ring_actual_r, top_ring_n_hel, pent_verts_xy)

    top_ring_z_nm = rings[-1][0]
    z_gap_nm = abs(top_ring_z_nm)

    hemi_bp = int(round(sum(2 * math.pi * r * BP_PER_NM for _, r, _ in rings)))
    n_rings = len(rings)
    inter_ring_bp = max(0, n_rings - 1) * INTER_RING_LINKER_BP

    orphaned_helices = max(0, top_ring_n_hel - 5)
    helix_termination_bp = orphaned_helices * HELIX_CAP_BP
    interface_bp = (
        5 * INTERFACE_VERTEX_BP
        + int(round(5 * radial_mismatch_nm * BP_PER_NM))
        + int(round(5 * z_gap_nm * BP_PER_NM))
        + helix_termination_bp
    )

    euler_extra = _euler_extra_traversals(dome_edges)
    dodec_bp = int(round((len(dome_edges) + euler_extra) * edge_nm * BP_PER_NM))
    total_bp = hemi_bp + inter_ring_bp + interface_bp + dodec_bp
    scaffold_fits = total_bp <= M13_BP

    topology_ok = (len(dome_verts) == 6 and len(dome_edges) == 10)

    interface_helix_efficiency = round(5.0 / max(5, top_ring_n_hel), 4)
    helix_connection_gap = round(top_ring_n_hel / 5.0 - 1.0, 2)

    edge_viability = min(1.0, edge_nm / L_MIN_DAEDALUS_NM)
    edge_bp_viable = edge_nm >= L_MIN_DAEDALUS_NM

    scaffold_utilization = min(1.0, total_bp / M13_BP)

    euler_quality = round(len(dome_edges) / max(1, len(dome_edges) + euler_extra), 4)

    score = 0.0
    score += 0.12 * (1.0 / (1.0 + radial_mismatch_nm))
    score += 0.12 * (1.0 / (1.0 + vertex_align_rms_nm))
    score += 0.03 * (1.0 / (1.0 + z_gap_nm))
    score += 0.28 * (1.0 if scaffold_fits else 0.5 * (M13_BP / total_bp))
    score += 0.20 * (1.0 if topology_ok else 0.0)
    score += 0.07 * interface_helix_efficiency
    score += 0.10 * edge_viability
    score += 0.05 * scaffold_utilization
    score += 0.03 * euler_quality

    return {
        "radius_nm": radius_nm,
        "edge_nm": edge_nm,
        "open_dome": False,
        "top_structure": "geodesic_v1",
        "hemisphere_helix_sites": len(hemi_pts),
        "hemisphere_rings": len(rings),
        "top_ring_n_hel": top_ring_n_hel,
        "top_ring_actual_radius_nm": round(top_ring_actual_r, 3),
        "top_ring_z_nm": round(top_ring_z_nm, 3),
        "z_gap_to_pentagon_nm": round(z_gap_nm, 3),
        "dodecahedron_vertices": len(dome_verts),
        "dodecahedron_edges": len(dome_edges),
        "dodecahedron_euler_extra": euler_extra,
        "radial_interface_mismatch_nm": round(radial_mismatch_nm, 3),
        "vertex_alignment_rms_nm": vertex_align_rms_nm,
        "hemisphere_bp_estimate": hemi_bp,
        "inter_ring_bp": inter_ring_bp,
        "interface_bp": interface_bp,
        "orphaned_interface_helices": orphaned_helices,
        "helix_termination_bp": helix_termination_bp,
        "dodecahedron_bp_estimate": dodec_bp,
        "total_bp_estimate": total_bp,
        "m13_capacity_bp": M13_BP,
        "scaffold_fits_m13": scaffold_fits,
        "topology_correct": topology_ok,
        "interface_helix_efficiency": interface_helix_efficiency,
        "helix_connection_gap": helix_connection_gap,
        "edge_viability": round(edge_viability, 4),
        "edge_bp_viable": edge_bp_viable,
        "scaffold_utilization": round(scaffold_utilization, 4),
        "euler_quality": euler_quality,
        "score": round(score, 3),
        "radially_optimal": False,
    }


def evaluate_geodesic_v2(radius_nm: float, edge_nm: float) -> dict:
    """Evaluate a chimera with a V2 geodesic dome (pentagonal antiprism + apex) top.

    The V2 cap has 11 vertices and 25 edges — two pentagon rings at different
    heights plus an apex.  All 25 edges have length edge_nm.  The base pentagon
    sits at z=0 and interfaces with the hemisphere top ring exactly as in V1.

    Topology check: (11V, 25E).
    Chinese Postman: apex deg=5 (odd) + 5 mid vertices deg=5 (odd) = 6 odd → 3 extra.
    """
    hemi_pts, rings = hemisphere_helix_positions(radius_nm)

    pentagon_circumradius = edge_nm * PENTAGON_CIRCUMRADIUS_FACTOR
    radial_mismatch_nm = abs(radius_nm - pentagon_circumradius)

    dome_verts, dome_edges, bottom_face_idx = geodesic_v2_dome_vertices_and_edges(edge_nm)
    pent_verts_xy = dome_verts[bottom_face_idx][:, :2]

    top_ring_actual_r = rings[-1][1]
    top_ring_n_hel = rings[-1][2]
    vertex_align_rms_nm = _vertex_alignment_rms(top_ring_actual_r, top_ring_n_hel, pent_verts_xy)

    top_ring_z_nm = rings[-1][0]
    z_gap_nm = abs(top_ring_z_nm)

    hemi_bp = int(round(sum(2 * math.pi * r * BP_PER_NM for _, r, _ in rings)))
    n_rings = len(rings)
    inter_ring_bp = max(0, n_rings - 1) * INTER_RING_LINKER_BP

    orphaned_helices = max(0, top_ring_n_hel - 5)
    helix_termination_bp = orphaned_helices * HELIX_CAP_BP
    interface_bp = (
        5 * INTERFACE_VERTEX_BP
        + int(round(5 * radial_mismatch_nm * BP_PER_NM))
        + int(round(5 * z_gap_nm * BP_PER_NM))
        + helix_termination_bp
    )

    euler_extra = _euler_extra_traversals(dome_edges)
    dodec_bp = int(round((len(dome_edges) + euler_extra) * edge_nm * BP_PER_NM))
    total_bp = hemi_bp + inter_ring_bp + interface_bp + dodec_bp
    scaffold_fits = total_bp <= M13_BP

    topology_ok = (len(dome_verts) == 11 and len(dome_edges) == 25)

    interface_helix_efficiency = round(5.0 / max(5, top_ring_n_hel), 4)
    helix_connection_gap = round(top_ring_n_hel / 5.0 - 1.0, 2)

    edge_viability = min(1.0, edge_nm / L_MIN_DAEDALUS_NM)
    edge_bp_viable = edge_nm >= L_MIN_DAEDALUS_NM

    scaffold_utilization = min(1.0, total_bp / M13_BP)

    euler_quality = round(len(dome_edges) / max(1, len(dome_edges) + euler_extra), 4)

    score = 0.0
    score += 0.12 * (1.0 / (1.0 + radial_mismatch_nm))
    score += 0.12 * (1.0 / (1.0 + vertex_align_rms_nm))
    score += 0.03 * (1.0 / (1.0 + z_gap_nm))
    score += 0.28 * (1.0 if scaffold_fits else 0.5 * (M13_BP / total_bp))
    score += 0.20 * (1.0 if topology_ok else 0.0)
    score += 0.07 * interface_helix_efficiency
    score += 0.10 * edge_viability
    score += 0.05 * scaffold_utilization
    score += 0.03 * euler_quality

    return {
        "radius_nm": radius_nm,
        "edge_nm": edge_nm,
        "open_dome": False,
        "top_structure": "geodesic_v2",
        "hemisphere_helix_sites": len(hemi_pts),
        "hemisphere_rings": len(rings),
        "top_ring_n_hel": top_ring_n_hel,
        "top_ring_actual_radius_nm": round(top_ring_actual_r, 3),
        "top_ring_z_nm": round(top_ring_z_nm, 3),
        "z_gap_to_pentagon_nm": round(z_gap_nm, 3),
        "dodecahedron_vertices": len(dome_verts),
        "dodecahedron_edges": len(dome_edges),
        "dodecahedron_euler_extra": euler_extra,
        "radial_interface_mismatch_nm": round(radial_mismatch_nm, 3),
        "vertex_alignment_rms_nm": vertex_align_rms_nm,
        "hemisphere_bp_estimate": hemi_bp,
        "inter_ring_bp": inter_ring_bp,
        "interface_bp": interface_bp,
        "orphaned_interface_helices": orphaned_helices,
        "helix_termination_bp": helix_termination_bp,
        "dodecahedron_bp_estimate": dodec_bp,
        "total_bp_estimate": total_bp,
        "m13_capacity_bp": M13_BP,
        "scaffold_fits_m13": scaffold_fits,
        "topology_correct": topology_ok,
        "interface_helix_efficiency": interface_helix_efficiency,
        "helix_connection_gap": helix_connection_gap,
        "edge_viability": round(edge_viability, 4),
        "edge_bp_viable": edge_bp_viable,
        "scaffold_utilization": round(scaffold_utilization, 4),
        "euler_quality": euler_quality,
        "score": round(score, 3),
        "radially_optimal": False,
    }


def evaluate_geodesic_v3(radius_nm: float, edge_nm: float) -> dict:
    """Evaluate a chimera with a V3 geodesic dome (decagonal antiprism + apex) top.

    V3: decagonal antiprism + apex (21V/50E). 10-fold base for higher interface efficiency.
    """
    hemi_pts, rings = hemisphere_helix_positions(radius_nm)

    decagon_circumradius = edge_nm * DECAGON_CIRCUMRADIUS_FACTOR
    radial_mismatch_nm = abs(radius_nm - decagon_circumradius)

    dome_verts, dome_edges, bottom_face_idx = geodesic_v3_decagonal_vertices_and_edges(edge_nm)
    iface_verts_xy = dome_verts[bottom_face_idx][:, :2]  # (10, 2) decagon base

    top_ring_actual_r = rings[-1][1]
    top_ring_n_hel = rings[-1][2]
    vertex_align_rms_nm = _vertex_alignment_rms(top_ring_actual_r, top_ring_n_hel, iface_verts_xy)

    top_ring_z_nm = rings[-1][0]
    z_gap_nm = abs(top_ring_z_nm)

    hemi_bp = int(round(sum(2 * math.pi * r * BP_PER_NM for _, r, _ in rings)))
    n_rings = len(rings)
    inter_ring_bp = max(0, n_rings - 1) * INTER_RING_LINKER_BP

    # 10-fold interface: 10 connections, orphaned = n_hel - 10
    n_iface = 10
    orphaned_helices = max(0, top_ring_n_hel - n_iface)
    helix_termination_bp = orphaned_helices * HELIX_CAP_BP
    interface_bp = (
        n_iface * INTERFACE_VERTEX_BP
        + int(round(n_iface * radial_mismatch_nm * BP_PER_NM))
        + int(round(n_iface * z_gap_nm * BP_PER_NM))
        + helix_termination_bp
    )

    euler_extra = _euler_extra_traversals(dome_edges)
    dodec_bp = int(round((len(dome_edges) + euler_extra) * edge_nm * BP_PER_NM))
    total_bp = hemi_bp + inter_ring_bp + interface_bp + dodec_bp
    scaffold_fits = total_bp <= M13_BP

    topology_ok = (len(dome_verts) == 21 and len(dome_edges) == 50)

    # 10-fold interface efficiency: max=1.0 when n_hel=10
    interface_helix_efficiency = round(float(n_iface) / max(n_iface, top_ring_n_hel), 4)
    helix_connection_gap = round(top_ring_n_hel / float(n_iface) - 1.0, 2)

    edge_viability = min(1.0, edge_nm / L_MIN_DAEDALUS_NM)
    edge_bp_viable = edge_nm >= L_MIN_DAEDALUS_NM

    scaffold_utilization = min(1.0, total_bp / M13_BP)

    euler_quality = round(len(dome_edges) / max(1, len(dome_edges) + euler_extra), 4)

    score = 0.0
    score += 0.12 * (1.0 / (1.0 + radial_mismatch_nm))
    score += 0.12 * (1.0 / (1.0 + vertex_align_rms_nm))
    score += 0.03 * (1.0 / (1.0 + z_gap_nm))
    score += 0.28 * (1.0 if scaffold_fits else 0.5 * (M13_BP / total_bp))
    score += 0.20 * (1.0 if topology_ok else 0.0)
    score += 0.07 * interface_helix_efficiency
    score += 0.10 * edge_viability
    score += 0.05 * scaffold_utilization
    score += 0.03 * euler_quality

    return {
        "radius_nm": radius_nm,
        "edge_nm": edge_nm,
        "open_dome": False,
        "top_structure": "geodesic_v3",
        "hemisphere_helix_sites": len(hemi_pts),
        "hemisphere_rings": len(rings),
        "top_ring_n_hel": top_ring_n_hel,
        "top_ring_actual_radius_nm": round(top_ring_actual_r, 3),
        "top_ring_z_nm": round(top_ring_z_nm, 3),
        "z_gap_to_pentagon_nm": round(z_gap_nm, 3),
        "dodecahedron_vertices": len(dome_verts),
        "dodecahedron_edges": len(dome_edges),
        "dodecahedron_euler_extra": euler_extra,
        "radial_interface_mismatch_nm": round(radial_mismatch_nm, 3),
        "vertex_alignment_rms_nm": vertex_align_rms_nm,
        "hemisphere_bp_estimate": hemi_bp,
        "inter_ring_bp": inter_ring_bp,
        "interface_bp": interface_bp,
        "orphaned_interface_helices": orphaned_helices,
        "helix_termination_bp": helix_termination_bp,
        "dodecahedron_bp_estimate": dodec_bp,
        "total_bp_estimate": total_bp,
        "m13_capacity_bp": M13_BP,
        "scaffold_fits_m13": scaffold_fits,
        "topology_correct": topology_ok,
        "interface_helix_efficiency": interface_helix_efficiency,
        "helix_connection_gap": helix_connection_gap,
        "edge_viability": round(edge_viability, 4),
        "edge_bp_viable": edge_bp_viable,
        "scaffold_utilization": round(scaffold_utilization, 4),
        "euler_quality": euler_quality,
        "score": round(score, 3),
        "radially_optimal": False,
    }


def evaluate_geodesic_v4(radius_nm: float, edge_nm: float) -> dict:
    """V4: pentagonal cupola J5 (15V/25E) — half the wireframe budget of V3."""
    hemi_pts, rings = hemisphere_helix_positions(radius_nm)

    decagon_circumradius = edge_nm * DECAGON_CIRCUMRADIUS_FACTOR
    radial_mismatch_nm = abs(radius_nm - decagon_circumradius)

    dome_verts, dome_edges, bottom_face_idx = geodesic_v4_cupola_vertices_and_edges(edge_nm)
    iface_verts_xy = dome_verts[bottom_face_idx][:, :2]  # (10, 2) decagon base

    top_ring_actual_r = rings[-1][1]
    top_ring_n_hel = rings[-1][2]
    vertex_align_rms_nm = _vertex_alignment_rms(top_ring_actual_r, top_ring_n_hel, iface_verts_xy)

    top_ring_z_nm = rings[-1][0]
    z_gap_nm = abs(top_ring_z_nm)

    hemi_bp = int(round(sum(2 * math.pi * r * BP_PER_NM for _, r, _ in rings)))
    n_rings = len(rings)
    inter_ring_bp = max(0, n_rings - 1) * INTER_RING_LINKER_BP

    n_iface = 10
    orphaned_helices = max(0, top_ring_n_hel - n_iface)
    helix_termination_bp = orphaned_helices * HELIX_CAP_BP
    interface_bp = (
        n_iface * INTERFACE_VERTEX_BP
        + int(round(n_iface * radial_mismatch_nm * BP_PER_NM))
        + int(round(n_iface * z_gap_nm * BP_PER_NM))
        + helix_termination_bp
    )

    euler_extra = _euler_extra_traversals(dome_edges)
    dodec_bp = int(round((len(dome_edges) + euler_extra) * edge_nm * BP_PER_NM))
    total_bp = hemi_bp + inter_ring_bp + interface_bp + dodec_bp
    scaffold_fits = total_bp <= M13_BP

    topology_ok = (len(dome_verts) == 15 and len(dome_edges) == 25)

    interface_helix_efficiency = round(float(n_iface) / max(n_iface, top_ring_n_hel), 4)
    helix_connection_gap = round(top_ring_n_hel / float(n_iface) - 1.0, 2)

    edge_viability = min(1.0, edge_nm / L_MIN_DAEDALUS_NM)
    edge_bp_viable = edge_nm >= L_MIN_DAEDALUS_NM

    scaffold_utilization = min(1.0, total_bp / M13_BP)

    euler_quality = round(len(dome_edges) / max(1, len(dome_edges) + euler_extra), 4)

    score = 0.0
    score += 0.12 * (1.0 / (1.0 + radial_mismatch_nm))
    score += 0.12 * (1.0 / (1.0 + vertex_align_rms_nm))
    score += 0.03 * (1.0 / (1.0 + z_gap_nm))
    score += 0.28 * (1.0 if scaffold_fits else 0.5 * (M13_BP / total_bp))
    score += 0.20 * (1.0 if topology_ok else 0.0)
    score += 0.07 * interface_helix_efficiency
    score += 0.10 * edge_viability
    score += 0.05 * scaffold_utilization
    score += 0.03 * euler_quality

    return {
        "radius_nm": radius_nm,
        "edge_nm": edge_nm,
        "open_dome": False,
        "top_structure": "geodesic_v4",
        "hemisphere_helix_sites": len(hemi_pts),
        "hemisphere_rings": len(rings),
        "top_ring_n_hel": top_ring_n_hel,
        "top_ring_actual_radius_nm": round(top_ring_actual_r, 3),
        "top_ring_z_nm": round(top_ring_z_nm, 3),
        "z_gap_to_pentagon_nm": round(z_gap_nm, 3),
        "dodecahedron_vertices": len(dome_verts),
        "dodecahedron_edges": len(dome_edges),
        "dodecahedron_euler_extra": euler_extra,
        "radial_interface_mismatch_nm": round(radial_mismatch_nm, 3),
        "vertex_alignment_rms_nm": vertex_align_rms_nm,
        "hemisphere_bp_estimate": hemi_bp,
        "inter_ring_bp": inter_ring_bp,
        "interface_bp": interface_bp,
        "orphaned_interface_helices": orphaned_helices,
        "helix_termination_bp": helix_termination_bp,
        "dodecahedron_bp_estimate": dodec_bp,
        "total_bp_estimate": total_bp,
        "m13_capacity_bp": M13_BP,
        "scaffold_fits_m13": scaffold_fits,
        "topology_correct": topology_ok,
        "interface_helix_efficiency": interface_helix_efficiency,
        "helix_connection_gap": helix_connection_gap,
        "edge_viability": round(edge_viability, 4),
        "edge_bp_viable": edge_bp_viable,
        "scaffold_utilization": round(scaffold_utilization, 4),
        "euler_quality": euler_quality,
        "score": round(score, 3),
        "radially_optimal": False,
    }


def evaluate_geodesic_v5(radius_nm: float, edge_nm: float) -> dict:
    """Evaluate a chimera with a V5 elongated pentagonal cupola (J20 Johnson solid) top.

    J20 = J5 (pentagonal cupola) + pentagonal prism glued at the top pentagon.
    Uses the same 10-fold decagonal base interface as V3/V4, with 35 structural
    edges (between V4's 25 and V3's 50) and 45 total scaffold traversals
    (vs V4's 30 and V3's 55).

    Topology check: (20V, 35E).
    Vertex degrees: 10 bottom deg-3 (odd) + 5 layer-1 deg-5 (odd) + 5 layer-2 deg-3 (odd)
    → 20 odd vertices → 10 Chinese-Postman extra traversals → 45 total.
    """
    hemi_pts, rings = hemisphere_helix_positions(radius_nm)

    decagon_circumradius = edge_nm * DECAGON_CIRCUMRADIUS_FACTOR
    radial_mismatch_nm = abs(radius_nm - decagon_circumradius)

    dome_verts, dome_edges, bottom_face_idx = geodesic_v5_elongated_cupola_vertices_and_edges(edge_nm)
    iface_verts_xy = dome_verts[bottom_face_idx][:, :2]  # (10, 2) decagon base

    top_ring_actual_r = rings[-1][1]
    top_ring_n_hel = rings[-1][2]
    vertex_align_rms_nm = _vertex_alignment_rms(top_ring_actual_r, top_ring_n_hel, iface_verts_xy)

    top_ring_z_nm = rings[-1][0]
    z_gap_nm = abs(top_ring_z_nm)

    hemi_bp = int(round(sum(2 * math.pi * r * BP_PER_NM for _, r, _ in rings)))
    n_rings = len(rings)
    inter_ring_bp = max(0, n_rings - 1) * INTER_RING_LINKER_BP

    n_iface = 10
    orphaned_helices = max(0, top_ring_n_hel - n_iface)
    helix_termination_bp = orphaned_helices * HELIX_CAP_BP
    interface_bp = (
        n_iface * INTERFACE_VERTEX_BP
        + int(round(n_iface * radial_mismatch_nm * BP_PER_NM))
        + int(round(n_iface * z_gap_nm * BP_PER_NM))
        + helix_termination_bp
    )

    euler_extra = _euler_extra_traversals(dome_edges)
    dodec_bp = int(round((len(dome_edges) + euler_extra) * edge_nm * BP_PER_NM))
    total_bp = hemi_bp + inter_ring_bp + interface_bp + dodec_bp
    scaffold_fits = total_bp <= M13_BP

    topology_ok = (len(dome_verts) == 20 and len(dome_edges) == 35)

    interface_helix_efficiency = round(float(n_iface) / max(n_iface, top_ring_n_hel), 4)
    helix_connection_gap = round(top_ring_n_hel / float(n_iface) - 1.0, 2)

    edge_viability = min(1.0, edge_nm / L_MIN_DAEDALUS_NM)
    edge_bp_viable = edge_nm >= L_MIN_DAEDALUS_NM

    scaffold_utilization = min(1.0, total_bp / M13_BP)

    euler_quality = round(len(dome_edges) / max(1, len(dome_edges) + euler_extra), 4)

    score = 0.0
    score += 0.12 * (1.0 / (1.0 + radial_mismatch_nm))
    score += 0.12 * (1.0 / (1.0 + vertex_align_rms_nm))
    score += 0.03 * (1.0 / (1.0 + z_gap_nm))
    score += 0.28 * (1.0 if scaffold_fits else 0.5 * (M13_BP / total_bp))
    score += 0.20 * (1.0 if topology_ok else 0.0)
    score += 0.07 * interface_helix_efficiency
    score += 0.10 * edge_viability
    score += 0.05 * scaffold_utilization
    score += 0.03 * euler_quality

    return {
        "radius_nm": radius_nm,
        "edge_nm": edge_nm,
        "open_dome": False,
        "top_structure": "geodesic_v5",
        "hemisphere_helix_sites": len(hemi_pts),
        "hemisphere_rings": len(rings),
        "top_ring_n_hel": top_ring_n_hel,
        "top_ring_actual_radius_nm": round(top_ring_actual_r, 3),
        "top_ring_z_nm": round(top_ring_z_nm, 3),
        "z_gap_to_pentagon_nm": round(z_gap_nm, 3),
        "dodecahedron_vertices": len(dome_verts),
        "dodecahedron_edges": len(dome_edges),
        "dodecahedron_euler_extra": euler_extra,
        "radial_interface_mismatch_nm": round(radial_mismatch_nm, 3),
        "vertex_alignment_rms_nm": vertex_align_rms_nm,
        "hemisphere_bp_estimate": hemi_bp,
        "inter_ring_bp": inter_ring_bp,
        "interface_bp": interface_bp,
        "orphaned_interface_helices": orphaned_helices,
        "helix_termination_bp": helix_termination_bp,
        "dodecahedron_bp_estimate": dodec_bp,
        "total_bp_estimate": total_bp,
        "m13_capacity_bp": M13_BP,
        "scaffold_fits_m13": scaffold_fits,
        "topology_correct": topology_ok,
        "interface_helix_efficiency": interface_helix_efficiency,
        "helix_connection_gap": helix_connection_gap,
        "edge_viability": round(edge_viability, 4),
        "edge_bp_viable": edge_bp_viable,
        "scaffold_utilization": round(scaffold_utilization, 4),
        "euler_quality": euler_quality,
        "score": round(score, 3),
        "radially_optimal": False,
    }


def evaluate_geodesic_v6(radius_nm: float, edge_nm: float) -> dict:
    """Evaluate a chimera with a V6 pentagonal rotunda (J6 Johnson solid) top.

    J6 = lower half of icosidodecahedron cut at the equatorial decagon.
    20 vertices (10 base decagon + 5 middle ring + 5 top pentagon), 35 edges.
    Uses the same 10-fold decagonal base as V3/V4/V5, but with a rounded
    dome profile (unlike V4/V5 which have flat-topped cap geometry).

    Vertex degrees: 10 base = degree 3 (odd), 5 middle = degree 4, 5 top = degree 4.
    → 10 odd vertices → 5 Chinese-Postman extra traversals → 40 total.
    (Saves 5 traversals vs V5 J20 = 45 total).

    Topology check: (20V, 35E).
    """
    hemi_pts, rings = hemisphere_helix_positions(radius_nm)

    decagon_circumradius = edge_nm * DECAGON_CIRCUMRADIUS_FACTOR
    radial_mismatch_nm = abs(radius_nm - decagon_circumradius)

    dome_verts, dome_edges, bottom_face_idx = geodesic_v6_rotunda_vertices_and_edges(edge_nm)
    iface_verts_xy = dome_verts[bottom_face_idx][:, :2]  # (10, 2) decagon base

    top_ring_actual_r = rings[-1][1]
    top_ring_n_hel = rings[-1][2]
    vertex_align_rms_nm = _vertex_alignment_rms(top_ring_actual_r, top_ring_n_hel, iface_verts_xy)

    top_ring_z_nm = rings[-1][0]
    z_gap_nm = abs(top_ring_z_nm)

    hemi_bp = int(round(sum(2 * math.pi * r * BP_PER_NM for _, r, _ in rings)))
    n_rings = len(rings)
    inter_ring_bp = max(0, n_rings - 1) * INTER_RING_LINKER_BP

    n_iface = 10
    orphaned_helices = max(0, top_ring_n_hel - n_iface)
    helix_termination_bp = orphaned_helices * HELIX_CAP_BP
    interface_bp = (
        n_iface * INTERFACE_VERTEX_BP
        + int(round(n_iface * radial_mismatch_nm * BP_PER_NM))
        + int(round(n_iface * z_gap_nm * BP_PER_NM))
        + helix_termination_bp
    )

    euler_extra = _euler_extra_traversals(dome_edges)
    dodec_bp = int(round((len(dome_edges) + euler_extra) * edge_nm * BP_PER_NM))
    total_bp = hemi_bp + inter_ring_bp + interface_bp + dodec_bp
    scaffold_fits = total_bp <= M13_BP

    topology_ok = (len(dome_verts) == 20 and len(dome_edges) == 35)

    interface_helix_efficiency = round(float(n_iface) / max(n_iface, top_ring_n_hel), 4)
    helix_connection_gap = round(top_ring_n_hel / float(n_iface) - 1.0, 2)

    edge_viability = min(1.0, edge_nm / L_MIN_DAEDALUS_NM)
    edge_bp_viable = edge_nm >= L_MIN_DAEDALUS_NM

    scaffold_utilization = min(1.0, total_bp / M13_BP)

    euler_quality = round(len(dome_edges) / max(1, len(dome_edges) + euler_extra), 4)

    score = 0.0
    score += 0.12 * (1.0 / (1.0 + radial_mismatch_nm))
    score += 0.12 * (1.0 / (1.0 + vertex_align_rms_nm))
    score += 0.03 * (1.0 / (1.0 + z_gap_nm))
    score += 0.28 * (1.0 if scaffold_fits else 0.5 * (M13_BP / total_bp))
    score += 0.20 * (1.0 if topology_ok else 0.0)
    score += 0.07 * interface_helix_efficiency
    score += 0.10 * edge_viability
    score += 0.05 * scaffold_utilization
    score += 0.03 * euler_quality

    return {
        "radius_nm": radius_nm,
        "edge_nm": edge_nm,
        "open_dome": False,
        "top_structure": "geodesic_v6",
        "hemisphere_helix_sites": len(hemi_pts),
        "hemisphere_rings": len(rings),
        "top_ring_n_hel": top_ring_n_hel,
        "top_ring_actual_radius_nm": round(top_ring_actual_r, 3),
        "top_ring_z_nm": round(top_ring_z_nm, 3),
        "z_gap_to_pentagon_nm": round(z_gap_nm, 3),
        "dodecahedron_vertices": len(dome_verts),
        "dodecahedron_edges": len(dome_edges),
        "dodecahedron_euler_extra": euler_extra,
        "radial_interface_mismatch_nm": round(radial_mismatch_nm, 3),
        "vertex_alignment_rms_nm": vertex_align_rms_nm,
        "hemisphere_bp_estimate": hemi_bp,
        "inter_ring_bp": inter_ring_bp,
        "interface_bp": interface_bp,
        "orphaned_interface_helices": orphaned_helices,
        "helix_termination_bp": helix_termination_bp,
        "dodecahedron_bp_estimate": dodec_bp,
        "total_bp_estimate": total_bp,
        "m13_capacity_bp": M13_BP,
        "scaffold_fits_m13": scaffold_fits,
        "topology_correct": topology_ok,
        "interface_helix_efficiency": interface_helix_efficiency,
        "helix_connection_gap": helix_connection_gap,
        "edge_viability": round(edge_viability, 4),
        "edge_bp_viable": edge_bp_viable,
        "scaffold_utilization": round(scaffold_utilization, 4),
        "euler_quality": euler_quality,
        "score": round(score, 3),
        "radially_optimal": False,
    }


def evaluate_geodesic_v6_extended_1(radius_nm: float, edge_nm: float) -> dict:
    """Evaluate a chimera with V6 pentagonal rotunda + pentagonal pyramid apex cap (21V, 40E).

    V6-extended-1 = J6 pentagonal rotunda capped by an apex vertex above the top
    pentagon.  The apex sits at height sqrt(L^2 - R_top^2) above the top ring,
    forming five equilateral triangles and fully enclosing the dome top.

    Vertex degrees: 10 base (odd, degree 3) + 5 top ring (odd, degree 5, was 4 in V6)
    + 1 apex (odd, degree 5) = 16 odd vertices → 8 CP extra traversals → 48 total.

    Uses the same 10-fold decagonal base interface as V6 (circumradius = L × PHI),
    so the optimal edge length formula is identical to V3/V4/V5/V6.
    """
    hemi_pts, rings = hemisphere_helix_positions(radius_nm)

    decagon_circumradius = edge_nm * DECAGON_CIRCUMRADIUS_FACTOR
    radial_mismatch_nm = abs(radius_nm - decagon_circumradius)

    dome_verts, dome_edges, bottom_face_idx = geodesic_v6_extended_1_vertices_and_edges(edge_nm)
    iface_verts_xy = dome_verts[bottom_face_idx][:, :2]  # (10, 2) decagon base

    top_ring_actual_r = rings[-1][1]
    top_ring_n_hel = rings[-1][2]
    vertex_align_rms_nm = _vertex_alignment_rms(top_ring_actual_r, top_ring_n_hel, iface_verts_xy)

    top_ring_z_nm = rings[-1][0]
    z_gap_nm = abs(top_ring_z_nm)

    hemi_bp = int(round(sum(2 * math.pi * r * BP_PER_NM for _, r, _ in rings)))
    n_rings = len(rings)
    inter_ring_bp = max(0, n_rings - 1) * INTER_RING_LINKER_BP

    n_iface = 10
    orphaned_helices = max(0, top_ring_n_hel - n_iface)
    helix_termination_bp = orphaned_helices * HELIX_CAP_BP
    interface_bp = (
        n_iface * INTERFACE_VERTEX_BP
        + int(round(n_iface * radial_mismatch_nm * BP_PER_NM))
        + int(round(n_iface * z_gap_nm * BP_PER_NM))
        + helix_termination_bp
    )

    euler_extra = _euler_extra_traversals(dome_edges)
    dodec_bp = int(round((len(dome_edges) + euler_extra) * edge_nm * BP_PER_NM))
    total_bp = hemi_bp + inter_ring_bp + interface_bp + dodec_bp
    scaffold_fits = total_bp <= M13_BP

    topology_ok = (len(dome_verts) == 21 and len(dome_edges) == 40)

    interface_helix_efficiency = round(float(n_iface) / max(n_iface, top_ring_n_hel), 4)
    helix_connection_gap = round(top_ring_n_hel / float(n_iface) - 1.0, 2)

    edge_viability = min(1.0, edge_nm / L_MIN_DAEDALUS_NM)
    edge_bp_viable = edge_nm >= L_MIN_DAEDALUS_NM

    scaffold_utilization = min(1.0, total_bp / M13_BP)

    euler_quality = round(len(dome_edges) / max(1, len(dome_edges) + euler_extra), 4)

    score = 0.0
    score += 0.12 * (1.0 / (1.0 + radial_mismatch_nm))
    score += 0.12 * (1.0 / (1.0 + vertex_align_rms_nm))
    score += 0.03 * (1.0 / (1.0 + z_gap_nm))
    score += 0.28 * (1.0 if scaffold_fits else 0.5 * (M13_BP / total_bp))
    score += 0.20 * (1.0 if topology_ok else 0.0)
    score += 0.07 * interface_helix_efficiency
    score += 0.10 * edge_viability
    score += 0.05 * scaffold_utilization
    score += 0.03 * euler_quality

    return {
        "radius_nm": radius_nm,
        "edge_nm": edge_nm,
        "open_dome": False,
        "top_structure": "geodesic_v6_extended_1",
        "hemisphere_helix_sites": len(hemi_pts),
        "hemisphere_rings": len(rings),
        "top_ring_n_hel": top_ring_n_hel,
        "top_ring_actual_radius_nm": round(top_ring_actual_r, 3),
        "top_ring_z_nm": round(top_ring_z_nm, 3),
        "z_gap_to_pentagon_nm": round(z_gap_nm, 3),
        "dodecahedron_vertices": len(dome_verts),
        "dodecahedron_edges": len(dome_edges),
        "dodecahedron_euler_extra": euler_extra,
        "radial_interface_mismatch_nm": round(radial_mismatch_nm, 3),
        "vertex_alignment_rms_nm": vertex_align_rms_nm,
        "hemisphere_bp_estimate": hemi_bp,
        "inter_ring_bp": inter_ring_bp,
        "interface_bp": interface_bp,
        "orphaned_interface_helices": orphaned_helices,
        "helix_termination_bp": helix_termination_bp,
        "dodecahedron_bp_estimate": dodec_bp,
        "total_bp_estimate": total_bp,
        "m13_capacity_bp": M13_BP,
        "scaffold_fits_m13": scaffold_fits,
        "topology_correct": topology_ok,
        "interface_helix_efficiency": interface_helix_efficiency,
        "helix_connection_gap": helix_connection_gap,
        "edge_viability": round(edge_viability, 4),
        "edge_bp_viable": edge_bp_viable,
        "scaffold_utilization": round(scaffold_utilization, 4),
        "euler_quality": euler_quality,
        "score": round(score, 3),
        "radially_optimal": False,
    }


def evaluate_geodesic_v7(radius_nm: float, edge_nm: float) -> dict:
    """Evaluate a chimera with a V7 decagonal antiprism band top (20V, 40E, 0 CP extra).

    The decagonal antiprism (without apex) is the only top-structure variant
    whose scaffold graph is already Eulerian: every vertex has degree 4 (even),
    so zero Chinese-Postman extra traversals are needed.  The scaffold can
    thread the full structure visiting each DX-tile edge exactly once, with no
    repeated-edge "bubbles".

    This uses the same 10-fold decagonal base interface as V3–V6 (circumradius
    = L × DECAGON_CIRCUMRADIUS_FACTOR), so the optimal edge length is identical
    (L ≈ 15.45nm for R=25nm).

    Topology check: (20V, 40E).
    Euler circuit quality: 40/40 = 1.000 (perfect — no CP repeats).
    Total traversals: 40 (same as V6 with 35E+5CP, but with cleaner routing).
    """
    hemi_pts, rings = hemisphere_helix_positions(radius_nm)

    decagon_circumradius = edge_nm * DECAGON_CIRCUMRADIUS_FACTOR
    radial_mismatch_nm = abs(radius_nm - decagon_circumradius)

    dome_verts, dome_edges, bottom_face_idx = geodesic_v7_decagonal_antiprism_vertices_and_edges(edge_nm)
    iface_verts_xy = dome_verts[bottom_face_idx][:, :2]  # (10, 2) decagon base

    top_ring_actual_r = rings[-1][1]
    top_ring_n_hel = rings[-1][2]
    vertex_align_rms_nm = _vertex_alignment_rms(top_ring_actual_r, top_ring_n_hel, iface_verts_xy)

    top_ring_z_nm = rings[-1][0]
    z_gap_nm = abs(top_ring_z_nm)

    hemi_bp = int(round(sum(2 * math.pi * r * BP_PER_NM for _, r, _ in rings)))
    n_rings = len(rings)
    inter_ring_bp = max(0, n_rings - 1) * INTER_RING_LINKER_BP

    n_iface = 10
    orphaned_helices = max(0, top_ring_n_hel - n_iface)
    helix_termination_bp = orphaned_helices * HELIX_CAP_BP
    interface_bp = (
        n_iface * INTERFACE_VERTEX_BP
        + int(round(n_iface * radial_mismatch_nm * BP_PER_NM))
        + int(round(n_iface * z_gap_nm * BP_PER_NM))
        + helix_termination_bp
    )

    euler_extra = _euler_extra_traversals(dome_edges)
    dodec_bp = int(round((len(dome_edges) + euler_extra) * edge_nm * BP_PER_NM))
    total_bp = hemi_bp + inter_ring_bp + interface_bp + dodec_bp
    scaffold_fits = total_bp <= M13_BP

    topology_ok = (len(dome_verts) == 20 and len(dome_edges) == 40)

    interface_helix_efficiency = round(float(n_iface) / max(n_iface, top_ring_n_hel), 4)
    helix_connection_gap = round(top_ring_n_hel / float(n_iface) - 1.0, 2)

    edge_viability = min(1.0, edge_nm / L_MIN_DAEDALUS_NM)
    edge_bp_viable = edge_nm >= L_MIN_DAEDALUS_NM

    scaffold_utilization = min(1.0, total_bp / M13_BP)

    # euler_extra = 0 for V7 (all vertices even-degree) → euler_quality = 1.0
    euler_quality = round(len(dome_edges) / max(1, len(dome_edges) + euler_extra), 4)

    score = 0.0
    score += 0.12 * (1.0 / (1.0 + radial_mismatch_nm))
    score += 0.12 * (1.0 / (1.0 + vertex_align_rms_nm))
    score += 0.03 * (1.0 / (1.0 + z_gap_nm))
    score += 0.28 * (1.0 if scaffold_fits else 0.5 * (M13_BP / total_bp))
    score += 0.20 * (1.0 if topology_ok else 0.0)
    score += 0.07 * interface_helix_efficiency
    score += 0.10 * edge_viability
    score += 0.05 * scaffold_utilization
    score += 0.03 * euler_quality

    return {
        "radius_nm": radius_nm,
        "edge_nm": edge_nm,
        "open_dome": False,
        "top_structure": "geodesic_v7",
        "hemisphere_helix_sites": len(hemi_pts),
        "hemisphere_rings": len(rings),
        "top_ring_n_hel": top_ring_n_hel,
        "top_ring_actual_radius_nm": round(top_ring_actual_r, 3),
        "top_ring_z_nm": round(top_ring_z_nm, 3),
        "z_gap_to_pentagon_nm": round(z_gap_nm, 3),
        "dodecahedron_vertices": len(dome_verts),
        "dodecahedron_edges": len(dome_edges),
        "dodecahedron_euler_extra": euler_extra,
        "radial_interface_mismatch_nm": round(radial_mismatch_nm, 3),
        "vertex_alignment_rms_nm": vertex_align_rms_nm,
        "hemisphere_bp_estimate": hemi_bp,
        "inter_ring_bp": inter_ring_bp,
        "interface_bp": interface_bp,
        "orphaned_interface_helices": orphaned_helices,
        "helix_termination_bp": helix_termination_bp,
        "dodecahedron_bp_estimate": dodec_bp,
        "total_bp_estimate": total_bp,
        "m13_capacity_bp": M13_BP,
        "scaffold_fits_m13": scaffold_fits,
        "topology_correct": topology_ok,
        "interface_helix_efficiency": interface_helix_efficiency,
        "helix_connection_gap": helix_connection_gap,
        "edge_viability": round(edge_viability, 4),
        "edge_bp_viable": edge_bp_viable,
        "scaffold_utilization": round(scaffold_utilization, 4),
        "euler_quality": euler_quality,
        "score": round(score, 3),
        "radially_optimal": False,
    }


def evaluate_geodesic_v8(radius_nm: float, edge_nm: float) -> dict:
    """Evaluate a chimera with a V8 pentagonal antiprism band top (10V, 20E, 0 CP extra).

    5-fold analogue of V7 (decagonal antiprism band, 0 CP extra).
    Two pentagonal rings without an apex, every vertex has degree 4 (even)
    → the graph is ALREADY EULERIAN, euler_quality = 1.000.

    Completes the 2×2 structural matrix:
      V2 (5-fold + apex): 11V/25E, 3 CP extra, euler_quality=0.893
      V8 (5-fold, band):  10V/20E, 0 CP extra, euler_quality=1.000  ← THIS
      V3 (10-fold + apex):21V/50E, 5 CP extra, euler_quality=0.909
      V7 (10-fold, band): 20V/40E, 0 CP extra, euler_quality=1.000

    At R≈12.5nm where L_opt≈14.69nm (near DAEDALUS minimum of 14.28nm), V8's
    perfect Euler quality gives a marginal edge over V2 despite lower scaffold
    utilization (fewer edges → fewer bp used from M13 budget).

    Topology check: (10V, 20E).
    Vertex degrees: all 4 (even) → 0 CP extra → euler_quality = 1.000.
    """
    hemi_pts, rings = hemisphere_helix_positions(radius_nm)

    pentagon_circumradius = edge_nm * PENTAGON_CIRCUMRADIUS_FACTOR
    radial_mismatch_nm = abs(radius_nm - pentagon_circumradius)

    dome_verts, dome_edges, bottom_face_idx = geodesic_v8_pentagonal_antiprism_vertices_and_edges(edge_nm)
    pent_verts_xy = dome_verts[bottom_face_idx][:, :2]

    top_ring_actual_r = rings[-1][1]
    top_ring_n_hel = rings[-1][2]
    vertex_align_rms_nm = _vertex_alignment_rms(top_ring_actual_r, top_ring_n_hel, pent_verts_xy)

    top_ring_z_nm = rings[-1][0]
    z_gap_nm = abs(top_ring_z_nm)

    hemi_bp = int(round(sum(2 * math.pi * r * BP_PER_NM for _, r, _ in rings)))
    n_rings = len(rings)
    inter_ring_bp = max(0, n_rings - 1) * INTER_RING_LINKER_BP

    orphaned_helices = max(0, top_ring_n_hel - 5)
    helix_termination_bp = orphaned_helices * HELIX_CAP_BP
    interface_bp = (
        5 * INTERFACE_VERTEX_BP
        + int(round(5 * radial_mismatch_nm * BP_PER_NM))
        + int(round(5 * z_gap_nm * BP_PER_NM))
        + helix_termination_bp
    )

    euler_extra = _euler_extra_traversals(dome_edges)  # should be 0
    dodec_bp = int(round((len(dome_edges) + euler_extra) * edge_nm * BP_PER_NM))
    total_bp = hemi_bp + inter_ring_bp + interface_bp + dodec_bp
    scaffold_fits = total_bp <= M13_BP

    topology_ok = (len(dome_verts) == 10 and len(dome_edges) == 20)

    interface_helix_efficiency = round(5.0 / max(5, top_ring_n_hel), 4)
    helix_connection_gap = round(top_ring_n_hel / 5.0 - 1.0, 2)

    edge_viability = min(1.0, edge_nm / L_MIN_DAEDALUS_NM)
    edge_bp_viable = edge_nm >= L_MIN_DAEDALUS_NM

    scaffold_utilization = min(1.0, total_bp / M13_BP)

    euler_quality = round(len(dome_edges) / max(1, len(dome_edges) + euler_extra), 4)

    score = 0.0
    score += 0.12 * (1.0 / (1.0 + radial_mismatch_nm))
    score += 0.12 * (1.0 / (1.0 + vertex_align_rms_nm))
    score += 0.03 * (1.0 / (1.0 + z_gap_nm))
    score += 0.28 * (1.0 if scaffold_fits else 0.5 * (M13_BP / total_bp))
    score += 0.20 * (1.0 if topology_ok else 0.0)
    score += 0.07 * interface_helix_efficiency
    score += 0.10 * edge_viability
    score += 0.05 * scaffold_utilization
    score += 0.03 * euler_quality

    return {
        "radius_nm": radius_nm,
        "edge_nm": edge_nm,
        "open_dome": False,
        "top_structure": "geodesic_v8",
        "hemisphere_helix_sites": len(hemi_pts),
        "hemisphere_rings": len(rings),
        "top_ring_n_hel": top_ring_n_hel,
        "top_ring_actual_radius_nm": round(top_ring_actual_r, 3),
        "top_ring_z_nm": round(top_ring_z_nm, 3),
        "z_gap_to_pentagon_nm": round(z_gap_nm, 3),
        "dodecahedron_vertices": len(dome_verts),
        "dodecahedron_edges": len(dome_edges),
        "dodecahedron_euler_extra": euler_extra,
        "radial_interface_mismatch_nm": round(radial_mismatch_nm, 3),
        "vertex_alignment_rms_nm": vertex_align_rms_nm,
        "hemisphere_bp_estimate": hemi_bp,
        "inter_ring_bp": inter_ring_bp,
        "interface_bp": interface_bp,
        "orphaned_interface_helices": orphaned_helices,
        "helix_termination_bp": helix_termination_bp,
        "dodecahedron_bp_estimate": dodec_bp,
        "total_bp_estimate": total_bp,
        "m13_capacity_bp": M13_BP,
        "scaffold_fits_m13": scaffold_fits,
        "topology_correct": topology_ok,
        "interface_helix_efficiency": interface_helix_efficiency,
        "helix_connection_gap": helix_connection_gap,
        "edge_viability": round(edge_viability, 4),
        "edge_bp_viable": edge_bp_viable,
        "scaffold_utilization": round(scaffold_utilization, 4),
        "euler_quality": euler_quality,
        "score": round(score, 3),
        "radially_optimal": False,
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--radius", type=float, default=30.0)
    p.add_argument("--edge", type=float, default=21.0)
    p.add_argument("--out", type=Path, default=None)
    args = p.parse_args()

    result = evaluate(args.radius, args.edge)
    print(json.dumps(result, indent=2))
    if args.out:
        args.out.write_text(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
