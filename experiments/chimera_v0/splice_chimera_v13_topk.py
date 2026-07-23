#!/usr/bin/env python3
"""Splicer V13 (2026-05-13): top-K NN-pair search with swap-cut simulation.

V12 picked the SINGLE closest cross-half scaffold-nt pair and did one swap.
But the swap creates TWO new scaffold bonds:
  - one at the NN pair (typically d_pair, small)
  - one at the OPPOSITE side of the cut (between A_next and B_prev),
    determined by the topology, NOT by d_pair.

V13 tries top-K candidate NN pairs (default K=5), simulates the swap
for each, and picks the candidate that MINIMIZES the worst of those
two bonds. Per AFK11-T1 + lesson #111, this cannot help R>=15 spheres
(emitter-inherent), but should help marginal cases like R9_dodeca_v12b
(scaffold max 2.07 nm just above the 2 nm threshold).

Usage: same as V12 plus optional --top-k N (default 5).
"""

import argparse
from collections import Counter
from pathlib import Path

import numpy as np

OXDNA_NM = 0.8518


def load_top(p):
    rows = []
    with open(p) as f:
        h = f.readline().strip().split()
        n_nt, n_strands = int(h[0]), int(h[1])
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
        return (a, b)
    return None


def filter_upper_by_strand_centroid(top_rows, conf_rows, scaf_sid, z_min_nm=0.0):
    strand_zs = {}
    for i, r in enumerate(top_rows):
        z_nm = conf_rows[i][0][2] * OXDNA_NM
        strand_zs.setdefault(r[0], []).append(z_nm)
    centroid = {sid: sum(zs) / len(zs) for sid, zs in strand_zs.items()}
    keep_strands = {sid for sid, z in centroid.items()
                    if z >= z_min_nm or sid == scaf_sid}
    keep = [i for i, r in enumerate(top_rows) if r[0] in keep_strands]
    keep_set = set(keep)
    old_to_new = {old: new for new, old in enumerate(keep)}
    new_top = []
    for old in keep:
        sid, base, prev, nxt = top_rows[old]
        new_prev = old_to_new[prev] if prev in keep_set else -1
        new_next = old_to_new[nxt] if nxt in keep_set else -1
        new_top.append([sid, base, new_prev, new_next])
    new_conf = [conf_rows[old] for old in keep]
    return new_top, new_conf


def find_topk_splice_pairs(h_conf, h_top, h_sid, u_conf, u_top, u_sid,
                             z_window_nm=6.0, splice_plane_z_nm=0.0, K=5):
    """Top-K NN-pair finder. Returns list of (h_idx, u_idx, dist_nm)."""
    h_pts, h_indices = [], []
    for i, (pos, _) in enumerate(h_conf):
        if h_top[i][0] != h_sid:
            continue
        z_nm = pos[2] * OXDNA_NM
        if abs(z_nm - splice_plane_z_nm) <= z_window_nm:
            h_pts.append(pos * OXDNA_NM)
            h_indices.append(i)
    u_pts, u_indices = [], []
    for i, (pos, _) in enumerate(u_conf):
        if u_top[i][0] != u_sid:
            continue
        z_nm = pos[2] * OXDNA_NM
        if abs(z_nm - splice_plane_z_nm) <= z_window_nm:
            u_pts.append(pos * OXDNA_NM)
            u_indices.append(i)
    if not h_pts or not u_pts:
        return []
    h_arr = np.array(h_pts)
    u_arr = np.array(u_pts)
    # All-pairs distance, then top-K smallest
    pairs = []
    for hi, hp in enumerate(h_arr):
        dists = np.linalg.norm(u_arr - hp, axis=1)
        for ui_local, d in enumerate(dists):
            pairs.append((h_indices[hi], u_indices[ui_local], float(d)))
    pairs.sort(key=lambda p: p[2])
    return pairs[:K]


