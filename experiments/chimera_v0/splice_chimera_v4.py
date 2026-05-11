"""Splice v4 — pair-aware slicing → NO single-stranded regions in upper rotunda.

v3 did per-nt z-slicing which created ssDNA wherever a scaffold nt and its
staple complement straddled the equator (kept one, dropped the other → orphan
ssDNA at the boundary).

v4 slices by *base-pair midpoint*: for each J34 nucleotide, find its base-pair
partner via 3D NN search. Both members of a pair are kept if their midpoint
z >= 0, dropped together otherwise. This guarantees every kept nt that was
originally paired still has its partner kept → no orphan ssDNA. Unpaired nt
(rare; scaffold ssDNA loops in some designs) keep on own z.

Then splice into hemi the same way as v3: longest scaffold arc → main loop;
remaining scaffold arcs → demoted to fresh strand IDs.
"""

import argparse
from collections import Counter
from pathlib import Path

import numpy as np

OXDNA_NM = 0.8518
PAIR_MAX_NM = 1.50  # generous pre-relaxation window


def load_top(p):
    with open(p) as f:
        h = f.readline().strip().split()
        n_nt, n_strands = int(h[0]), int(h[1])
        rows = []
        for line in f:
            v = line.strip().split()
            if len(v) >= 4:
                rows.append([int(v[0]), v[1], int(v[2]), int(v[3])])
    return n_nt, n_strands, rows


def load_conf(p):
    h = []
    rows = []
    with open(p) as f:
        for i, line in enumerate(f):
            if i < 3:
                h.append(line.rstrip("\n"))
                continue
            v = line.rstrip("\n").split()
            if len(v) >= 3:
                pos = np.array([float(v[0]), float(v[1]), float(v[2])])
                rest = " ".join(v[3:])
                rows.append((pos, rest))
    return h, rows


def identify_scaffold_strand(rows):
    return Counter(r[0] for r in rows).most_common(1)[0][0]


def close_scaffold_gap(rows, sid):
    e5 = [i for i, r in enumerate(rows) if r[0] == sid and r[3] == -1]
    e3 = [i for i, r in enumerate(rows) if r[0] == sid and r[2] == -1]
    if len(e5) == 1 and len(e3) == 1:
        a, b = e5[0], e3[0]
        rows[a] = [rows[a][0], rows[a][1], rows[a][2], b]
        rows[b] = [rows[b][0], rows[b][1], a, rows[b][3]]


