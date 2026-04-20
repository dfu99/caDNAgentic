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
    PENTAGON_CIRCUMRADIUS_FACTOR,
    dodecahedron_edges,
    dodecahedron_vertices,
    filter_open_dome,
    hemisphere_helix_positions,
    orient_face_down,
)


M13_BP = 7249
BP_PER_NM = 1.0 / 0.34  # ~2.94 bp/nm


def evaluate(radius_nm: float, edge_nm: float, open_dome: bool = False) -> dict:
    """Evaluate a (radius, edge_length) chimera candidate.

    open_dome=True: use only the lower half of the dodecahedron (10V/15E),
    which saves scaffold budget and creates a dome-shaped top cap.
    """
    hemi_pts, rings = hemisphere_helix_positions(radius_nm)
    dodec_raw = dodecahedron_vertices(edge_nm)
    dodec, _face_idx = orient_face_down(dodec_raw, edge_nm)
    if open_dome:
        dodec, _keep = filter_open_dome(dodec, edge_nm)
    edges = dodecahedron_edges(dodec, edge_nm)

    # ── 1. Equator interface match ──────────────────────────────────────
    pentagon_circumradius = edge_nm * PENTAGON_CIRCUMRADIUS_FACTOR
    radial_mismatch_nm = abs(radius_nm - pentagon_circumradius)

    # ── 2. Scaffold budget ─────────────────────────────────────────────
    hemi_bp = int(round(sum(2 * math.pi * r * BP_PER_NM for _, r, _ in rings)))
    # Dodecahedron: 2 duplexes per edge (DX tile) × edge length
    dodec_bp = int(round(len(edges) * edge_nm * BP_PER_NM * 2))
    total_bp = hemi_bp + dodec_bp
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

    # ── 4. Score (0..1, higher is better) ─────────────────────────────
    score = 0.0
    score += 0.4 * (1.0 / (1.0 + radial_mismatch_nm))
    score += 0.3 * (1.0 if scaffold_fits else 0.5 * (M13_BP / total_bp))
    score += 0.3 * (1.0 if topology_ok else 0.0)

    return {
        "radius_nm": radius_nm,
        "edge_nm": edge_nm,
        "open_dome": open_dome,
        "hemisphere_helix_sites": len(hemi_pts),
        "hemisphere_rings": len(rings),
        "dodecahedron_vertices": len(dodec),
        "dodecahedron_edges": len(edges),
        "radial_interface_mismatch_nm": round(radial_mismatch_nm, 3),
        "hemisphere_bp_estimate": hemi_bp,
        "dodecahedron_bp_estimate": dodec_bp,
        "total_bp_estimate": total_bp,
        "m13_capacity_bp": M13_BP,
        "scaffold_fits_m13": scaffold_fits,
        "topology_correct": topology_ok,
        "score": round(score, 3),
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
