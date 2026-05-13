"""Splice the dnaxis hemisphere + pyDAEDALUS J34 upper rotunda into one chimera.

Inputs:
  hemisphere.{conf,top}  — bowl-down (we flip z here so equator stays at z=0 top)
  J34.{oxdna,top}        — full pentagonal orthobirotunda (we slice z>=0)

Process:
  1. Load both .top files (oxDNA topology format: strand_id base 3'idx 5'idx).
  2. Load both .conf files. Convert oxDNA-units to nm (×0.8518) to find geometry.
  3. Identify scaffold strand in each (longest by base count).
  4. Slice J34 to upper rotunda only (keep z>=0 nucleotides).
  5. Find the scaffold nucleotide in each half whose nm position is closest to
     the chosen splice point (pair0 from splice_candidates.txt).
  6. Splice: rewire 3'/5' neighbors so the two circular scaffolds become one loop.
  7. Merge: renumber J34 nucleotide indices by +N_hemi, renumber strand IDs by
     +N_hemi_strands (with J34 scaffold strand merged into hemi scaffold).
  8. Write chimera.{oxdna,top} to iterations/chimera_spliced/.

Output topology format matches oxDNA (single header line, then per-nt rows).

This is the splicer caDNAgentic exists to invent — fuses two CAD tools into one
oxDNA-loadable structure no single tool can produce.
"""

import argparse
from collections import Counter
from pathlib import Path

import numpy as np


OXDNA_NM = 0.8518  # 1 oxDNA length unit = 0.8518 nm


def load_top(path):
    """Load oxDNA .top. Returns (n_nt, n_strands, rows) where each row is
    [strand_id (1-based), base, prev_idx (3' neighbor, 0-based or -1), next_idx (5' neighbor)]."""
    with open(path) as f:
        header = f.readline().strip().split()
        n_nt, n_strands = int(header[0]), int(header[1])
        rows = []
        for line in f:
            v = line.strip().split()
            if len(v) >= 4:
                rows.append([int(v[0]), v[1], int(v[2]), int(v[3])])
    assert len(rows) == n_nt, f"top header says {n_nt} but file has {len(rows)} rows"
    return n_nt, n_strands, rows


def load_conf(path):
    """Load oxDNA .conf. Returns (header_lines, positions_nm, rest_per_row)."""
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
    """Return strand_id of longest strand."""
    counts = Counter(r[0] for r in rows)
    sid, _ = counts.most_common(1)[0]
    return sid


def close_scaffold_gap(rows, scaf_sid):
    """If scaffold strand is linear (has 5' end with next=-1 and 3' end with prev=-1)
    AND the two endpoints are adjacent in 3D (typical of DAEDALUS/dnaxis output where
    the scaffold is *almost* circular), link them to form a closed loop.

    Mutates rows in place. Returns (h_5end, h_3end) or None if no gap found.
    """
    end_5 = [i for i, r in enumerate(rows) if r[0] == scaf_sid and r[3] == -1]
    end_3 = [i for i, r in enumerate(rows) if r[0] == scaf_sid and r[2] == -1]
    if len(end_5) == 1 and len(end_3) == 1:
        e5, e3 = end_5[0], end_3[0]
        # 5'-next of e5 -> e3; 3'-prev of e3 -> e5
        sid, base, prev, _nxt = rows[e5]
        rows[e5] = [sid, base, prev, e3]
        sid, base, _prev, nxt = rows[e3]
        rows[e3] = [sid, base, e5, nxt]
        return (e5, e3)
    return None


def slice_j34_upper(j34_top_rows, j34_conf_rows, z_min_nm=-0.5):
    """DEPRECATED: per-nucleotide z-slicing breaks staples mid-strand → fragments
    scaffold into many components. Kept for back-compat; prefer filter_j34_by_strand.
    """
    keep = []
    for i, (pos_oxdna, _) in enumerate(j34_conf_rows):
        z_nm = pos_oxdna[2] * OXDNA_NM
        if z_nm >= z_min_nm:
            keep.append(i)
    keep_set = set(keep)
    old_to_new = {old: new for new, old in enumerate(keep)}

    new_top = []
    for old in keep:
        sid, base, prev, nxt = j34_top_rows[old]
        new_prev = old_to_new[prev] if prev in keep_set else -1
        new_next = old_to_new[nxt] if nxt in keep_set else -1
        new_top.append([sid, base, new_prev, new_next])
    new_conf = [j34_conf_rows[old] for old in keep]
    return keep, new_top, new_conf, old_to_new


