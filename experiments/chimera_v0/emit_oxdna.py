"""Custom .oxdna + .top emitter for the chimera (bypasses tacoxDNA lattice assumptions)."""

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "experiments" / "chimera_v0"))

from icosphere_route import _icosphere
from geom_v0 import hemisphere_helix_positions
from scaffold_to_cadnano import assign_helix_numbering

EMPTY = [-1, -1, -1, -1]
NM_TO_OXDNA = 1.0 / 0.8518   # 1 oxDNA length unit = 0.8518 nm


def _hemi_helix_position(ring_k: int, helix_i: int, end: int, radius_nm: float):
    """3D position of one endpoint of a hemisphere helix."""
    _, rings = hemisphere_helix_positions(radius_nm)
    z, r, n_hel = rings[ring_k]
    theta = 2 * math.pi * helix_i / max(1, n_hel)
    arc_per_helix = 2 * math.pi * r / max(1, n_hel)
    # Position the two endpoints slightly offset along the ring direction
    base = np.array([r * math.cos(theta), r * math.sin(theta), z])
    if end == 1:
        # Shift along the tangent direction
        tangent = np.array([-math.sin(theta), math.cos(theta), 0.0])
        base = base + tangent * arc_per_helix * 0.9
    return base


def emit_oxdna_files(stapled_json: Path, radius_nm: float, freq: int,
                     out_oxdna: Path, out_top: Path):
    """Emit nucleotide-by-nucleotide .oxdna + .top from stapled cadnano JSON.

    Each populated scaffold base gets a 3D position interpolated along the
    helix it sits on. Each populated staple base gets a complementary position
    (opposite face of the duplex). Strands are labeled by traversing
    scaffold/staple connectivity.
    """
    design = json.loads(stapled_json.read_text())
    by_num = {v["num"]: v for v in design["vstrands"]}

    helix_id_by_edge, helix_meta, _g = assign_helix_numbering(radius_nm, freq)

    # Build per-helix endpoint coords in nm
    helix_endpoints_3d = {}
    for hnum, meta in helix_meta.items():
        u_tag, v_tag = meta["u_tag"], meta["v_tag"]
        kind = meta["kind"]
        if kind == "hemi_helix":
            # tag = ("hemi", ring_k, helix_i, end)
            p_u = _hemi_helix_position(u_tag[1], u_tag[2], u_tag[3], radius_nm)
            p_v = _hemi_helix_position(v_tag[1], v_tag[2], v_tag[3], radius_nm)
        else:  # dome_edge: tag = ("dome", vertex_idx)
            dome_v, _, _, _ = _icosphere(freq, radius_nm)
            p_u = dome_v[u_tag[1]]
            p_v = dome_v[v_tag[1]]
        helix_endpoints_3d[hnum] = (p_u, p_v)

    # Collect all nucleotides into a flat list with strand IDs
    # Strand IDs: scaffold strands get IDs 1..N, staple strands continue
    nucleotides = []  # list of (strand_id, base_letter, prev_global, next_global, position, base_normal, principal)

    # Helper: trace strand starting at (helix, idx) following 5'->3' pointers
    def trace_strand(start_h, start_i, arr_name):
        path = []
        cur_h, cur_i = start_h, start_i
        seen = set()
        while True:
            if (cur_h, cur_i) in seen:
                break
            seen.add((cur_h, cur_i))
            path.append((cur_h, cur_i))
            entry = by_num[cur_h][arr_name][cur_i]
            if entry == EMPTY:
                break
            nxt_h, nxt_i = entry[2], entry[3]
            if nxt_h == -1:
                break
            cur_h, cur_i = nxt_h, nxt_i
        return path

    # Find all scaffold + staple strand starts and trace each
    strand_paths = []  # list of (kind, [(h, i), ...])
    for arr_name in ("scaf", "stap"):
        for v in design["vstrands"]:
            for i, e in enumerate(v["scaf" if arr_name == "scaf" else "stap"]):
                if e == EMPTY:
                    continue
                # Strand 5' start has prev = -1
                if e[0] == -1 and e[2] != -1:
                    path = trace_strand(v["num"], i, arr_name)
                    if path:
                        strand_paths.append((arr_name, path))

    # Compute 3D position for each (helix, idx) on a populated arr
    # Linear interpolation along the helix u→v direction; helices are short so this is fine
    def pos_for(helix_int, scaf_idx):
        n = helix_meta[helix_int]["length_bp"]
        if n < 2:
            p_u, _ = helix_endpoints_3d[helix_int]
            return np.array(p_u)
        p_u, p_v = helix_endpoints_3d[helix_int]
        # scaf_idx ranges roughly [1, n]; map to [0, 1]
        t = max(0, min(1, (scaf_idx - 1) / (n - 1)))
        return (1 - t) * np.array(p_u) + t * np.array(p_v)

    # Emit nucleotides
    nuc_global = 0
    nuc_records = []  # for .oxdna: position + orientations
    top_records = []  # for .top: strand_id, base, prev, next
    nuc_to_global = {}  # (kind, h, i) -> global_idx

    for s_id, (kind, path) in enumerate(strand_paths, start=1):
        for k_in_strand, (h, i) in enumerate(path):
            global_idx = nuc_global
            nuc_to_global[(kind, h, i)] = global_idx
            scaf_pos = pos_for(h, i)
            # Staples sit on the opposite side of the duplex: offset by ~1 nm radial
            if kind == "stap":
                p_u, p_v = helix_endpoints_3d[h]
                axis = np.array(p_v) - np.array(p_u)
                if np.linalg.norm(axis) > 1e-6:
                    axis_n = axis / np.linalg.norm(axis)
                    # Pick a perpendicular direction
                    perp = np.cross(axis_n, np.array([0, 0, 1.0]))
                    if np.linalg.norm(perp) < 1e-6:
                        perp = np.cross(axis_n, np.array([1, 0, 0.0]))
                    perp = perp / np.linalg.norm(perp)
                    pos = scaf_pos + perp * 1.0  # 1 nm offset for the complementary strand
                else:
                    pos = scaf_pos
            else:
                pos = scaf_pos
            base_normal = np.array([1.0, 0.0, 0.0])  # placeholder
            principal = np.array([0.0, 1.0, 0.0])
            nuc_records.append((pos * NM_TO_OXDNA, base_normal, principal))
            base = "T"  # placeholder sequence
            top_records.append((s_id, base))
            nuc_global += 1

    # Now compute prev/next pointers for .top
    top_lines = ["{n_strands} {n_nuc}".format(n_strands=len(strand_paths), n_nuc=nuc_global)]
    for s_id, (kind, path) in enumerate(strand_paths, start=1):
        for k_in_strand, (h, i) in enumerate(path):
            this_global = nuc_to_global[(kind, h, i)]
            prev_g = nuc_to_global[(kind, *path[k_in_strand - 1])] if k_in_strand > 0 else -1
            next_g = nuc_to_global[(kind, *path[k_in_strand + 1])] if k_in_strand < len(path) - 1 else -1
            top_lines.append(f"{s_id} T {prev_g} {next_g}")

    # Box size: bounding box of all positions + 20 nm buffer
    if nuc_records:
        all_pos = np.array([r[0] for r in nuc_records])
        box_size = float(np.max(np.abs(all_pos)) * 2 + 20 * NM_TO_OXDNA)
    else:
        box_size = 100.0

    oxdna_lines = [
        "t = 0",
        f"b = {box_size:.6f} {box_size:.6f} {box_size:.6f}",
        "E = 0.0 0.0 0.0",
    ]
    for pos, bn, pr in nuc_records:
        oxdna_lines.append(
            f"{pos[0]:.6f} {pos[1]:.6f} {pos[2]:.6f} "
            f"{bn[0]:.6f} {bn[1]:.6f} {bn[2]:.6f} "
            f"{pr[0]:.6f} {pr[1]:.6f} {pr[2]:.6f} "
            f"0.0 0.0 0.0 0.0 0.0 0.0"
        )

    out_oxdna.write_text("\n".join(oxdna_lines) + "\n")
    out_top.write_text("\n".join(top_lines) + "\n")

    return {
        "n_strands": len(strand_paths),
        "n_nucleotides": nuc_global,
        "box_size_oxdna_units": box_size,
        "scaffold_strands": sum(1 for k, _ in strand_paths if k == "scaf"),
        "staple_strands": sum(1 for k, _ in strand_paths if k == "stap"),
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--in", dest="inp", type=Path,
                   default=ROOT / "experiments" / "chimera_v0" / "iterations" / "scaffold_v14_R20_stapled.json")
    p.add_argument("--radius", type=float, default=20.0)
    p.add_argument("--freq", type=int, default=2)
    p.add_argument("--out-prefix", type=Path,
                   default=ROOT / "experiments" / "chimera_v0" / "iterations" / "scaffold_v14_R20")
    args = p.parse_args()

    summary = emit_oxdna_files(
        args.inp, args.radius, args.freq,
        args.out_prefix.with_suffix(".oxdna"),
        args.out_prefix.with_suffix(".top"),
    )
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
