"""Convert chimera Eulerian scaffold circuit → cadnano JSON skeleton + populated scaf arrays."""

import argparse
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "experiments" / "chimera_v0"))

from scaffold_route import (
    BP_PER_NM,
    INTER_RING_LINKER_BP,
    INTERFACE_VERTEX_BP,
    build_combined_graph,
    hierholzer,
    make_eulerian,
)
from geom_v0 import hemisphere_helix_positions

# Cadnano JSON conventions
EMPTY = [-1, -1, -1, -1]
HELIX_ARRAY_LEN = 64  # bp per vstrand array (icosphere helices ~34 bp; padding for safety)


def _helix_bp_count(arc_nm: float) -> int:
    return max(2, int(round(arc_nm * BP_PER_NM)))


def assign_helix_numbering(radius_nm: float = 20.0, freq: int = 2):
    """Map graph edges → cadnano helix integers.

    Returns:
        helix_id_by_edge: {(u_tag, v_tag) -> helix_int}
        helix_meta: {helix_int -> dict(num, row, col, length_bp, kind)}
    """
    g, dome_avg_edge, n_base, dome_v_n, dome_e_n = _build(radius_nm, freq)

    helix_id_by_edge = {}
    helix_meta = {}
    next_id = 0

    # Walk the original (un-augmented) graph to assign IDs
    for (u, v, kind, length_nm) in g.edges:
        if kind not in ("hemi_helix", "dome_edge"):
            continue
        u_tag = g.vertices[u]
        v_tag = g.vertices[v]
        key = tuple(sorted([str(u_tag), str(v_tag)]))
        if key in helix_id_by_edge:
            continue
        helix_id_by_edge[key] = next_id

        # Lattice placement: hemi helices on rows 0..N, dome on rows offset
        if kind == "hemi_helix":
            ring_k = u_tag[1]
            helix_i = u_tag[2]
            row = ring_k * 2
            col = helix_i
        else:
            # dome edge — push to higher rows for visual separation
            row = 100 + (next_id - len([k for k, m in helix_meta.items() if m["kind"] == "hemi_helix"])) // 10
            col = (next_id - len([k for k, m in helix_meta.items() if m["kind"] == "hemi_helix"])) % 10

        helix_meta[next_id] = {
            "num": next_id,
            "row": row,
            "col": col,
            "length_bp": _helix_bp_count(length_nm),
            "kind": kind,
            "u_tag": u_tag,
            "v_tag": v_tag,
        }
        next_id += 1

    return helix_id_by_edge, helix_meta, g


def _build(R, freq):
    """Build combined chimera graph. Use icosphere variant if freq>=2."""
    if freq >= 2:
        from icosphere_route import build_chimera_with_icosphere
        return build_chimera_with_icosphere(R, freq)
    g = build_combined_graph(R, edge_nm=14.28, dome_variant="open_dome")
    return g, 14.28, 5, 10, 15


def build_skeleton(radius_nm: float = 20.0, freq: int = 2) -> dict:
    """Emit empty cadnano JSON with correct vstrand count and array lengths."""
    helix_id_by_edge, helix_meta, _g = assign_helix_numbering(radius_nm, freq)

    vstrands = []
    for hnum in sorted(helix_meta.keys()):
        meta = helix_meta[hnum]
        vstrands.append({
            "num": meta["num"],
            "row": meta["row"],
            "col": meta["col"],
            "scaf": [list(EMPTY) for _ in range(HELIX_ARRAY_LEN)],
            "stap": [list(EMPTY) for _ in range(HELIX_ARRAY_LEN)],
            "loop": [0] * HELIX_ARRAY_LEN,
            "skip": [0] * HELIX_ARRAY_LEN,
            "scafLoop": [],
            "stapLoop": [],
            "stap_colors": [],
            "scaf_colors": [],
        })

    return {
        "name": f"chimera_v14_freq{freq}_R{int(radius_nm)}_skeleton",
        "vstrands": vstrands,
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--radius", type=float, default=20.0)
    p.add_argument("--freq", type=int, default=2)
    p.add_argument("--out", type=Path,
                   default=ROOT / "experiments" / "chimera_v0" / "iterations" / "scaffold_v14_R20_skeleton.json")
    args = p.parse_args()

    args.out.parent.mkdir(parents=True, exist_ok=True)
    design = build_skeleton(args.radius, args.freq)
    args.out.write_text(json.dumps(design, indent=1))

    n_hemi = sum(1 for v in design["vstrands"] if v["row"] < 100)
    n_dome = len(design["vstrands"]) - n_hemi
    print(f"Wrote: {args.out}")
    print(f"  Total vstrands: {len(design['vstrands'])}")
    print(f"  Hemisphere helices: {n_hemi}")
    print(f"  Dome helices: {n_dome}")
    print(f"  Array length per vstrand: {HELIX_ARRAY_LEN} bp")


if __name__ == "__main__":
    main()
