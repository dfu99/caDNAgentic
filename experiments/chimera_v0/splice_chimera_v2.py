"""Splice v2 — properly trim J34 to upper rotunda only (geometric slice).

v1 (`splice_chimera.py`) kept the entire J34 scaffold (which loops through both
upper AND lower rotundas) and only dropped lower-half staples. That gave the
chimera a "full sphere" J34 visual with lower-half scaffold flapping around.

v2 trims the J34 scaffold itself to its longest contiguous upper-arc (z >= 0
in J34's original frame), drops the lower-arc + lower-half staples entirely.
The arc has two open ends, which we splice into the hemi closed scaffold via
a single hemi cut + two new links → one closed loop containing all of hemi
+ only the upper rotunda of J34.

Geometric splice bond lengths may be long (~10s of nm) since the two arc ends
land at different equator positions on the J34 waist; this is topologically
valid but would need oxDNA relaxation to settle. A future v3 could do double-
hemi-cut to shorten these bonds at the cost of dropping a small hemi arc.
"""

import argparse
from collections import Counter
from pathlib import Path

import numpy as np

OXDNA_NM = 0.8518


def load_top(path):
    with open(path) as f:
        h = f.readline().strip().split()
        n_nt, n_strands = int(h[0]), int(h[1])
        rows = []
        for line in f:
            v = line.strip().split()
            if len(v) >= 4:
                rows.append([int(v[0]), v[1], int(v[2]), int(v[3])])
    return n_nt, n_strands, rows


def load_conf(path):
    header_lines = []
    rows = []
    with open(path) as f:
        for i, line in enumerate(f):
            if i < 3:
                header_lines.append(line.rstrip("\n"))
                continue
            v = line.rstrip("\n").split()
            if len(v) >= 3:
                pos = np.array([float(v[0]), float(v[1]), float(v[2])])
                rest = " ".join(v[3:])
                rows.append((pos, rest))
    return header_lines, rows


def identify_scaffold_strand(rows):
    return Counter(r[0] for r in rows).most_common(1)[0][0]


def close_scaffold_gap(rows, scaf_sid):
    e5 = [i for i, r in enumerate(rows) if r[0] == scaf_sid and r[3] == -1]
    e3 = [i for i, r in enumerate(rows) if r[0] == scaf_sid and r[2] == -1]
    if len(e5) == 1 and len(e3) == 1:
        a, b = e5[0], e3[0]
        rows[a] = [rows[a][0], rows[a][1], rows[a][2], b]
        rows[b] = [rows[b][0], rows[b][1], a, rows[b][3]]


def walk_scaffold_closed(rows, sid):
    """Walk closed scaffold loop. Returns ordered list around the loop."""
    indices = [i for i, r in enumerate(rows) if r[0] == sid]
    start = indices[0]
    seq = [start]
    cur = rows[start][3]
    while cur != start and cur != -1 and len(seq) < len(indices):
        seq.append(cur)
        cur = rows[cur][3]
    return seq


def find_longest_upper_arc(walk, j_conf, z_min_nm=0.0):
    """Given closed-loop walk, find longest contiguous run with z >= z_min_nm
    in J34 original frame. Returns ordered arc of nt indices (5'-walk direction)."""
    upper = [(j_conf[i][0][2] * OXDNA_NM) >= z_min_nm for i in walk]
    n = len(walk)
    doubled = upper + upper
    longest_start, longest_len = 0, 0
    cur_start, cur_len = -1, 0
    for i, val in enumerate(doubled):
        if val:
            if cur_len == 0:
                cur_start = i
            cur_len += 1
            if cur_len > longest_len:
                longest_len = cur_len
                longest_start = cur_start
        else:
            cur_len = 0
    longest_len = min(longest_len, n)
    return [walk[(longest_start + k) % n] for k in range(longest_len)]


