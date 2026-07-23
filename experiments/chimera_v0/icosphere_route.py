"""Run scaffold_route on scaled-up icosphere chimera variants."""
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path("/home/dan/Documents/code/caDNAgentic")
sys.path.insert(0, str(ROOT / "experiments" / "chimera_v0"))
sys.path.insert(0, "/tmp")

from scaffold_route import (
    BP_PER_NM,
    INTER_RING_LINKER_BP,
    INTERFACE_VERTEX_BP,
    M13_BP,
    CombinedGraph,
    hierholzer,
    make_eulerian,
    scaffold_summary,
)
from geom_v0 import hemisphere_helix_positions

# Inline the icosphere generator from earlier render script
PHI = (1 + math.sqrt(5)) / 2


def _icosphere(frequency, base_radius):
    verts = []
    for x in (-1, 1):
        for y in (-1, 1):
            verts.append((0, x, y * PHI))
            verts.append((x, y * PHI, 0))
            verts.append((y * PHI, 0, x))
    verts = np.array(sorted(set(map(tuple, verts))))
    edge_len = 2.0
    tol = 0.05
    faces = []
    for i in range(len(verts)):
        for j in range(i + 1, len(verts)):
            for k in range(j + 1, len(verts)):
                if (abs(np.linalg.norm(verts[i] - verts[j]) - edge_len) < tol
                        and abs(np.linalg.norm(verts[j] - verts[k]) - edge_len) < tol
                        and abs(np.linalg.norm(verts[i] - verts[k]) - edge_len) < tol):
                    faces.append((i, j, k))

    def subdivide(v, f):
        new_v = list(v)
        new_f = []
        midpoints = {}

        def mid(a, b):
            key = tuple(sorted([a, b]))
            if key in midpoints:
                return midpoints[key]
            mp = ((np.array(new_v[a]) + np.array(new_v[b])) / 2).tolist()
            mp_n = np.array(mp) / np.linalg.norm(mp) * np.linalg.norm(new_v[a])
            midpoints[key] = len(new_v)
            new_v.append(mp_n.tolist())
            return midpoints[key]

        for (a, b, c) in f:
            ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
            new_f += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
        return [list(p) for p in new_v], new_f

    for _ in range(frequency - 1):
        verts, faces = subdivide([list(v) for v in verts], faces)
    verts = np.array(verts)

    norms = np.linalg.norm(verts, axis=1, keepdims=True)
    verts = verts / norms

    keep_mask = verts[:, 2] >= -0.01
    keep_idx = {old: new for new, old in enumerate(np.where(keep_mask)[0])}
    new_verts = verts[keep_mask]
    new_faces = [
        (keep_idx[a], keep_idx[b], keep_idx[c])
        for (a, b, c) in faces
        if a in keep_idx and b in keep_idx and c in keep_idx
    ]
    near_eq = new_verts[np.abs(new_verts[:, 2]) < 0.1]
    scale = base_radius / np.linalg.norm(near_eq[:, :2], axis=1).mean() if len(near_eq) else base_radius
    new_verts = new_verts * scale

    edges = set()
    for (a, b, c) in new_faces:
        edges.add((min(a, b), max(a, b)))
        edges.add((min(b, c), max(b, c)))
        edges.add((min(a, c), max(a, c)))
    edges = list(edges)
    base_idx = [i for i in range(len(new_verts)) if abs(new_verts[i, 2]) < 0.5]
    edge_lens = [np.linalg.norm(new_verts[a] - new_verts[b]) for (a, b) in edges]
    return new_verts, edges, base_idx, float(np.mean(edge_lens))


def build_chimera_with_icosphere(R_nm, freq):
    g = CombinedGraph()
    _, rings = hemisphere_helix_positions(R_nm)
    for k, (z, r, n_hel) in enumerate(rings):
        if n_hel < 1:
            continue
        arc = 2 * math.pi * r / n_hel
        for i in range(n_hel):
            g.add_edge(("hemi", k, i, 0), ("hemi", k, i, 1), "hemi_helix", arc)

    for k in range(len(rings) - 1):
        n_lo, n_hi = rings[k][2], rings[k + 1][2]
        if n_lo < 1 or n_hi < 1:
            continue
        smaller, larger = (n_hi, n_lo) if n_hi <= n_lo else (n_lo, n_hi)
        is_lower_larger = n_lo >= n_hi
        small_reached = set()
        for i_l in range(larger):
            ang = 2 * math.pi * i_l / larger
            i_s = round(ang * smaller / (2 * math.pi)) % smaller
            small_reached.add(i_s)
            i_lo = i_l if is_lower_larger else i_s
            i_hi = i_s if is_lower_larger else i_l
            g.add_edge(("hemi", k, i_lo, 1), ("hemi", k + 1, i_hi, 0), "inter_ring", INTER_RING_LINKER_BP / BP_PER_NM)
        for i_s in range(smaller):
            if i_s in small_reached:
                continue
            ang = 2 * math.pi * i_s / smaller
            i_l = round(ang * larger / (2 * math.pi)) % larger
            i_lo = i_l if is_lower_larger else i_s
            i_hi = i_s if is_lower_larger else i_l
            g.add_edge(("hemi", k, i_lo, 1), ("hemi", k + 1, i_hi, 0), "inter_ring", INTER_RING_LINKER_BP / BP_PER_NM)

    dome_v, dome_e, base_idx, avg_edge = _icosphere(freq, R_nm)
    for (i, j) in dome_e:
        u, v = dome_v[i], dome_v[j]
        L = float(np.linalg.norm(u - v))
        g.add_edge(("dome", i), ("dome", j), "dome_edge", L)

    n_base = len(base_idx)
    top_n = rings[-1][2]
    if top_n >= n_base:
        for k_link in range(n_base):
            i_top = round(k_link * top_n / n_base) % top_n
            dome_v_idx = base_idx[k_link]
            g.add_edge(("hemi", len(rings) - 1, i_top, 1), ("dome", dome_v_idx),
                       "interface", INTERFACE_VERTEX_BP / BP_PER_NM)
    return g, avg_edge, len(base_idx), len(dome_v), len(dome_e)


if __name__ == "__main__":
    print(f"{'variant':<22} {'R(nm)':>6} {'edge':>6} {'baseV':>6} {'domeV':>6} {'totEdg':>6} {'totBP':>7} {'fits':>5}")
    for (label, freq, R) in [
        ("V14 freq-2", 2, 22.0),
        ("V14 freq-2 scaled", 2, 24.5),
        ("V15 freq-3", 3, 22.0),
        ("V15 freq-3 scaled", 3, 47.5),
        ("V16 freq-4 scaled", 4, 95.0),
    ]:
        try:
            g, avg_edge, n_base, dome_v_n, dome_e_n = build_chimera_with_icosphere(R, freq)
            aug, n_extra = make_eulerian(g)
            circuit = hierholzer(aug)
            s = scaffold_summary(g, aug, circuit)
            print(f"{label:<22} {R:>6.1f} {avg_edge:>6.2f} {n_base:>6} {dome_v_n:>6} "
                  f"{s['n_edges_after_augmentation']:>6} {s['total_scaffold_bp']:>7} "
                  f"{'Y' if s['fits_m13'] else 'N':>5}")
        except Exception as e:
            print(f"{label:<22} ERROR: {e}")