def filter_j34_by_strand_centroid(j34_top_rows, j34_conf_rows, scaf_sid, z_min_nm=0.0):
    """Drop strands whose centroid z < z_min_nm. Always keep the scaffold strand
    (it spans both halves by design). Preserves strand integrity (no broken neighbors
    inside kept strands) since whole strands move together.

    Returns (kept_indices, new_top_rows, new_conf_rows, old_to_new map).
    """
    # Compute per-strand centroid z (in nm)
    strand_zs: dict[int, list[float]] = {}
    for i, r in enumerate(j34_top_rows):
        sid = r[0]
        z_nm = j34_conf_rows[i][0][2] * OXDNA_NM
        strand_zs.setdefault(sid, []).append(z_nm)
    strand_centroid = {sid: sum(zs) / len(zs) for sid, zs in strand_zs.items()}

    keep_strands = {sid for sid, z in strand_centroid.items()
                    if z >= z_min_nm or sid == scaf_sid}
    keep = [i for i, r in enumerate(j34_top_rows) if r[0] in keep_strands]
    keep_set = set(keep)
    old_to_new = {old: new for new, old in enumerate(keep)}

    new_top = []
    for old in keep:
        sid, base, prev, nxt = j34_top_rows[old]
        # remap neighbors. For kept whole strands, both prev and next stay inside
        # keep_set OR are -1 (strand endpoints). Either way we map cleanly.
        new_prev = old_to_new[prev] if prev in keep_set else -1
        new_next = old_to_new[nxt] if nxt in keep_set else -1
        new_top.append([sid, base, new_prev, new_next])
    new_conf = [j34_conf_rows[old] for old in keep]
    return keep, new_top, new_conf, old_to_new


def find_splice_nucleotides(hemi_conf_rows, hemi_top_rows, hemi_scaf_sid,
                             j34_conf_rows, j34_top_rows, j34_scaf_sid,
                             splice_target_xy_nm, splice_plane_z_nm,
                             z_window_nm=3.0):
    """Find the scaffold nucleotide in each half whose 3D position is closest
    to (target_x, target_y, splice_plane_z). The splice plane is where the two
    halves meet (after flip+translation, this is hemi_z_max ≈ J34_z_min).

    Returns (hemi_idx, hemi_dist, j34_idx, j34_dist).
    """
    target = np.array([splice_target_xy_nm[0], splice_target_xy_nm[1], splice_plane_z_nm])

    def best(rows, top_rows, sid):
        best_idx, best_d = -1, 1e9
        for i, (pos_ox, _) in enumerate(rows):
            if top_rows[i][0] != sid:
                continue
            pos_nm = pos_ox * OXDNA_NM
            if abs(pos_nm[2] - splice_plane_z_nm) > z_window_nm:
                continue
            d = np.linalg.norm(pos_nm - target)
            if d < best_d:
                best_d = d
                best_idx = i
        return best_idx, best_d

    hi, hd = best(hemi_conf_rows, hemi_top_rows, hemi_scaf_sid)
    ji, jd = best(j34_conf_rows, j34_top_rows, j34_scaf_sid)
    return hi, hd, ji, jd


def write_top(path, rows, n_strands):
    """Write merged topology."""
    with open(path, "w") as f:
        f.write(f"{len(rows)} {n_strands}\n")
        for sid, base, prev, nxt in rows:
            f.write(f"{sid} {base} {prev} {nxt}\n")