def trim_j34_to_upper_rotunda(j_top, j_conf, scaf_sid):
    """1) Drop strands with centroid z < 0 (lower-rotunda staples).
    2) Within the kept scaffold, trim to the longest contiguous upper arc.
    3) Drop scaffold nt outside the arc.
    Returns (new_top, new_conf, old_to_new map, arc_5end_new, arc_3end_new)."""
    # Step A: strand-centroid filter (always keep scaffold)
    strand_zs: dict[int, list[float]] = {}
    for i, r in enumerate(j_top):
        strand_zs.setdefault(r[0], []).append(j_conf[i][0][2] * OXDNA_NM)
    centroid = {sid: sum(zs) / len(zs) for sid, zs in strand_zs.items()}
    pre_keep = {sid for sid, z in centroid.items() if z >= 0 or sid == scaf_sid}

    # Step B: walk scaffold (assumed closed-after-gap-fix), find upper arc
    walk = walk_scaffold_closed(j_top, scaf_sid)
    arc = find_longest_upper_arc(walk, j_conf, z_min_nm=0.0)
    arc_set = set(arc)
    print(f"  J34 scaffold: closed loop {len(walk)} nt → upper arc {len(arc)} nt")

    # Drop scaffold nt not in arc
    scaf_drop = set(walk) - arc_set
    keep_indices = [i for i in range(len(j_top))
                    if j_top[i][0] in pre_keep and (j_top[i][0] != scaf_sid or i in arc_set)]
    keep_set = set(keep_indices)
    old_to_new = {old: new for new, old in enumerate(keep_indices)}

    # Build new top with neighbors remapped or set to -1 if dropped
    new_top = []
    for old in keep_indices:
        sid, base, prev, nxt = j_top[old]
        new_prev = old_to_new[prev] if prev in keep_set else -1
        new_next = old_to_new[nxt] if nxt in keep_set else -1
        new_top.append([sid, base, new_prev, new_next])
    new_conf = [j_conf[old] for old in keep_indices]

    # arc 3' end (new numbering) = arc[0] (open prev), 5' end = arc[-1] (open next)
    arc_3end_new = old_to_new[arc[0]]
    arc_5end_new = old_to_new[arc[-1]]
    return new_top, new_conf, old_to_new, arc_3end_new, arc_5end_new, len(scaf_drop)


def find_nearest_scaf_nt(rows, sid, target_xyz_nm, conf):
    best, bd = -1, 1e9
    for i, r in enumerate(rows):
        if r[0] != sid:
            continue
        p = conf[i][0] * OXDNA_NM
        d = np.linalg.norm(p - np.array(target_xyz_nm))
        if d < bd:
            bd, best = d, i
    return best, bd


def write_top(path, rows, n_strands):
    with open(path, "w") as f:
        f.write(f"{len(rows)} {n_strands}\n")
        for sid, base, prev, nxt in rows:
            f.write(f"{sid} {base} {prev} {nxt}\n")


