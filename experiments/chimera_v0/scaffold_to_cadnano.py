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


def populate_from_eulerian(radius_nm: float = 20.0, freq: int = 2) -> dict:
    """Populate the skeleton's scaf arrays by walking the Eulerian circuit.

    Each helix in helix_meta gets a contiguous run of populated scaf entries
    of length helix_meta['length_bp'], starting at HELIX_OFFSET. Within a helix,
    bases form a linear 5'→3' strand. Crossovers between helices (encoded by
    the Eulerian circuit's transitions) are written as 3'-of-prev → 5'-of-next
    pointers; these stitch separate helix strands into one scaffold path.
    """
    HELIX_OFFSET = 1  # cadnano convention: don't use offset 0

    helix_id_by_edge, helix_meta, g = assign_helix_numbering(radius_nm, freq)
    aug, _ = make_eulerian(g)
    circuit = hierholzer(aug)

    # Build skeleton (vstrands)
    skeleton = build_skeleton(radius_nm, freq)
    by_num = {v["num"]: v for v in skeleton["vstrands"]}

    # Pass 1: for each helix, fill its internal linear scaffold segment.
    for hnum, meta in helix_meta.items():
        n = meta["length_bp"]
        if n < 2:
            continue
        v = by_num[hnum]
        is_even = (hnum % 2 == 0)
        for k in range(n):
            i = HELIX_OFFSET + k
            if is_even:
                # 5' is i-1, 3' is i+1
                prev_idx = i - 1 if k > 0 else -1
                next_idx = i + 1 if k < n - 1 else -1
                prev_h = hnum if k > 0 else -1
                next_h = hnum if k < n - 1 else -1
            else:
                # Odd: reversed direction
                prev_idx = i + 1 if k > 0 else -1
                next_idx = i - 1 if k < n - 1 else -1
                prev_h = hnum if k > 0 else -1
                next_h = hnum if k < n - 1 else -1
            v["scaf"][i] = [prev_h, prev_idx, next_h, next_idx]

    # Pass 2: stitch crossovers. Walk circuit step-by-step; between any two
    # helix-edges, link the 3' of the previous helix's terminal base to the
    # 5' of the next helix's first base.
    helix_endpoints = {}  # hnum -> ("first_idx", "last_idx") respecting parity
    for hnum, meta in helix_meta.items():
        n = meta["length_bp"]
        if n < 2:
            continue
        is_even = (hnum % 2 == 0)
        first_i = HELIX_OFFSET if is_even else HELIX_OFFSET + n - 1
        last_i = HELIX_OFFSET + n - 1 if is_even else HELIX_OFFSET
        helix_endpoints[hnum] = (first_i, last_i)

    # Map each graph-edge to its helix int (only for hemi_helix / dome_edge)
    edge_to_hnum = {}
    for (u, v, kind, length) in g.edges:
        if kind not in ("hemi_helix", "dome_edge"):
            continue
        u_tag = g.vertices[u]
        v_tag = g.vertices[v]
        key = tuple(sorted([str(u_tag), str(v_tag)]))
        if key in helix_id_by_edge:
            edge_to_hnum[frozenset((u, v))] = helix_id_by_edge[key]

    # Walk circuit, find helix-edges in sequence, stitch
    helix_circuit = []  # ordered helix nums actually traversed
    for s in range(len(circuit) - 1):
        u, v = circuit[s], circuit[s + 1]
        edge_key = frozenset((u, v))
        hnum = edge_to_hnum.get(edge_key)
        if hnum is not None:
            helix_circuit.append(hnum)

    # For each adjacent pair in helix_circuit, set 3' of prev-last → 5' of next-first
    # and 5' of next-first → 3' of prev-last.
    for s in range(len(helix_circuit) - 1):
        h_prev = helix_circuit[s]
        h_next = helix_circuit[s + 1]
        if h_prev == h_next:
            continue
        if h_prev not in helix_endpoints or h_next not in helix_endpoints:
            continue
        prev_first, prev_last = helix_endpoints[h_prev]
        next_first, next_last = helix_endpoints[h_next]

        v_prev = by_num[h_prev]
        v_next = by_num[h_next]
        # Set 3' pointer at prev_last → (h_next, next_first)
        if v_prev["scaf"][prev_last] != EMPTY:
            entry = v_prev["scaf"][prev_last]
            entry[2] = h_next
            entry[3] = next_first
        # Set 5' pointer at next_first ← (h_prev, prev_last)
        if v_next["scaf"][next_first] != EMPTY:
            entry = v_next["scaf"][next_first]
            entry[0] = h_prev
            entry[1] = prev_last

    skeleton["name"] = f"chimera_v14_freq{freq}_R{int(radius_nm)}_populated"
    return skeleton


def _populated_count(design):
    return sum(1 for v in design["vstrands"] for e in v["scaf"] if e != EMPTY)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--radius", type=float, default=20.0)
    p.add_argument("--freq", type=int, default=2)
    p.add_argument("--mode", choices=["skeleton", "populated"], default="populated")
    p.add_argument("--out", type=Path, default=None)
    args = p.parse_args()

    if args.out is None:
        suffix = "_skeleton" if args.mode == "skeleton" else ""
        args.out = (ROOT / "experiments" / "chimera_v0" / "iterations"
                    / f"scaffold_v14_R{int(args.radius)}{suffix}.json")
    args.out.parent.mkdir(parents=True, exist_ok=True)

    if args.mode == "skeleton":
        design = build_skeleton(args.radius, args.freq)
    else:
        design = populate_from_eulerian(args.radius, args.freq)
    args.out.write_text(json.dumps(design, indent=1))

    n_hemi = sum(1 for v in design["vstrands"] if v["row"] < 100)
    n_dome = len(design["vstrands"]) - n_hemi
    pop = _populated_count(design)
    print(f"Wrote: {args.out}")
    print(f"  Total vstrands: {len(design['vstrands'])}  (hemi={n_hemi}, dome={n_dome})")
    print(f"  Populated scaf entries: {pop}")
    print(f"  Array length per vstrand: {HELIX_ARRAY_LEN} bp")


if __name__ == "__main__":
    main()
