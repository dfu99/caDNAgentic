"""3-tier chimera: hemi (bottom) + J34 upper rotunda (middle) + tetrahedron (top).

Compose: take the v2 chimera (hemi+J34_upper) as the "base" and splice a
tetrahedron on top via a single swap-cut on the merged scaffold loop.

The tetrahedron is from pyDAEDALUS (1116 nt, closed scaffold after gap-close).
We translate it to sit above the J34 apex and rewire one bond of the chimera
scaffold to the tetrahedron scaffold so the merged scaffold remains a single
closed loop.

This explores 3-tier topology nobody has tried — small cap on top of dome
on top of bowl. Single .oxdna file, single closed scaffold across all 3
geometries.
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-dir", default="experiments/chimera_v0/iterations/chimera_v2_upper",
                    help="2-tier chimera dir (hemi + J34 upper rotunda)")
    ap.add_argument("--tetra-top", default="experiments/chimera_v0/iterations/pydaedalus_first_runs/01_tetrahedron_44_scaf_full_M13_singleXOVs_2026-05-02.cndo.top")
    ap.add_argument("--tetra-oxdna", default="experiments/chimera_v0/iterations/pydaedalus_first_runs/01_tetrahedron_44_scaf_full_M13_singleXOVs_2026-05-02.cndo.oxdna")
    ap.add_argument("--out-dir", default="experiments/chimera_v0/iterations/chimera_3tier")
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    # Load 2-tier chimera (already a single closed scaffold)
    bN, bS, b_top = load_top(f"{args.base_dir}/chimera.top")
    _, b_conf = load_conf(f"{args.base_dir}/chimera.conf")
    print(f"base chimera: {bN} nt, {bS} strands")

    # Load tetrahedron
    tN, tS, t_top = load_top(args.tetra_top)
    _, t_conf = load_conf(args.tetra_oxdna)
    print(f"tetrahedron: {tN} nt, {tS} strands")

    # Close tetra scaffold gap
    t_scaf_sid = identify_scaffold_strand(t_top)
    close_scaffold_gap(t_top, t_scaf_sid)

    # Identify base chimera scaffold (largest strand)
    b_scaf_sid = identify_scaffold_strand(b_top)
    print(f"base scaffold sid={b_scaf_sid}, tetra scaffold sid={t_scaf_sid}")

    # Translate tetra to sit above the base chimera (z_min_tetra → z_max_base + 2 nm gap)
    base_z_max = max(p[2] for p, _ in b_conf) * OXDNA_NM
    tetra_z_min = min(p[2] for p, _ in t_conf) * OXDNA_NM
    dz_nm = base_z_max - tetra_z_min + 2.0  # 2nm gap
    dz_ox = dz_nm / OXDNA_NM
    t_conf = [(np.array([p[0], p[1], p[2] + dz_ox]), r) for p, r in t_conf]
    print(f"  base z_max={base_z_max:.2f} nm, tetra z_min={tetra_z_min:.2f} nm, "
          f"translating tetra up by {dz_nm:.2f} nm")

    # Find splice nucleotides:
    #   A = base chimera scaffold nt with highest z (closest to tetra)
    #   B = tetra scaffold nt with lowest z (closest to base)
    A, A_z = -1, -1e9
    for i, r in enumerate(b_top):
        if r[0] != b_scaf_sid:
            continue
        z = b_conf[i][0][2] * OXDNA_NM
        if z > A_z:
            A_z = z
            A = i
    B, B_z = -1, 1e9
    for i, r in enumerate(t_top):
        if r[0] != t_scaf_sid:
            continue
        z = t_conf[i][0][2] * OXDNA_NM
        if z < B_z:
            B_z = z
            B = i
    print(f"  A (base) = {A} at z={A_z:.2f} nm")
    print(f"  B (tetra in pre-merge) = {B} at z={B_z:.2f} nm; gap = {B_z-A_z:.2f} nm")

    # MERGE: base keeps indices, tetra offset by bN; tetra scaf merges into base scaf
    new_rows: list[list] = [list(r) for r in b_top]
    for r in t_top:
        sid, base_nt, prev, nxt = r
        merged_sid = b_scaf_sid if sid == t_scaf_sid else sid + bS
        new_prev = prev + bN if prev != -1 else -1
        new_next = nxt + bN if nxt != -1 else -1
        new_rows.append([merged_sid, base_nt, new_prev, new_next])

    # SWAP CUT in merged numbering
    B_m = B + bN
    A_prev, A_next = new_rows[A][2], new_rows[A][3]
    B_prev, B_next = new_rows[B_m][2], new_rows[B_m][3]
    new_rows[A] = [new_rows[A][0], new_rows[A][1], A_prev, B_next]
    new_rows[B_m] = [new_rows[B_m][0], new_rows[B_m][1], B_prev, A_next]
    if B_next != -1:
        sid, base_nt, _, nxt = new_rows[B_next]
        new_rows[B_next] = [sid, base_nt, A, nxt]
    if A_next != -1:
        sid, base_nt, _, nxt = new_rows[A_next]
        new_rows[A_next] = [sid, base_nt, B_m, nxt]

    n_strands = len(set(r[0] for r in new_rows))
    print(f"merged 3-tier: {len(new_rows)} nt, {n_strands} strands")

    # Write
    new_conf = list(b_conf) + list(t_conf)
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