def write_conf(path, header_lines, rows):
    with open(path, "w") as f:
        for h in header_lines:
            f.write(h + "\n")
        for pos, rest in rows:
            f.write(f"{pos[0]} {pos[1]} {pos[2]} {rest}\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hemi-conf", default="experiments/chimera_v0/iterations/dnaxis_hemi/hemisphere.conf")
    ap.add_argument("--hemi-top",  default="experiments/chimera_v0/iterations/dnaxis_hemi/hemisphere.top")
    ap.add_argument("--j34-oxdna", default="experiments/chimera_v0/iterations/j34_singleXO/22_pentagonal_orthobirotunda_(J34)_33_scaf_full_M13_singleXOVs_2026-05-03.cndo.oxdna")
    ap.add_argument("--j34-top",   default="experiments/chimera_v0/iterations/j34_singleXO/22_pentagonal_orthobirotunda_(J34)_33_scaf_full_M13_singleXOVs_2026-05-03.cndo.top")
    ap.add_argument("--out-dir",   default="experiments/chimera_v0/iterations/chimera_v2_upper")
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    hN, hS, h_top = load_top(args.hemi_top)
    _, h_conf = load_conf(args.hemi_conf)
    print(f"hemi: {hN} nt, {hS} strands")

    jN, jS, j_top = load_top(args.j34_top)
    _, j_conf = load_conf(args.j34_oxdna)
    print(f"J34: {jN} nt, {jS} strands")

    # Flip hemi z (bowl-down)
    h_conf = [(np.array([p[0], p[1], -p[2]]), r) for p, r in h_conf]

    # Identify scaffolds, close gaps
    h_scaf_sid = identify_scaffold_strand(h_top)
    j_scaf_sid = identify_scaffold_strand(j_top)
    close_scaffold_gap(h_top, h_scaf_sid)
    close_scaffold_gap(j_top, j_scaf_sid)

    # TRIM J34 to upper rotunda + arc
    j_top_new, j_conf_new, _, arc_3end_J, arc_5end_J, dropped_scaf = \
        trim_j34_to_upper_rotunda(j_top, j_conf, j_scaf_sid)
    print(f"J34 after trim: {len(j_conf_new)} nt, "
          f"{len(set(r[0] for r in j_top_new))} strands "
          f"(dropped {dropped_scaf} lower-arc scaffold nt)")

    # Translate J34 so its NEW z_min lands at hemi z_max
    h_zmax = max(p[2] for p, _ in h_conf) * OXDNA_NM
    j_zmin = min(p[2] for p, _ in j_conf_new) * OXDNA_NM
    j_dz_oxdna = (h_zmax - j_zmin) / OXDNA_NM
    j_conf_new = [(np.array([p[0], p[1], p[2] + j_dz_oxdna]), r) for p, r in j_conf_new]
    print(f"  translated J34 by {j_dz_oxdna * OXDNA_NM:.2f} nm")

    # Now arc_3end_J / arc_5end_J are in pre-merge J34 numbering
    j_3end_pos = j_conf_new[arc_3end_J][0] * OXDNA_NM
    j_5end_pos = j_conf_new[arc_5end_J][0] * OXDNA_NM
    print(f"  J34 arc 3'-end at xyz=({j_3end_pos[0]:.2f},{j_3end_pos[1]:.2f},{j_3end_pos[2]:.2f}) nm")
    print(f"  J34 arc 5'-end at xyz=({j_5end_pos[0]:.2f},{j_5end_pos[1]:.2f},{j_5end_pos[2]:.2f}) nm")

    # MERGE first (hemi keeps indices, J34 offset by hN)
    new_rows: list[list] = [list(r) for r in h_top]
    for r in j_top_new:
        sid, base, prev, nxt = r
        merged_sid = h_scaf_sid if sid == j_scaf_sid else sid + hS
        new_prev = prev + hN if prev != -1 else -1
        new_next = nxt + hN if nxt != -1 else -1
        new_rows.append([merged_sid, base, new_prev, new_next])

    arc_3end_M = arc_3end_J + hN  # merged numbering
    arc_5end_M = arc_5end_J + hN

    # Find hemi scaffold nt nearest to each arc end (3D distance)
    H_a, da = find_nearest_scaf_nt(h_top, h_scaf_sid, j_3end_pos, h_conf)
    H_an, dan = find_nearest_scaf_nt(h_top, h_scaf_sid, j_5end_pos, h_conf)
    print(f"  hemi nearest to arc_3end: H_a={H_a} (dist {da:.2f} nm)")
    print(f"  hemi nearest to arc_5end: H_an={H_an} (dist {dan:.2f} nm)")

    # SPLICE: cut hemi at H_a (H_a.next = arc_3end_M), and re-link arc_5end_M.next
    # to whatever H_a was previously connected to. This creates ONE closed loop:
    # ...H_a → arc_3end → ...arc... → arc_5end → (old H_a.next) → ... → H_a
    H_a_old_next = new_rows[H_a][3]
    # arc_3end currently has prev=-1 (open arc start); set it to H_a
    new_rows[H_a] = [new_rows[H_a][0], new_rows[H_a][1], new_rows[H_a][2], arc_3end_M]
    sid, base, _, nxt = new_rows[arc_3end_M]
    new_rows[arc_3end_M] = [sid, base, H_a, nxt]
    # arc_5end currently has next=-1 (open arc end); set it to H_a's old next
    sid, base, prev, _ = new_rows[arc_5end_M]
    new_rows[arc_5end_M] = [sid, base, prev, H_a_old_next]
    if H_a_old_next != -1:
        sid, base, _, nxt = new_rows[H_a_old_next]
        new_rows[H_a_old_next] = [sid, base, arc_5end_M, nxt]

    # Total nt + strand count
    n_strands = len(set(r[0] for r in new_rows))
    print(f"merged: {len(new_rows)} nt, {n_strands} strands")

    # Build merged conf
    new_conf = list(h_conf) + list(j_conf_new)
    xs = [p[0] for p, _ in new_conf]
    ys = [p[1] for p, _ in new_conf]
    zs = [p[2] for p, _ in new_conf]
    box = max(max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)) * 1.2
    new_header = ["t = 0", f"b = {box:.6f} {box:.6f} {box:.6f}", "E = 0.000000 0.000000 0.000000"]

    out_top = out_dir / "chimera.top"
    out_conf = out_dir / "chimera.conf"
    out_oxdna = out_dir / "chimera.oxdna"
    write_top(out_top, new_rows, n_strands)
    write_conf(out_conf, new_header, new_conf)
    write_conf(out_oxdna, new_header, new_conf)
    print(f"Wrote {out_top}\nWrote {out_conf}\nWrote {out_oxdna}")
    # n_hemi recovery hint for renderer
    print(f"  n_hemi (for render hemi-vs-dome split) = {hN}")


if __name__ == "__main__":
    main()
