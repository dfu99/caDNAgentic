"""Splice v3 — preserve FULL double helices in J34 upper rotunda.

v2 trimmed the J34 scaffold to its longest upper-arc and dropped lower-half
staples. That orphaned upper-half staples whose scaffold partners had been
dropped, breaking local double helices.

v3 instead does per-nucleotide z-slicing: keep every J34 nt with z >= 0,
regardless of strand. Local base pairings are preserved → upper rotunda has
intact double helices. Slicing breaks scaffold into multiple arcs at equator
crossings; we splice the LONGEST arc into the hemi closed-loop scaffold via
single hemi cut + two new endpoint links. Remaining (shorter) scaffold arcs
get demoted to brand-new strand IDs so they coexist as extra short strands
in the upper rotunda — they still hold their double helix with the staples
they pair with.

Result: hemi (full bp structure) + J34 upper rotunda (full bp structure)
fused via a main scaffold loop containing hemi + longest J34 upper arc.
Other J34 upper scaffold fragments become numbered strands.
"""

import argparse
from collections import Counter
from pathlib import Path

import numpy as np

OXDNA_NM = 0.8518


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


def slice_upper_per_nt(j_top, j_conf, z_min_nm=-0.3):
    """Keep all J34 nucleotides with z >= z_min_nm (in nm). Strands that
    cross the equator get fragmented; broken neighbors set to -1.

    Returns (new_top, new_conf, old_to_new map).
    """
    keep = [i for i, (p, _) in enumerate(j_conf) if p[2] * OXDNA_NM >= z_min_nm]
    keep_set = set(keep)
    old_to_new = {old: new for new, old in enumerate(keep)}
    new_top = []
    for old in keep:
        sid, base, prev, nxt = j_top[old]
        new_prev = old_to_new[prev] if prev in keep_set else -1
        new_next = old_to_new[nxt] if nxt in keep_set else -1
        new_top.append([sid, base, new_prev, new_next])
    new_conf = [j_conf[old] for old in keep]
    return new_top, new_conf, old_to_new


def find_scaffold_components(rows, sid):
    """Walk via 5'-next; return list of components, each a list of nt indices
    in walk order."""
    indices = [i for i, r in enumerate(rows) if r[0] == sid]
    visited = set()
    comps = []
    for s in indices:
        if s in visited:
            continue
        # walk forward
        path = []
        cur = s
        while cur != -1 and cur not in visited:
            visited.add(cur)
            path.append(cur)
            cur = rows[cur][3]
        # if cur reached -1 (linear arc end), walk backward from s via 3'-prev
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
    ap.add_argument("--out-dir",   default="experiments/chimera_v0/iterations/chimera_v3_upper")
    ap.add_argument("--z-min", type=float, default=-0.3,
                    help="J34 nt with z (nm) >= this threshold are kept; default -0.3 catches equator pairs")
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    hN, hS, h_top = load_top(args.hemi_top)
    _, h_conf = load_conf(args.hemi_conf)
    print(f"hemi: {hN} nt, {hS} strands")
    jN, jS, j_top = load_top(args.j34_top)
    _, j_conf = load_conf(args.j34_oxdna)
    print(f"J34: {jN} nt, {jS} strands")

    # Flip hemi z, close hemi scaffold gap (so it's circular)
    h_conf = [(np.array([p[0], p[1], -p[2]]), r) for p, r in h_conf]
    h_scaf_sid = identify_scaffold_strand(h_top)
    close_scaffold_gap(h_top, h_scaf_sid)

    # Close J34 scaffold gap then per-nt slice the upper half
    j_scaf_sid = identify_scaffold_strand(j_top)
    close_scaffold_gap(j_top, j_scaf_sid)
    j_top_new, j_conf_new, _ = slice_upper_per_nt(j_top, j_conf, z_min_nm=args.z_min)
    print(f"  J34 upper (per-nt slice z >= {args.z_min} nm): {len(j_conf_new)} nt "
          f"({len(set(r[0] for r in j_top_new))} strands after slice)")

    # Translate so J34 upper z_min lands at hemi z_max (~0.5 nm)
    h_zmax = max(p[2] for p, _ in h_conf) * OXDNA_NM
    j_zmin = min(p[2] for p, _ in j_conf_new) * OXDNA_NM
    dz_ox = (h_zmax - j_zmin) / OXDNA_NM
    j_conf_new = [(np.array([p[0], p[1], p[2] + dz_ox]), r) for p, r in j_conf_new]

    # Find scaffold components in sliced J34 (multiple linear arcs)
    j_scaf_comps = find_scaffold_components(j_top_new, j_scaf_sid)
    j_scaf_comps.sort(key=len, reverse=True)
    print(f"  J34 upper scaffold fragments: {[len(c) for c in j_scaf_comps]}")
    longest = j_scaf_comps[0]
    others = j_scaf_comps[1:]
    print(f"  splicing longest arc ({len(longest)} nt) into hemi; "
          f"demoting {len(others)} other arcs to new strand IDs")

    # Demote other scaffold arcs to new strand IDs (so they don't conflict with
    # hemi's main scaffold). Use IDs starting at jS+10 to avoid clash with staples.
    next_sid = jS + 10
    for arc in others:
        for idx in arc:
            sid, base, prev, nxt = j_top_new[idx]
            j_top_new[idx] = [next_sid, base, prev, nxt]
        next_sid += 1

    # Now MERGE: hemi keeps indices 0..hN-1; J34 nt go to hN..hN+len(j_top_new)-1
    new_rows: list[list] = [list(r) for r in h_top]
    for r in j_top_new:
        sid, base, prev, nxt = r
        merged_sid = h_scaf_sid if sid == j_scaf_sid else sid + hS
        new_prev = prev + hN if prev != -1 else -1
        new_next = nxt + hN if nxt != -1 else -1
        new_rows.append([merged_sid, base, new_prev, new_next])

    # Splice longest J34 arc into hemi closed scaffold via single hemi cut +
    # two endpoint links. Arc has 3'-end = longest[0] (prev=-1 in pre-merge),
    # 5'-end = longest[-1] (next=-1 in pre-merge). In merged numbering: +hN.
    arc_3end_M = longest[0] + hN
    arc_5end_M = longest[-1] + hN
    arc_3end_pos = j_conf_new[longest[0]][0] * OXDNA_NM
    arc_5end_pos = j_conf_new[longest[-1]][0] * OXDNA_NM

    # Find hemi scaffold nt nearest to each arc end
    def nearest(target_xyz):
        best, bd = -1, 1e9
        for i, r in enumerate(h_top):
            if r[0] != h_scaf_sid:
                continue
            p = h_conf[i][0] * OXDNA_NM
            d = np.linalg.norm(p - target_xyz)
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
    print(f"merged: {len(new_rows)} nt, {n_strands} strands "
          f"(includes {len(others)} demoted scaffold-fragment strands)")

    # Write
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
    print(f"  n_hemi for renderer = {hN}")


if __name__ == "__main__":
    main()