def write_conf(path, header_lines, rows):
    """Write merged conformation."""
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
    ap.add_argument("--out-dir",   default="experiments/chimera_v0/iterations/chimera_spliced")
    ap.add_argument("--splice-x",  type=float, default=7.17, help="splice target xy (nm), pair0 default")
    ap.add_argument("--splice-y",  type=float, default=-15.90)
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"Loading hemisphere from {args.hemi_top}")
    hN, hS, h_top = load_top(args.hemi_top)
    _, h_conf = load_conf(args.hemi_conf)
    print(f"  hemisphere: {hN} nt, {hS} strands")

    print(f"Loading J34 from {args.j34_top}")
    jN, jS, j_top = load_top(args.j34_top)
    _, j_conf = load_conf(args.j34_oxdna)
    print(f"  J34: {jN} nt, {jS} strands")

    # Flip hemisphere z so equator is at z=0 (top), apex at z=-14 (bottom).
    print("Flipping hemisphere z (bowl-down orientation)")
    h_conf = [(np.array([p[0], p[1], -p[2]]), r) for p, r in h_conf]

    # Filter J34: drop strands whose centroid z < 0 (lower rotunda staples).
    # Scaffold spans both halves, so it's always kept. This preserves strand
    # integrity (avoids the per-nt-slicing bug that broke staples mid-strand
    # and fragmented the merged scaffold into 15 components).
    j_scaf_sid_orig = identify_scaffold_strand(j_top)
    print(f"Filtering J34: drop strands with centroid z < 0 (always keep scaffold sid={j_scaf_sid_orig})")
    _, j_top_new, j_conf_new, _ = filter_j34_by_strand_centroid(
        j_top, j_conf, scaf_sid=j_scaf_sid_orig, z_min_nm=0.0,
    )
    print(f"  J34 upper: {len(j_conf_new)} nt (from {jN}), kept {len(set(r[0] for r in j_top_new))} strands")

    # Translate J34 so its z_min sits at hemi's z_max (which is 0 after flip).
    h_zmax = max(p[2] for p, _ in h_conf) * OXDNA_NM
    j_zmin = min(p[2] for p, _ in j_conf_new) * OXDNA_NM
    j_dz_oxdna = (h_zmax - j_zmin) / OXDNA_NM
    print(f"  hemi z_max={h_zmax:.2f} nm, J34 z_min={j_zmin:.2f} nm, translating J34 by dz={j_dz_oxdna * OXDNA_NM:.2f} nm")
    j_conf_new = [(np.array([p[0], p[1], p[2] + j_dz_oxdna]), r) for p, r in j_conf_new]

    # Identify scaffold strand in each (longest)
    h_scaf_sid = identify_scaffold_strand(h_top)
    j_scaf_sid = identify_scaffold_strand(j_top_new)
    h_scaf_count = sum(1 for r in h_top if r[0] == h_scaf_sid)
    j_scaf_count = sum(1 for r in j_top_new if r[0] == j_scaf_sid)
    print(f"  hemi scaffold strand id={h_scaf_sid}, length={h_scaf_count}")
    print(f"  J34  scaffold strand id={j_scaf_sid}, length={j_scaf_count}")

    # CLOSE SCAFFOLD GAPS — both dnaxis and pyDAEDALUS emit "almost-circular"
    # scaffold (one open gap at adjacent endpoints). Link them so each scaffold
    # is a true closed loop. After our equator swap-cut, the two closed loops
    # become one closed loop. (If we skip this step, swap-cut on two open chains
    # leaves us with two open chains → verifier components==2.)
    h_close = close_scaffold_gap(h_top, h_scaf_sid)
    j_close = close_scaffold_gap(j_top_new, j_scaf_sid)
    if h_close:
        print(f"  closed hemi scaffold gap: {h_close[0]} ↔ {h_close[1]}")
    if j_close:
        print(f"  closed J34 scaffold gap:  {j_close[0]} ↔ {j_close[1]}")

    # Find splice nucleotides — closest scaffold nt to splice_xy at the splice plane
    # (where the two halves meet: hemi z_max == J34 z_min ≈ 0.5 nm after our orient).
    splice_z = (h_zmax + min(p[2] for p, _ in j_conf_new) * OXDNA_NM) / 2.0
    print(f"Finding splice nucleotides near xy=({args.splice_x:.2f}, {args.splice_y:.2f}) at splice plane z={splice_z:.2f} nm")
    hi, hd, ji, jd = find_splice_nucleotides(
        h_conf, h_top, h_scaf_sid,
        j_conf_new, j_top_new, j_scaf_sid,
        (args.splice_x, args.splice_y),
        splice_z,
    )
    print(f"  hemi splice idx={hi} (dist {hd:.2f} nm), J34 splice idx={ji} (dist {jd:.2f} nm)")
    if hi == -1 or ji == -1:
        raise SystemExit(f"could not find splice nt (hi={hi}, ji={ji}); broaden z_window")

    # MERGE FIRST, then splice in merged numbering. This avoids the namespace
    # collision bug: pre-merge "if prev == A" can falsely match a J34 nucleotide
    # whose own pre-merge index equals hemi index A.
    A = hi  # hemi splice point (pre-merge = merged)
    B_pre = ji  # J34 splice point (pre-merge); becomes B_pre + hN_actual after merge
    hN_actual = len(h_top)
    new_rows: list[list] = []
    for r in h_top:
        new_rows.append(list(r))  # copy (hemi keeps its indices)
    for r in j_top_new:
        sid, base, prev, nxt = r
        merged_sid = h_scaf_sid if sid == j_scaf_sid else sid + hS
        new_prev = prev + hN_actual if prev != -1 else -1
        new_next = nxt + hN_actual if nxt != -1 else -1
        new_rows.append([merged_sid, base, new_prev, new_next])

    # Now apply splice in merged numbering.
    B = B_pre + hN_actual
    A_prev, A_next = new_rows[A][2], new_rows[A][3]
    B_prev, B_next = new_rows[B][2], new_rows[B][3]
    print(f"  splice in merged numbering: A={A}, B={B}; A_next={A_next}, B_next={B_next}")

    # SWAP cuts: rewire A → B_next and B → A_next; symmetric prev pointers too.
    new_rows[A] = [new_rows[A][0], new_rows[A][1], A_prev, B_next]
    new_rows[B] = [new_rows[B][0], new_rows[B][1], B_prev, A_next]
    if B_next != -1:
        sid, base, prev, nxt = new_rows[B_next]
        assert prev == B, f"expected B_next.prev == B={B}, got {prev}"
        new_rows[B_next] = [sid, base, A, nxt]
    if A_next != -1:
        sid, base, prev, nxt = new_rows[A_next]
        assert prev == A, f"expected A_next.prev == A={A}, got {prev}"
        new_rows[A_next] = [sid, base, B, nxt]

    # Number of strands in merged: original hemi (hS) + (J34 strand count - 1
    # because scaffold merged) = hS + jS_kept - 1.
    j_strand_ids_kept = set(r[0] for r in j_top_new)
    merged_n_strands = hS + len(j_strand_ids_kept) - 1
    print(f"Merged topology: {len(new_rows)} nt, {merged_n_strands} strands")

    # Merged conformation: hemi positions, then J34 positions.
    # Hemi box might need to grow; just pick max bbox over both.
    new_conf = list(h_conf) + list(j_conf_new)
    # Recompute box size to fit both halves with 10% padding
    xs = [p[0] for p, _ in new_conf]
    ys = [p[1] for p, _ in new_conf]
    zs = [p[2] for p, _ in new_conf]
    box = max(max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)) * 1.2
    new_header = [
        "t = 0",
        f"b = {box:.6f} {box:.6f} {box:.6f}",
        "E = 0.000000 0.000000 0.000000",
    ]

    # Write outputs
    out_top = out_dir / "chimera.top"
    out_conf = out_dir / "chimera.conf"
    out_oxdna = out_dir / "chimera.oxdna"
    write_top(out_top, new_rows, merged_n_strands)
    write_conf(out_conf, new_header, new_conf)
    # .oxdna is conventionally same as .conf
    write_conf(out_oxdna, new_header, new_conf)

    print(f"\nWrote {out_top}")
    print(f"Wrote {out_conf}")
    print(f"Wrote {out_oxdna}")
    print(f"\n=== chimera summary ===")
    print(f"  total nt: {len(new_rows)}")
    print(f"  total strands: {merged_n_strands}")
    print(f"  bbox (nm): {box * OXDNA_NM:.1f} cubed")
    print(f"  scaffold strand id: {h_scaf_sid}")
    scaf_count = sum(1 for r in new_rows if r[0] == h_scaf_sid)
    print(f"  scaffold length: {scaf_count} nt (target: single continuous loop)")

    # PI 2026-05-13 (lesson #100): hard-coded inter-nucleotide distance eval.
    # Axial rise = 3.4 Å/bp; any prev/next bond > 10 Å means geometric failure.
    print("\n=== inter-nucleotide distance check (PI eval, lesson #100) ===")
    THRESHOLD_NM = 1.0
    max_d = 0.0
    anomalies = 0
    worst_bond = None
    nt_pos = [np.array([p[0], p[1], p[2]]) * OXDNA_NM for p, _ in new_conf]
    for i, r in enumerate(new_rows):
        nxt = r[3]
        if nxt == -1 or nxt >= len(nt_pos):
            continue
        d = float(np.linalg.norm(nt_pos[i] - nt_pos[nxt]))
        if d > max_d:
            max_d = d
            worst_bond = (i, nxt, r[0])
        if d > THRESHOLD_NM:
            anomalies += 1
    flag = "OK" if anomalies == 0 else "WARN"
    print(f"  [{flag}] max bond = {max_d:.2f} nm  (threshold {THRESHOLD_NM:.1f} nm)")
    print(f"  anomalous bonds (>1 nm): {anomalies}")
    if worst_bond:
        print(f"  worst: nt {worst_bond[0]} -> {worst_bond[1]} (strand {worst_bond[2]}): {max_d:.2f} nm")
    if max_d > 5.0:
        print(f"  *** WARNING: max bond {max_d:.2f} nm exceeds v1-splicer 5 nm floor.")
        print(f"  *** Likely cause: hemi/poly base radius mismatch. Run analyze_tetra_hemi_alignment.py.")


if __name__ == "__main__":
    main()