def infer_pair_partners(rows, conf, scaf_sid):
    """For each nt, find nearest opposite-strand nt within PAIR_MAX_NM that
    isn't a backbone neighbor. Returns dict idx -> partner_idx (or None)."""
    n = len(rows)
    pos_nm = np.array([conf[i][0] * OXDNA_NM for i in range(n)])
    cell = PAIR_MAX_NM
    bins: dict[tuple[int, int, int], list[int]] = {}
    for i in range(n):
        p = pos_nm[i]
        key = (int(p[0] // cell), int(p[1] // cell), int(p[2] // cell))
        bins.setdefault(key, []).append(i)

    partners: dict[int, int] = {}
    for i in range(n):
        is_scaf_i = rows[i][0] == scaf_sid
        b_neighbors = {rows[i][2], rows[i][3]}
        p = pos_nm[i]
        key = (int(p[0] // cell), int(p[1] // cell), int(p[2] // cell))
        candidates = []
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    nb = (key[0]+dx, key[1]+dy, key[2]+dz)
                    if nb in bins:
                        candidates.extend(bins[nb])
        best, bd = -1, 1e9
        for j in candidates:
            if j == i or j in b_neighbors:
                continue
            # Pair partners are typically scaffold-staple (opposite strand class)
            if (rows[j][0] == scaf_sid) == is_scaf_i:
                continue
            d = float(np.linalg.norm(pos_nm[i] - pos_nm[j]))
            if 0.20 <= d < bd:
                bd, best = d, j
        if best != -1 and bd <= PAIR_MAX_NM:
            partners[i] = best
    return partners


def slice_pair_midpoint(j_top, j_conf, scaf_sid, z_min_nm=0.0):
    """Per-pair slicing: keep pair iff midpoint z >= z_min_nm. Unpaired nt
    keep on own z. Strands fragment at boundary; broken neighbors -> -1."""
    n = len(j_top)
    pos_nm = np.array([j_conf[i][0] * OXDNA_NM for i in range(n)])
    partners = infer_pair_partners(j_top, j_conf, scaf_sid)
    print(f"  base-pair partners inferred: {len(partners)} / {n} ({100*len(partners)/n:.1f}%)")

    keep = []
    for i in range(n):
        if i in partners:
            j = partners[i]
            mid_z = (pos_nm[i][2] + pos_nm[j][2]) / 2
            if mid_z >= z_min_nm:
                keep.append(i)
        else:
            if pos_nm[i][2] >= z_min_nm:
                keep.append(i)
    keep_set = set(keep)
    old_to_new = {old: new for new, old in enumerate(keep)}

    new_top = []
    for old in keep:
        sid, base, prev, nxt = j_top[old]
        new_prev = old_to_new[prev] if prev in keep_set else -1
        new_next = old_to_new[nxt] if nxt in keep_set else -1
        new_top.append([sid, base, new_prev, new_next])
    new_conf = [j_conf[old] for old in keep]
    return new_top, new_conf, old_to_new, partners


def find_scaffold_components(rows, sid):
    indices = [i for i, r in enumerate(rows) if r[0] == sid]
    visited = set()
    comps = []
    for s in indices:
        if s in visited:
            continue
        path = []
        cur = s
        while cur != -1 and cur not in visited:
            visited.add(cur)
            path.append(cur)
            cur = rows[cur][3]
        if cur == -1:
            back = []
            pcur = rows[s][2]
            while pcur != -1 and pcur not in visited:
                visited.add(pcur)
                back.append(pcur)
                pcur = rows[pcur][2]
            path = list(reversed(back)) + path
        comps.append(path)
    return comps


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hemi-conf", default="experiments/chimera_v0/iterations/dnaxis_hemi/hemisphere.conf")
    ap.add_argument("--hemi-top",  default="experiments/chimera_v0/iterations/dnaxis_hemi/hemisphere.top")
    ap.add_argument("--j34-oxdna", default="experiments/chimera_v0/iterations/j34_singleXO/22_pentagonal_orthobirotunda_(J34)_33_scaf_full_M13_singleXOVs_2026-05-03.cndo.oxdna")
    ap.add_argument("--j34-top",   default="experiments/chimera_v0/iterations/j34_singleXO/22_pentagonal_orthobirotunda_(J34)_33_scaf_full_M13_singleXOVs_2026-05-03.cndo.top")
    ap.add_argument("--out-dir",   default="experiments/chimera_v0/iterations/chimera_v4_upper")
    ap.add_argument("--z-min", type=float, default=0.0)
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    hN, hS, h_top = load_top(args.hemi_top)
    _, h_conf = load_conf(args.hemi_conf)
    print(f"hemi: {hN} nt, {hS} strands")
    jN, jS, j_top = load_top(args.j34_top)
    _, j_conf = load_conf(args.j34_oxdna)
    print(f"J34: {jN} nt, {jS} strands")

    h_conf = [(np.array([p[0], p[1], -p[2]]), r) for p, r in h_conf]
    h_scaf_sid = identify_scaffold_strand(h_top)
    close_scaffold_gap(h_top, h_scaf_sid)

    j_scaf_sid = identify_scaffold_strand(j_top)
    close_scaffold_gap(j_top, j_scaf_sid)

    # PAIR-AWARE SLICE
    j_top_new, j_conf_new, _, partners = slice_pair_midpoint(
        j_top, j_conf, j_scaf_sid, z_min_nm=args.z_min,
    )
    print(f"  J34 upper (pair-midpoint slice z >= {args.z_min} nm): "
          f"{len(j_conf_new)} nt, {len(set(r[0] for r in j_top_new))} strands")

    # Sanity: count "orphans" — nt whose original partner was dropped
    new_to_old = {new: old for new, old in enumerate(
        [i for i, (p, _) in enumerate(j_conf) if i in {**{a: True for a in partners}, **{partners[a]: True for a in partners}} or True])}  # not used
    # Cleaner sanity: in the kept set, count paired nt whose partner is NOT in kept
    kept_set = set(i for i in range(len(j_top)) if (j_conf[i][0][2] * OXDNA_NM if i not in partners else (j_conf[i][0][2] + j_conf[partners[i]][0][2]) * OXDNA_NM / 2) >= args.z_min)
    orphans = sum(1 for i in kept_set if i in partners and partners[i] not in kept_set)
    print(f"  ssDNA orphans (kept nt whose partner was dropped): {orphans}")

    h_zmax = max(p[2] for p, _ in h_conf) * OXDNA_NM
    j_zmin = min(p[2] for p, _ in j_conf_new) * OXDNA_NM
    dz_ox = (h_zmax - j_zmin) / OXDNA_NM
    j_conf_new = [(np.array([p[0], p[1], p[2] + dz_ox]), r) for p, r in j_conf_new]

    j_scaf_comps = find_scaffold_components(j_top_new, j_scaf_sid)
    j_scaf_comps.sort(key=len, reverse=True)
    print(f"  J34 upper scaffold fragments: {[len(c) for c in j_scaf_comps]}")
    longest = j_scaf_comps[0]
    others = j_scaf_comps[1:]

    next_sid = jS + 10
    for arc in others:
        for idx in arc:
            sid, base, prev, nxt = j_top_new[idx]
            j_top_new[idx] = [next_sid, base, prev, nxt]
        next_sid += 1

    new_rows: list[list] = [list(r) for r in h_top]
    for r in j_top_new:
        sid, base, prev, nxt = r
        merged_sid = h_scaf_sid if sid == j_scaf_sid else sid + hS
        new_prev = prev + hN if prev != -1 else -1
        new_next = nxt + hN if nxt != -1 else -1
        new_rows.append([merged_sid, base, new_prev, new_next])

    arc_3end_M = longest[0] + hN
    arc_5end_M = longest[-1] + hN
    arc_3end_pos = j_conf_new[longest[0]][0] * OXDNA_NM
    arc_5end_pos = j_conf_new[longest[-1]][0] * OXDNA_NM

    def nearest(target):
        best, bd = -1, 1e9
        for i, r in enumerate(h_top):
            if r[0] != h_scaf_sid:
                continue
            p = h_conf[i][0] * OXDNA_NM
            d = np.linalg.norm(p - target)
            if d < bd:
                bd, best = d, i
        return best, bd

    H_a, da = nearest(arc_3end_pos)
    H_an, dan = nearest(arc_5end_pos)
    print(f"  hemi nearest to arc_3end: H_a={H_a} (dist {da:.2f} nm)")
    print(f"  hemi nearest to arc_5end: H_an={H_an} (dist {dan:.2f} nm)")

    H_a_old_next = new_rows[H_a][3]
    new_rows[H_a] = [new_rows[H_a][0], new_rows[H_a][1], new_rows[H_a][2], arc_3end_M]
    sid, base, _, nxt = new_rows[arc_3end_M]
    new_rows[arc_3end_M] = [sid, base, H_a, nxt]
    sid, base, prev, _ = new_rows[arc_5end_M]
    new_rows[arc_5end_M] = [sid, base, prev, H_a_old_next]
    if H_a_old_next != -1:
        sid, base, _, nxt = new_rows[H_a_old_next]
        new_rows[H_a_old_next] = [sid, base, arc_5end_M, nxt]

    n_strands = len(set(r[0] for r in new_rows))
    print(f"merged: {len(new_rows)} nt, {n_strands} strands")

    new_conf = list(h_conf) + list(j_conf_new)
    xs = [p[0] for p, _ in new_conf]
    ys = [p[1] for p, _ in new_conf]
    zs = [p[2] for p, _ in new_conf]
    box = max(max(xs)-min(xs), max(ys)-min(ys), max(zs)-min(zs)) * 1.2
    header = ["t = 0", f"b = {box:.6f} {box:.6f} {box:.6f}", "E = 0.000000 0.000000 0.000000"]
    with open(out_dir/"chimera.top", "w") as f:
        f.write(f"{len(new_rows)} {n_strands}\n")
        for sid, b, prev, nxt in new_rows:
            f.write(f"{sid} {b} {prev} {nxt}\n")
    for fn in ("chimera.conf", "chimera.oxdna"):
        with open(out_dir/fn, "w") as f:
            for h in header:
                f.write(h + "\n")
            for pos, rest in new_conf:
                f.write(f"{pos[0]} {pos[1]} {pos[2]} {rest}\n")
    print(f"Wrote {out_dir}/chimera.{{top,conf,oxdna}}")


if __name__ == "__main__":
    main()
