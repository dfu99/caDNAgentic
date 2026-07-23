#!/usr/bin/env python3
"""Splicer V12 (2026-05-13): auto-pick splice xy via NN-search between halves.

Prior splicers required user --splice-x/--splice-y. For R20+J34 this worked
because splice_candidates.txt was hand-built (render_chimera_oriented.py).
For arbitrary hemi+upper combos, the user had to guess xy, often off by
9-15 nm (icosa, dodeca) → 14+ nm splice bonds.

V12 generalizes: at the splice plane (z ≈ 0 after flip+translate), find
scaffold-nt-pairs (hemi vs upper-half) with minimum 3D distance. Pick the
closest pair as splice target. Then perform the SWAP cut from splice_chimera.py
in merged numbering, write outputs, run inter-nucleotide eval (lesson #100).

No --splice-x / --splice-y; just --hemi-* and --upper-*.

Uses splice_chimera.py's helper functions; this script is a drop-in replacement
for V1's main() with auto-target picking.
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


def find_best_splice_pair(h_conf, h_top, h_sid, u_conf, u_top, u_sid,
                           z_window_nm=2.0, splice_plane_z_nm=0.0):
    """NN-search between hemi-equator and upper-base scaffold nucleotides.

    Returns (h_idx, u_idx, dist_nm) for the closest cross-half pair.
    """
    h_pts = []
    h_indices = []
    for i, (pos, _) in enumerate(h_conf):
        if h_top[i][0] != h_sid:
            continue
        z_nm = pos[2] * OXDNA_NM
        if abs(z_nm - splice_plane_z_nm) <= z_window_nm:
            h_pts.append(pos * OXDNA_NM)
            h_indices.append(i)
    u_pts = []
    u_indices = []
    for i, (pos, _) in enumerate(u_conf):
        if u_top[i][0] != u_sid:
            continue
        z_nm = pos[2] * OXDNA_NM
        if abs(z_nm - splice_plane_z_nm) <= z_window_nm:
            u_pts.append(pos * OXDNA_NM)
            u_indices.append(i)
    if not h_pts or not u_pts:
        return -1, -1, float("inf"), 0, 0
    h_arr = np.array(h_pts)
    u_arr = np.array(u_pts)
    # pairwise distance matrix
    best_h, best_u, best_d = -1, -1, float("inf")
    for hi, hp in enumerate(h_arr):
        dists = np.linalg.norm(u_arr - hp, axis=1)
        j = int(np.argmin(dists))
        if dists[j] < best_d:
            best_d = float(dists[j])
            best_h = h_indices[hi]
            best_u = u_indices[j]
    return best_h, best_u, best_d, len(h_pts), len(u_pts)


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
    ap.add_argument("--hemi-conf", required=True)
    ap.add_argument("--hemi-top",  required=True)
    ap.add_argument("--upper-oxdna", required=True, help="upper-cap .oxdna (or .conf)")
    ap.add_argument("--upper-top",   required=True)
    ap.add_argument("--out-dir",     required=True)
    ap.add_argument("--z-window", type=float, default=6.0,
                    help="search z-band around splice plane (nm). Default 6.0 (saturates "
                         "for icosa/dodeca; original 2.0 was too narrow per 2026-05-13 lesson #104).")
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"Loading hemisphere from {args.hemi_top}")
    hN, hS, h_top = load_top(args.hemi_top)
    _, h_conf = load_conf(args.hemi_conf)
    print(f"  hemisphere: {hN} nt, {hS} strands")

    print(f"Loading upper from {args.upper_top}")
    uN, uS, u_top = load_top(args.upper_top)
    _, u_conf = load_conf(args.upper_oxdna)
    print(f"  upper: {uN} nt, {uS} strands")

    # Flip hemisphere z so equator at z=0, apex below.
    h_conf = [(np.array([p[0], p[1], -p[2]]), r) for p, r in h_conf]

    # Filter upper by strand centroid z >= 0 (keep upper-half).
    u_scaf_orig = identify_scaffold_strand(u_top)
    u_top, u_conf = filter_upper_by_strand_centroid(u_top, u_conf,
                                                     scaf_sid=u_scaf_orig,
                                                     z_min_nm=0.0)
    print(f"  upper (after z>=0 filter): {len(u_conf)} nt, "
          f"{len(set(r[0] for r in u_top))} strands kept")

    # Translate upper so z_min sits at hemi z_max.
    h_zmax = max(p[2] for p, _ in h_conf) * OXDNA_NM
    u_zmin = min(p[2] for p, _ in u_conf) * OXDNA_NM
    dz_ox = (h_zmax - u_zmin) / OXDNA_NM
    u_conf = [(np.array([p[0], p[1], p[2] + dz_ox]), r) for p, r in u_conf]
    print(f"  hemi z_max={h_zmax:.2f} nm  upper z_min(orig)={u_zmin:.2f} nm  -> translated dz={dz_ox*OXDNA_NM:.2f} nm")

    h_scaf_sid = identify_scaffold_strand(h_top)
    u_scaf_sid = identify_scaffold_strand(u_top)
    print(f"  hemi scaffold sid={h_scaf_sid}, upper scaffold sid={u_scaf_sid}")

    # Close gaps
    g1 = close_scaffold_gap(h_top, h_scaf_sid)
    g2 = close_scaffold_gap(u_top, u_scaf_sid)
    if g1:
        print(f"  closed hemi scaffold gap: {g1[0]} <-> {g1[1]}")
    if g2:
        print(f"  closed upper scaffold gap: {g2[0]} <-> {g2[1]}")

    # V12 KEY: auto-pick splice pair by NN-search at z ≈ h_zmax (where the halves touch).
    splice_z = h_zmax
    hi, ui, d_pair, n_h, n_u = find_best_splice_pair(
        h_conf, h_top, h_scaf_sid, u_conf, u_top, u_scaf_sid,
        z_window_nm=args.z_window, splice_plane_z_nm=splice_z,
    )
    print(f"\n[V12] auto-picked splice pair (NN over {n_h} hemi-eq x {n_u} upper-base scaffold nt):")
    print(f"  hemi nt {hi}, upper nt {ui}, pair distance = {d_pair:.3f} nm")
    if d_pair > 5.0:
        print(f"  *** WARNING: best pair distance {d_pair:.2f} nm > 5 nm.")
        print(f"  *** Hemi and upper radii likely mismatched. Check analyze_tetra_hemi_alignment.py.")
    if hi == -1 or ui == -1:
        raise SystemExit("could not find splice pair; broaden --z-window")

    # MERGE FIRST then splice in merged numbering (lesson #62).
    A = hi
    B_pre = ui
    hN_actual = len(h_top)
    new_rows = []
    for r in h_top:
        new_rows.append(list(r))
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
    print(f"Merged topology: {len(new_rows)} nt, {merged_n_strands} strands")

    # Merged conf + bbox
    new_conf = list(h_conf) + list(u_conf)
    xs = [p[0] for p, _ in new_conf]
    ys = [p[1] for p, _ in new_conf]
    zs = [p[2] for p, _ in new_conf]
    box = max(max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)) * 1.2
    new_header = [
        "t = 0",
        f"b = {box:.6f} {box:.6f} {box:.6f}",
        "E = 0.000000 0.000000 0.000000",
    ]

    out_top = out_dir / "chimera.top"
    out_conf = out_dir / "chimera.conf"
    out_oxdna = out_dir / "chimera.oxdna"

    # --- FIX (2026-06-27, lesson #245): renumber strand IDs CONTIGUOUS 1..N before
    # writing. The scaffold-merge above (merged_sid) folds the two scaffolds into one
    # id and SKIPS the upper scaffold's old id, leaving a GAP in the strand numbering.
    # oxDNA allocates/indexes strand arrays by id and crashes (SIGSEGV / munmap_chunk)
    # during particle setup on non-contiguous ids. Order-preserving relabel of column 0;
    # positions/bonds/bases unchanged. (scripts/fix_strand_ids.py is the post-hoc twin.)
    _order, _seen = [], set()
    for _r in new_rows:
        if _r[0] not in _seen:
            _seen.add(_r[0]); _order.append(_r[0])
    _remap = {_s: _i + 1 for _i, _s in enumerate(_order)}
    for _r in new_rows:
        _r[0] = _remap[_r[0]]
    merged_n_strands = len(_order)

    write_top(out_top, new_rows, merged_n_strands)
    write_conf(out_conf, new_header, new_conf)
    write_conf(out_oxdna, new_header, new_conf)
    print(f"\nWrote {out_top}\nWrote {out_conf}\nWrote {out_oxdna}")

    # Inter-nucleotide distance eval (PI lesson #100), strand-decomposed
    # per lesson #107: scaffold attribution = splicer; staple attribution = upper-cap.
    print("\n=== inter-nucleotide distance check (PI eval, lessons #100 + #107) ===")
    nt_pos = [np.array([p[0], p[1], p[2]]) * OXDNA_NM for p, _ in new_conf]
    strand_counts = Counter(r[0] for r in new_rows)
    scaf_id = max(strand_counts.items(), key=lambda kv: kv[1])[0]
    scaf_max = 0.0
    stap_max = 0.0
    scaf_anom = 0  # bonds > 2 nm on scaffold = splicer-attributable
    stap_anom = 0  # bonds > 2 nm on staple = pyDAEDALUS-attributable
    worst_scaf = None
    SCAFFOLD_OK_NM = 2.0  # crossovers up to ~2 nm; splice errors > 2 nm
    for i, r in enumerate(new_rows):
        nxt = r[3]
        if nxt == -1 or nxt >= len(nt_pos):
            continue
        d = float(np.linalg.norm(nt_pos[i] - nt_pos[nxt]))
        if r[0] == scaf_id:
            if d > scaf_max:
                scaf_max = d
                worst_scaf = (i, nxt)
            if d > SCAFFOLD_OK_NM:
                scaf_anom += 1
        else:
            if d > stap_max:
                stap_max = d
            if d > SCAFFOLD_OK_NM:
                stap_anom += 1
    max_d = max(scaf_max, stap_max)
    flag = "OK" if scaf_anom == 0 else "WARN"
    print(f"  [SCAFFOLD {flag}] max={scaf_max:.2f} nm, anom>2nm={scaf_anom}")
    print(f"  [STAPLE]      max={stap_max:.2f} nm, anom>2nm={stap_anom}")
    if worst_scaf:
        print(f"  worst scaffold bond: nt {worst_scaf[0]} -> {worst_scaf[1]}: {scaf_max:.2f} nm")

    print(f"\n=== chimera summary ===")
    print(f"  total nt: {len(new_rows)}")
    print(f"  strands: {merged_n_strands}")
    print(f"  bbox: {box * OXDNA_NM:.1f} nm cubed")
    print(f"  splice pair distance: {d_pair:.3f} nm")
    print(f"  max bond: {max_d:.2f} nm")


if __name__ == "__main__":
    main()