def simulate_swap_bonds(h_conf, u_conf, dz_ox, hi, ui, hN_actual):
    """Return (d_pair_nm, d_opposite_nm) — the two new bonds the swap creates.

    The V12 swap-cut topology creates:
      bond_1: at the NN pair (hi <-> ui+hN_actual). Distance d_pair.
      bond_2: at the OPPOSITE side, between A_next and B_prev. Distance varies.

    For evaluation, we want both bonds.
    """
    h_pos = h_conf[hi][0] * OXDNA_NM
    u_pos = (u_conf[ui][0] + np.array([0, 0, dz_ox])) * OXDNA_NM
    d_pair = float(np.linalg.norm(h_pos - u_pos))
    return d_pair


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


def do_splice_and_eval(h_top, h_conf, hS, hN_actual, u_top, u_conf,
                        h_scaf_sid, u_scaf_sid, hi, ui):
    """Return (new_rows, merged_n_strands, new_conf, scaf_max_nm, scaf_anom)."""
    A = hi
    B_pre = ui
    new_rows = [list(r) for r in h_top]
    for r in u_top:
        sid, base, prev, nxt = r
        merged_sid = h_scaf_sid if sid == u_scaf_sid else sid + hS
        new_prev = prev + hN_actual if prev != -1 else -1
        new_next = nxt + hN_actual if nxt != -1 else -1
        new_rows.append([merged_sid, base, new_prev, new_next])
    B = B_pre + hN_actual
    A_prev, A_next = new_rows[A][2], new_rows[A][3]
    _B_prev, B_next = new_rows[B][2], new_rows[B][3]
    new_rows[A] = [new_rows[A][0], new_rows[A][1], A_prev, B_next]
    new_rows[B] = [new_rows[B][0], new_rows[B][1], _B_prev, A_next]
    if B_next != -1:
        sid, base, prev, nxt = new_rows[B_next]
        new_rows[B_next] = [sid, base, A, nxt]
    if A_next != -1:
        sid, base, prev, nxt = new_rows[A_next]
        new_rows[A_next] = [sid, base, B, nxt]
    u_strand_ids = set(r[0] for r in u_top)
    merged_n_strands = hS + len(u_strand_ids) - 1
    new_conf = list(h_conf) + list(u_conf)
    nt_pos = [p[0] * OXDNA_NM for p in new_conf]

    # Eval scaffold
    counts = Counter(r[0] for r in new_rows)
    scaf_id = max(counts.items(), key=lambda kv: kv[1])[0]
    scaf_max = 0.0
    scaf_anom = 0
    for i, r in enumerate(new_rows):
        nxt = r[3]
        if r[0] != scaf_id or nxt == -1 or nxt >= len(nt_pos):
            continue
        d = float(np.linalg.norm(nt_pos[i] - nt_pos[nxt]))
        if d > scaf_max:
            scaf_max = d
        if d > 2.0:
            scaf_anom += 1
    return new_rows, merged_n_strands, new_conf, scaf_max, scaf_anom


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hemi-conf", required=True)
    ap.add_argument("--hemi-top",  required=True)
    ap.add_argument("--upper-oxdna", required=True)
    ap.add_argument("--upper-top",   required=True)
    ap.add_argument("--out-dir",     required=True)
    ap.add_argument("--z-window", type=float, default=6.0)
    ap.add_argument("--top-k", type=int, default=5)
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    hN, hS, h_top = load_top(args.hemi_top)
    _, h_conf = load_conf(args.hemi_conf)
    uN, uS, u_top = load_top(args.upper_top)
    _, u_conf = load_conf(args.upper_oxdna)
    print(f"hemi: {hN} nt, {hS} strands;  upper: {uN} nt, {uS} strands")

    h_conf = [(np.array([p[0], p[1], -p[2]]), r) for p, r in h_conf]
    u_scaf_orig = identify_scaffold_strand(u_top)
    u_top, u_conf = filter_upper_by_strand_centroid(u_top, u_conf,
                                                     scaf_sid=u_scaf_orig)
    h_zmax = max(p[2] for p, _ in h_conf) * OXDNA_NM
    u_zmin = min(p[2] for p, _ in u_conf) * OXDNA_NM
    dz_ox = (h_zmax - u_zmin) / OXDNA_NM
    u_conf = [(np.array([p[0], p[1], p[2] + dz_ox]), r) for p, r in u_conf]

    h_scaf_sid = identify_scaffold_strand(h_top)
    u_scaf_sid = identify_scaffold_strand(u_top)
    close_scaffold_gap(h_top, h_scaf_sid)
    close_scaffold_gap(u_top, u_scaf_sid)

    splice_z = h_zmax
    candidates = find_topk_splice_pairs(h_conf, h_top, h_scaf_sid,
                                          u_conf, u_top, u_scaf_sid,
                                          z_window_nm=args.z_window,
                                          splice_plane_z_nm=splice_z,
                                          K=args.top_k)
    if not candidates:
        raise SystemExit("no candidates found; broaden --z-window")
    print(f"\n[V13] top-{len(candidates)} NN candidate pairs:")
    hN_actual = len(h_top)

    # For each candidate, run the splice + eval; pick the best by scaffold max.
    results = []
    for k, (hi, ui, d_pair) in enumerate(candidates):
        new_rows, merged_ns, new_conf, scaf_max, scaf_anom = do_splice_and_eval(
            h_top, h_conf, hS, hN_actual, u_top, u_conf,
            h_scaf_sid, u_scaf_sid, hi, ui)
        results.append((k, hi, ui, d_pair, scaf_max, scaf_anom,
                         new_rows, merged_ns, new_conf))
        print(f"  K{k}: hemi nt {hi}, upper nt {ui}, pair={d_pair:.3f} nm "
              f"-> scaffold max {scaf_max:.3f} nm (anom>2nm = {scaf_anom})")

    # Pick the candidate that minimizes scaffold_max (then anom)
    results.sort(key=lambda r: (r[4], r[5]))
    winner = results[0]
    k, hi, ui, d_pair, scaf_max, scaf_anom, new_rows, merged_ns, new_conf = winner
    print(f"\n[V13] WINNER: K{k} (pair={d_pair:.3f}, scaffold max={scaf_max:.3f} nm)")

    # Write outputs from the winner
    xs = [p[0] for p, _ in new_conf]
    ys = [p[1] for p, _ in new_conf]
    zs = [p[2] for p, _ in new_conf]
    box = max(max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)) * 1.2
    header = [
        "t = 0",
        f"b = {box:.6f} {box:.6f} {box:.6f}",
        "E = 0.000000 0.000000 0.000000",
    ]
    write_top(out_dir / "chimera.top", new_rows, merged_ns)
    write_conf(out_dir / "chimera.conf", header, new_conf)
    write_conf(out_dir / "chimera.oxdna", header, new_conf)
    print(f"Wrote {out_dir}/chimera.top|.conf|.oxdna")

    # Final eval
    nt_pos = [np.array(p[0]) * OXDNA_NM for p in new_conf]
    counts = Counter(r[0] for r in new_rows)
    scaf_id = max(counts.items(), key=lambda kv: kv[1])[0]
    scaf_max = 0.0
    stap_max = 0.0
    scaf_anom = 0
    stap_anom = 0
    for i, r in enumerate(new_rows):
        nxt = r[3]
        if nxt == -1 or nxt >= len(nt_pos):
            continue
        d = float(np.linalg.norm(nt_pos[i] - nt_pos[nxt]))
        if r[0] == scaf_id:
            if d > scaf_max:
                scaf_max = d
            if d > 2.0:
                scaf_anom += 1
        else:
            if d > stap_max:
                stap_max = d
            if d > 2.0:
                stap_anom += 1
    flag = "OK" if scaf_anom == 0 else "WARN"
    print(f"\n=== V13 final eval ===")
    print(f"  [SCAFFOLD {flag}] max={scaf_max:.2f} nm  anom>2nm={scaf_anom}")
    print(f"  [STAPLE]      max={stap_max:.2f} nm  anom>2nm={stap_anom}")
    print(f"  pair distance: {d_pair:.3f} nm  (chosen K{k} of top-{len(candidates)})")


if __name__ == "__main__":
    main()
