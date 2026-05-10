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

    # Pass 2: stitch crossovers using endpoint vertices from the graph.
    #
    # Each helix edge has two endpoint vertices in the graph (e.g. ("hemi",k,i,0)
    # and ("hemi",k,i,1)). For each helix we map each endpoint to one scaf
    # position: even-num helix → end=0 is at HELIX_OFFSET, end=1 is at OFFSET+n-1;
    # odd-num helix → reversed. Same for dome edges (use "low"/"high" vertex tag).
    #
    # When two consecutive circuit steps share a transition vertex V, V appears
    # as the endpoint of both helix-edges. We stitch the corresponding scaf
    # positions: 3' of prev's V-side → 5' of next's V-side.

    # Map each graph edge_idx to (hnum, endpoint_tag → scaf_idx)
    helix_edge_endpoints = {}  # hnum -> {endpoint_vertex_tag: scaf_idx}
    edge_to_hnum_with_endpoints = {}  # frozenset((u_idx, v_idx)) -> (hnum, u_tag, v_tag)
    for (u_idx, v_idx, kind, length) in g.edges:
        if kind not in ("hemi_helix", "dome_edge"):
            continue
        u_tag = g.vertices[u_idx]
        v_tag = g.vertices[v_idx]
        key = tuple(sorted([str(u_tag), str(v_tag)]))
        if key not in helix_id_by_edge:
            continue
        hnum = helix_id_by_edge[key]
        edge_to_hnum_with_endpoints[frozenset((u_idx, v_idx))] = (hnum, u_tag, v_tag)
        n = helix_meta[hnum]["length_bp"]
        if n < 2:
            continue
        is_even = (hnum % 2 == 0)
        # Sort endpoint tags by string repr to assign deterministically
        a, b = sorted([u_tag, v_tag], key=str)
        # The "first" (5') side gets the lower index, "last" (3') side gets higher
        if is_even:
            scaf_a = HELIX_OFFSET
            scaf_b = HELIX_OFFSET + n - 1
        else:
            scaf_a = HELIX_OFFSET + n - 1
            scaf_b = HELIX_OFFSET
        helix_edge_endpoints[hnum] = {a: scaf_a, b: scaf_b}

    # Walk circuit, find helix-edges in sequence, stitch via the shared vertex
    for s in range(len(circuit) - 1):
        u_idx, v_idx = circuit[s], circuit[s + 1]
        edge_key = frozenset((u_idx, v_idx))
        if edge_key not in edge_to_hnum_with_endpoints:
            continue
        # Look ahead for the next helix-edge in the circuit
        for s_next in range(s + 1, len(circuit) - 1):
            u2, v2 = circuit[s_next], circuit[s_next + 1]
            next_key = frozenset((u2, v2))
            if next_key not in edge_to_hnum_with_endpoints:
                continue
            # Find shared vertex
            shared = {u_idx, v_idx} & {u2, v2}
            if not shared:
                break  # circuit moved away; no stitch
            shared_v = next(iter(shared))
            shared_tag = g.vertices[shared_v]

            h_prev, _, _ = edge_to_hnum_with_endpoints[edge_key]
            h_next, _, _ = edge_to_hnum_with_endpoints[next_key]
            if h_prev == h_next:
                break
            ep_prev = helix_edge_endpoints.get(h_prev, {})
            ep_next = helix_edge_endpoints.get(h_next, {})
            if shared_tag not in ep_prev or shared_tag not in ep_next:
                break
            prev_idx = ep_prev[shared_tag]
            next_idx = ep_next[shared_tag]

            v_prev = by_num[h_prev]
            v_next = by_num[h_next]
            if v_prev["scaf"][prev_idx] != EMPTY:
                v_prev["scaf"][prev_idx][2] = h_next
                v_prev["scaf"][prev_idx][3] = next_idx
            if v_next["scaf"][next_idx] != EMPTY:
                v_next["scaf"][next_idx][0] = h_prev
                v_next["scaf"][next_idx][1] = prev_idx
            break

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
